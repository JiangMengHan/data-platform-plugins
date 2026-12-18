# Routine Load 故障、恢复和对账

本页区分 Doris 的作业内消费语义、手工重建/重放和业务端到端结果。以下实测使用独立库、Topic、单 FE/BE 的 Doris 4.0.8-rc02（构建 `bc8ea1bac6d62d92cdebd2e3ac33cc668961ec36`）及 Kafka 3.4 PLAINTEXT；不代表其他版本、TLS、多节点或生产负载。先确认用户授权、业务容错和数据备份；状态不确定时核对原作业/操作，不能自动停止、改 offset、重新生产或创建第二个活动消费者。

## 基本原理和证据

- Routine Load 把 Kafka 分区切给子任务，每个任务对应 Doris 事务。该构建的 [RoutineLoadJob.java](https://github.com/apache/doris/blob/bc8ea1bac6d62d92cdebd2e3ac33cc668961ec36/fe/fe-core/src/main/java/org/apache/doris/load/routineload/RoutineLoadJob.java) 在提交前核对事务仍属于当前任务集合；[KafkaRoutineLoadJob.java](https://github.com/apache/doris/blob/bc8ea1bac6d62d92cdebd2e3ac33cc668961ec36/fe/fe-core/src/main/java/org/apache/doris/load/routineload/KafkaRoutineLoadJob.java) 仅对符合条件的 COMMITTED/VISIBLE 事务推进进度，ABORTED 不应视为已写入。集群故障、数据可见性与业务结果仍需逐项核实；见 [Doris 官方原理与最佳实践](https://doris.apache.org/docs/4.x/data-operate/import/load-best-practices/routine-load-best-practices/)。
- [KafkaProgress.java](https://github.com/apache/doris/blob/bc8ea1bac6d62d92cdebd2e3ac33cc668961ec36/fe/fe-core/src/main/java/org/apache/doris/load/routineload/KafkaProgress.java) 的内部进度是下一条 offset，`SHOW ROUTINE LOAD` 数值显示内部位置减 1。**人工设置起点后、尚未读取任何记录也可能出现起点减 1 的数值**；它不自动证明该 offset 的消息已写入。`OFFSET_ZERO`、`OFFSET_BEGINNING`、`OFFSET_END` 等未解析标记不是普通数值，不能直接加 1。Kafka 日志允许控制消息、过滤消息或间隔，offset 也不是行数。
- Doris 的事务进度和作业内防重机制不涵盖生产者重复发送、新建第二个作业、手工回退 offset、被过滤的坏行、Kafka 清理、业务表模型覆盖或其他系统的事务。表是 DUPLICATE KEY 时重放通常保留重复行；UNIQUE KEY 可能覆盖相同键，但顺序列、事件版本、更新语义和并发仍会改变业务结果，不能简单称为端到端恰好一次。
- 先记录连接代次、数据库、作业名称/ID、状态、Topic/Topic ID、分区、Kafka 最早可读 offset 和末尾 offset、Doris 进度、可见行与稳定业务 ID、已知过滤行及操作 ID。`SHOW CREATE` 可能不实时或遮蔽敏感值，不能替代原始配置与审计；MCP 只提供受控字段，未返回的信息保持未知。

## STOP 后重建

1. 在 `includeHistory:true` 的列表定位原作业的 ID 和 STOPPED 终态，确认同名活动作业不存在、历史未过期；不能 RESUME 原 STOPPED 作业。若停止请求结果未知或有并发操作者，先核对原操作及 Doris 事实，不重复发送停止或立即新建。
2. 在业务确认的稳定检查点下，逐分区核对**实际提交且可见的数据**、近期是否 ALTER/人工 seek、Kafka 仍保留的区间与未完成事务。若有证据表明该构建的数值 `p` 是该分区最后可靠处理位置，且没有改变起点或其他不确定因素，新作业该分区可从 `p+1` 开始；但不能把任意数值 progress 当作必然成功写入，也不能对标记或缺失分区做数值运算。
3. 显式指定 `kafka_partitions` 和对应的 `kafka_offsets`，每个分区分别核对；考虑新分区及 `property.kafka_default_offsets`。确认原 Topic、格式、过滤与表映射、权限和秘密安全配置，确认旧作业不会再处理同一范围。恢复量大或范围不确定时先按业务主键和源记录做对账，在可审查的隔离目标演练。
4. 用 MCP 提交新作业并保存新作业 ID、operationId；动态多表须 `routineMultiTableConfirmed:true`。核对审计、作业状态、每个分区的实际进度、错误统计及目标表数据；不能仅凭 CREATE 成功或 `RUNNING` 宣布无缺失。

实测两分区 STOP 前显示 7、3，确认旧事务及源数据后从 8、4 同名重建，停机期间的 6 条消息全部进入 3 张表且无重复。另从 0、0 重放，DUPLICATE KEY 两张表各出现 12 行/6 个 ID，UNIQUE KEY 表维持 6 行/6 ID；这只说明本次样本和键模型的可见结果。

假设已经完成上述逐分区核对，且 Kafka 分区 0、1 的下一条分别确认为 8、4，多表新建的 SQL 形态如下。数据库、作业名、broker 和 Topic 必须替换为已获授权的真实目标，不能将示例 offset 套用到其他作业：

```sql
CREATE ROUTINE LOAD demo.recovered_job
PROPERTIES ("format" = "json")
FROM KAFKA (
  "kafka_broker_list" = "broker:9092",
  "kafka_topic" = "events",
  "kafka_partitions" = "0,1",
  "kafka_offsets" = "8,4"
);
```

调用前生成并保存新的 32 位小写十六进制 `attemptId`，向 `doris_sql_execute` 传该编号、当前主连接固定上下文、上述单条 SQL、`confirmed:true` 和 `routineMultiTableConfirmed:true`。结果未知时按原连接和编号使用 `doris_sql_attempt_get` 查询审计证据，不自动重放。如果只是单表，将 `ON 目标表` 加在作业名之后，且不应勾选多表确认。实际支持的分区和属性以目标 Doris 版本为准。

## Kafka 连接异常与消息过期

连接问题：检查 Doris 节点对 broker 广播地址、DNS、端口、认证、证书和 Kafka 集群的实际可达性，查看作业 ID、状态、任务及进度。手动暂停后修改连接配置应再次核对作业 ID、保留期和目标，再恢复；不要把平台服务器能连接 Kafka 当作 BE 能连接。实测仅将专用作业 broker 地址改为不可达端口，作业待调度且进度未变，修复地址后读取 4 条积压；没有关闭共享 Kafka，不能据此推断真实 Broker 中断、重平衡或多副本切换均已验证。

保留过期：比较作业的**下一个所需 offset**与 Kafka 每个分区的最早可读位置；若所需位置更早，对应消息已不能从该 Topic 当前日志获取。先从上游留存、归档或备份恢复缺失消息并按稳定业务键做对账，再决定是否调整有效起点。把起点直接跳到 earliest/latest 会跳过已清理区间；`OFFSET_BEGINNING` 也只是当前保留区间的开头。具体 OFFSET 调整须用户确认，暂停后执行 ALTER 并核对，不自动重放。

先核对平台配置的 Kafka 集群与原 Routine Load 来源为同一集群及 Topic；可用 `kafka_topic_offsets` 分别以 `EARLIEST` 和 `LATEST` 查询各分区边界，结果为当次观察且跨次不是快照。平台集群不对应或工具不可用时，再按授权评估其他查询方式；例如由 Kafka 管理员使用 Kafka 3.4 自带脚本的 `--time -2` 查询各分区最早可读 offset、`--time -1` 查询末尾 offset：

```sh
kafka-get-offsets.sh --bootstrap-server <broker> --topic <topic> --time -2
kafka-get-offsets.sh --bootstrap-server <broker> --topic <topic> --time -1
```

末尾 offset 通常是下一条待写位置，和最后一条消息的 offset 不同；分区、Topic 身份和保留策略可能在两次查询之间变化。避免无证据地把当前最早值当成原有起点；在获授权的范围内保护上游备份、确保保留期覆盖恢复窗口，并在操作前后再次核对各分区与业务 ID。若无法确定缺失范围或源数据，说明缺少哪些证据，不能声称无损恢复。

实测将测试分区 earliest 从 0 推到 8 时，旧作业下一条为 6，恢复后一次出现 offset out of range、事务 ABORTED 和 PAUSED。明确跳到 8 后，6 和 7 对应的两条业务消息并未入库；仅从保存的源样本精确补发后，目标才恢复 10 条不同 ID。另一次把同一分区的 7 作为起点，BE 日志显示客户端重置到 END，作业 RUNNING 且进度变 11，但目标加载 0 行、8 至 11 范围被跳过；新建作业和 ALTER 后的尝试均观察到该行为。**不能假设过期 offset 一定报错暂停，也不能把 RUNNING 和进度前进等同数据完整。** 两次不同表现的全部触发条件尚未确认。

该构建的 [data_consumer.cpp](https://github.com/apache/doris/blob/bc8ea1bac6d62d92cdebd2e3ac33cc668961ec36/be/src/runtime/routine_load/data_consumer.cpp) 初始化 Kafka `auto.offset.reset=error` 后还会应用作业自定义属性。`property.auto.offset.reset` 是客户端重置策略，和 `property.kafka_default_offsets` 的新分区/未指定分区初始位置不是同一项。**不能仅凭该配置断定客户端实际行为**：在同一环境、相同已过期的起点 7 上，新建作业分别显式设置 `error` 和 `earliest`，两者首次均记录重置到 END、零行入库；随后暂停并让新的所需位置 12 过期到 earliest=14，再恢复时，`error` 样本仍重置到 END 且零行，`earliest` 样本重置到 BEGINNING 并读取保留的 1 行。具体为何前后不同尚未证实；应核验各次消费端行为、分区边界和业务结果，不能将某个策略视为丢失防护保证。`earliest` 仍不能找回已清理消息，`latest` / END 可能跳过尚保留数据。不要静默设置任何策略。

一个**待验证的源码线索**：该构建的 `get_partition_meta` 给 `RdKafka::Topic::create` 传入新建的 Topic 配置，[data_consumer_pool.cpp](https://github.com/apache/doris/blob/bc8ea1bac6d62d92cdebd2e3ac33cc668961ec36/be/src/runtime/routine_load/data_consumer_pool.cpp) 又会复用匹配的消费者；[librdkafka 官方 FAQ](https://github.com/confluentinc/librdkafka/wiki/FAQ#topic-configuration) 说明首次为 Topic 提供的专用配置可覆盖客户端默认 Topic 配置。两者提供了配置受调用顺序影响的可能解释，但本次未对 BE 内部实际配置和首次 Topic 创建顺序做桩验证，**不能据此认定根因**。需要 Doris 运维结合目标版本、有效配置和消费者实例进一步复现，避免在生产依赖未经验证的 reset 行为。

## Doris 目标、数据质量和异常

- 动态多表收到库内不存在的目标表名时，实测作业暂停、任务事务 ABORTED、进度未推进；部分时刻自动重试并再次暂停。确认消息里的表名、该作业数据库、Doris 表及授权，再由获授权人员补建/修复后恢复；不要按零 `errorRows` 推断消息已入库。此次补建缺失表后原消息一次入库。故障时自动恢复机制和各版本状态可能不同。
- 单表 CSV 实测临时列、`CAST`、`UPPER`、`PRECEDING FILTER`、`WHERE` 工作。另一批坏 DECIMAL 与正常行同时进入任务，即使设置 `strict_mode=true`、`max_error_number=0`、`max_filter_ratio=0`，该环境的事务仍提交 1 条正常行、过滤 1 条坏行并推进 offset，随后作业因错误阈值暂停。应以作业统计、事务、目标数据和可信上游记录核对，修正坏数据并只补偿确定缺失的业务 ID；不能假设整批回滚或仅 RESUME 能重读坏消息，也不能静默放宽质量阈值。恢复后仍须复核补偿数据和可能的重复。
- `pauseReason=internal_error` 或 `cannot_resume` 是通用代码，不能独自断定具体根因；示例中的目标表不存在与 offset 越界分别由受控 FE/BE 诊断日志佐证。不要把原始错误、URL、消息内容或凭据写入普通聊天、日志或审计。
- Doris FE/BE 故障、事务 COMMITTED 与 VISIBLE 的间隔、恢复过程、磁盘损坏、集群主从切换、Kafka broker 真实停机/重平衡及超出保留期的恢复均需结合目标环境进行专项验证；本次没有重启或故障注入共享集群，不能声称这些场景已通过。

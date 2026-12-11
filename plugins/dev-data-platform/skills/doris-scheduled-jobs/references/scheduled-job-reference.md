# Doris 定时作业：语法、参数和边界

依据 [Doris 4.x CREATE JOB](https://doris.apache.org/docs/4.x/sql-manual/sql-statements/job/CREATE-JOB/)、[Job Scheduler](https://doris.apache.org/docs/4.x/admin-manual/workload-management/job-scheduler/)、[JOBS](https://doris.apache.org/docs/4.x/sql-manual/sql-functions/table-valued-functions/jobs/) 和 [TASKS](https://doris.apache.org/docs/4.x/sql-manual/sql-functions/table-valued-functions/tasks/)。4.x 文档滚动更新；项目基线是 Doris 4.1，实际支持仍要核对具体补丁版本。下文区分 Doris 官方机制与本平台受控子集。

## 创建语法

```sql
CREATE JOB job_name
ON SCHEDULE { AT timestamp | EVERY interval [STARTS timestamp] [ENDS timestamp] }
[COMMENT 'description']
DO INSERT INTO target_table (column_a, column_b)
SELECT source_a, source_b FROM source_table;
```

| 参数 | 含义及平台规则 |
| --- | --- |
| `job_name` | Doris Job 名称；`inner_` 前缀保留。本平台限制以英文字母开头，其余为字母、数字、下划线，最长 128 字符。4.1.5 源码在作业集合内按名称查重；共享 4.0.8-rc02 实测跨数据库同名冲突。不要依靠当前数据库区分同名作业。 |
| `AT` | 指定一次执行时间；格式 `'YYYY-MM-DD HH:MM:SS'`，或 `CURRENT_TIMESTAMP` 尽快触发。一次执行后 Job 会结束；创建确认不是 Task 已成功。 |
| `EVERY` | 正整数和 `MINUTE`、`HOUR`、`DAY`、`WEEK`，例如 `EVERY 2 HOUR`。官方文字提到秒，但正式语法只列上述单位；平台不开放秒、cron、月末或工作日规则。 |
| `STARTS` | 周期任务可选起点；不指定时官方说明首次为创建时刻加一个周期。指定过去时间可能被 Doris 拒绝；以目标服务端时钟和版本为准。 |
| `ENDS` | 周期任务可选终点；不指定表示持续调度。需晚于 `STARTS`；达到终点或下次周期超过终点时不再生成任务，具体边界按实际版本验证。 |
| `COMMENT` | 可选说明，不放秘密；字符串按 Doris SQL 模式安全引用。 |
| `DO` | 官方 SQL 参考当前限定内部表 INSERT。本平台只接受单条可审查的 `INSERT INTO ... SELECT`，目标须为可证明的内部基础表，源对象须满足连接范围。拒绝多语句、`INSERT OVERWRITE`、`VALUES`、Streaming、删除、JDBC `query()`/`CALL` 透传和无法审查的 TVF/对象；其他 Doris 支持的形态不能推断已在平台开放。 |

时间按 `doris_scheduled_job_context` 返回的 Doris 会话时区解释，创建时必须提交相同 `expectedTimeZone`；后端在发送 SQL 的同一会话复核。浏览器或 Agent 自身时区不替代 Doris 时区。夏令时、故障恢复和不同版本时区持久化的细节未作通用保证；使用目标环境先验证。

4.1.5 [CreateJobInfo](https://github.com/apache/doris/blob/917b20be838/fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/CreateJobInfo.java) 调用时间解析函数，[TimeUtils](https://github.com/apache/doris/blob/917b20be838/fe/fe-core/src/main/java/org/apache/doris/common/util/TimeUtils.java) 在存在会话上下文时取该会话时区；[IntervalUnit](https://github.com/apache/doris/blob/917b20be838/fe/fe-core/src/main/java/org/apache/doris/job/common/IntervalUnit.java) 将日、周换算为固定毫秒数。因此涉及夏令时地区时，不能假设 `EVERY 1 DAY` 始终发生在当地同一钟点。4.1.5 源码仅在测试开关启用时允许秒级周期，这不是平台开放 `SECOND` 的依据。

示例：一次性尽快导入；只在用户确认表、字段和重复写入语义后使用。

```sql
CREATE JOB `once_orders`
ON SCHEDULE AT CURRENT_TIMESTAMP
DO INSERT INTO `analytics`.`order_copy` (`id`, `amount`)
SELECT `id`, `amount` FROM `analytics`.`orders`;
```

示例：每小时调度，从指定时间开始。按业务定义明确增量窗口；单纯 `now() - 1 hour` 无法自动弥补漏调度或失败。

```sql
CREATE JOB `hourly_orders`
ON SCHEDULE EVERY 1 HOUR STARTS '2030-01-01 08:00:00'
COMMENT '定期导入'
DO INSERT INTO `analytics`.`order_copy` (`id`, `amount`)
SELECT `id`, `amount` FROM `analytics`.`orders`;
```

## 权限、状态和操作

官方创建及非 Streaming Job 管理要求 Doris `ADMIN_PRIV`；4.1.5 创建源码检查的是全局 ADMIN 权限。平台另外要求管理员，权限不足直接报告。`RUNNING` 表示 Job 可生成任务，不表示当前有执行或执行成功；`PAUSED` 可恢复；一次作业完成或到终点后为 `FINISHED`。Task 可出现 `PENDING`、`RUNNING`、`SUCCESS`、`FAILED`、`CANCELED`；以实际返回状态为准。

原生操作参考：[PAUSE](https://doris.apache.org/docs/4.x/sql-manual/sql-statements/job/PAUSE-JOB/)、[RESUME](https://doris.apache.org/docs/4.x/sql-manual/sql-statements/job/RESUME-JOB/)、[DROP](https://doris.apache.org/docs/4.x/sql-manual/sql-statements/job/DROP-JOB/) 和 [CANCEL TASK](https://doris.apache.org/docs/4.x/sql-manual/sql-statements/job/CANCEL-TASK/)。平台通过专用操作工具按 Job ID 和名称核对后构造固定命令，不开放通用 DROP SQL。原生操作最终按名称定位，不支持客户端 Job ID 原子比较；外部客户端同时删除并新建同名 Job 的竞态不能被平台锁消除。

同一 Job 上次 Task 仍运行时，官方说明下一个周期会跳过；不能承诺每周期都执行、故障补跑或恰好一次。暂停或取消已运行任务不证明没有写入副作用。创建成功、Task 成功与目标数据可见须分开确认，幂等及补数按具体表模型和业务口径处理。

## 保存、运维和版本证据

官方 `CREATE JOB` 参考描述 Task 最近 100 条以及完成 Job 默认保留约 24 小时；4.1.5 源码的 `InsertJob.recordTasks` 使用 `max_persistence_task_count` 限制保留，并在小于 1 时不持久化。实际配置和版本决定可查范围。[4.1.5 InsertJob 源码](https://github.com/apache/doris/blob/917b20be838/fe/fe-core/src/main/java/org/apache/doris/job/extensions/insert/InsertJob.java)

官方参考列举 FE 侧 `job_dispatch_timer_job_thread_num`（分发线程，文档默认 2）、`job_dispatch_timer_job_queue_size`（分发队列，文档默认 1024）、`finished_job_cleanup_threshold_time_hour`（完成作业清理阈值，文档默认 24 小时）、`job_insert_task_consumer_thread_num`（INSERT 执行线程，文档列出 10，小于等于 0 时回退 5）。这些是文档描述，不代表某个集群的实际配置；大量同时触发可能排队，平台不自动修改 FE 配置。高可用不证明错过的周期已补跑或写入恰好一次。

2026-11-10 在共享单 FE/BE Doris `4.0.8-rc02-bc8ea1bac6d` 的本任务独立库观察到：跨 `USE` 数据库能查询同一 Job、跨库同名创建被拒、按名称可跨当前库暂停/恢复/删除；一次性 Job 的 Task 为 `SUCCESS`，目标表观察到写入。4.1.5 [JobManager 源码](https://github.com/apache/doris/blob/917b20be838/fe/fe-core/src/main/java/org/apache/doris/job/manager/JobManager.java) 的名称查重及生命周期查找遍历全局 Job 集合；这是源码证据，不等于已做 4.1.5 集群实机或多 FE、故障切换测试。

同日隔离集成测试覆盖平台创建、暂停、恢复、删除、取消运行中 Task 命令，以及时区变化、旧身份、重复尝试和模拟回执丢失；取消受理不代表已证明数据没有提交。实际 Codex CLI 加载插件并经 MCP 完成创建、读取、暂停、恢复和删除；该 CLI 测试的周期作业尚未到触发时间，任务列表为空，不能据此宣称实际导入成功。Doris 定时写入发生在平台请求结束后，平台不保证感知每次外部数据更新；使用平台查询缓存时须按业务新鲜度要求选择失效策略或绕过缓存。

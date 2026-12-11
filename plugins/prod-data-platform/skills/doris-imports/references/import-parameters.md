# Doris 导入参数与官方来源

本页说明 Doris 的机制；平台支持经审查的 Routine Load SQL、作业操作及受控 Stream Load 协议，并非所有 Doris 语句和参数均可通过平台守卫。配置参数应结合目标版本、目标表、源数据、网络及业务容错要求选择；不凭示例静默放宽质量阈值或添加 offset 策略。

Routine Load 的完整配置、单流多表与转换、官方默认值冲突及平台能力边界见 [专项参考](routine-load-reference.md)；以下表格只作快速索引。

## Routine Load

Doris 从 Kafka 持续消费并拆成微批子任务，每个子任务有独立导入事务；Exactly-Once 的范围是 Doris/Kafka 作业语义，不能推导为跨其他系统端到端保证。[Routine Load 手册](https://doris.apache.org/docs/4.x/data-operate/import/import-way/routine-load-manual/)、[CREATE ROUTINE LOAD](https://doris.apache.org/docs/4.x/sql-manual/sql-statements/data-modification/load-and-export/CREATE-ROUTINE-LOAD/)

| 参数或语法 | 原理和作用 |
| --- | --- |
| `db.job`、`ON table` | 作业所属数据库和目标表；名称与目标必须按实际权限和表结构确认。 |
| `kafka_broker_list`、`kafka_topic` | Kafka 引导地址和 Topic；连接由 Doris 节点发起，平台自身能访问 Kafka 不能证明 Doris 能访问。 |
| `kafka_partitions`、`kafka_offsets` | 分别指定分区及其一一对应的起始 offset；可使用数字、`OFFSET_BEGINNING`、`OFFSET_END` 或手册列出的时间形式。修改 offset 有跳读或重复风险。 |
| `property.kafka_default_offsets` | 未显式指定分区/offset 时的起点。官方 4.x CREATE 文档指出默认 `OFFSET_END`；新作业可能跳过已有消息，须向用户说明并按目标版本核验。 |
| `COLUMNS TERMINATED BY`、`COLUMNS` | CSV 分隔符，以及源字段到目标列的映射和转换；按真实数据格式和列语义指定。 |
| `WHERE`、`PRECEDING FILTER` | 分别控制转换后、转换前的筛选；条件过滤行与数据格式错误行的计数和容错含义不同。 |
| `format`、`jsonpaths`、`json_root`、`strip_outer_array` | 格式选择、JSON 字段提取、提取根节点、将最外层数组元素拆行；必须和实际消息结构一致。 |
| `desired_concurrent_number` | 期望的并发子任务数，不是实际并发承诺；实际还受 Kafka 分区、节点和 Doris 限制。 |
| `max_batch_interval`、`max_batch_rows`、`max_batch_size` | 分别限制子任务时间、读取行数和字节量，任一阈值达到即结束批次；影响延迟、资源和事务频率。 |
| `max_error_number`、`max_filter_ratio` | 采样窗口内的错误行数及比例门槛；前者窗口与 `max_batch_rows` 有关。超过阈值可暂停作业，WHERE 正常过滤不等于错误。不同版本默认和调整规则须查具体版本。 |
| `strict_mode`、`timezone` | 严格模式控制特定列类型转换失败的过滤；时区影响导入时涉及的时间函数与转换。严格模式不覆盖所有转换/范围问题。 |
| `enclose`、`escape` | CSV 字段包围符和转义符，用于字段内包含分隔符或包围符的情况；需与源文件编码一致。 |
| `send_batch_parallelism`、`load_to_single_tablet` | 前者控制导入批次发送并行度并受 BE 上限约束；后者仅适用于随机分桶 OLAP 表，将任务导入目标分区的单个 tablet。 |
| `partial_columns`、`ORDER BY` | 前者用于符合条件的 Unique Key Merge-on-Write 表部分列更新；后者指定 Unique Key 表的顺序列。应按目标表模型核对，动态多表有限制。 |
| `PARTITIONS`、`merge_type`、`DELETE ON` | 限定目标分区以及追加、合并或删除语义；后两者可能改变或删除已有行，须结合表模型和业务要求明确确认。 |
| `property.*` | Doris Kafka 客户端属性，可涉及 SSL/SASL、证书和密码；支持项、文件位置及版本须实际验证。密钥不放普通 SQL 编辑器、聊天、日志或审计。 |

其中 `property.security.protocol` 决定 Kafka 通信使用 PLAINTEXT、SSL 或 SASL；`property.sasl.mechanism` 选择认证机制，`property.sasl.username` 指定身份，`property.sasl.password` 是认证秘密；`property.ssl.ca.location` 指定 Doris 节点上的 CA 文件，`property.ssl.certificate.location` 和 `property.ssl.key.location` 指定客户端证书与私钥文件，`property.ssl.key.password` 解锁受保护私钥。路径由 Doris 节点解释，并须由集群运维预先配置；平台不会代为分发文件。具体协议组合与证书要求见 [Doris Kafka 安全认证示例](https://doris.apache.org/docs/4.x/data-operate/import/import-way/routine-load-manual/#kafka-security-authentication)。当前共享环境仅测试 PLAINTEXT；MCP 受保护输入链路验证使用了测试性质的虚拟密码，但不能证明 SASL/SSL 实际认证已经验证。

平台沿用现有非查询 SQL 删除审查，因此包含 `DELETE ON` 等明确删除语义的 SQL 当前会被拒绝。动态多表固定内部数据库、在确认数据库范围后允许消息选择表；平台不实现逐消息表白名单。不可用守卫外的 SQL 工具绕过这些限制。

`PAUSE` 暂停调度，允许后续 `RESUME` 从原进度恢复，已派发的子任务仍可能完成；`ALTER` 也须先暂停。`STOP` 则永久终止当前作业、不能恢复，如需再次导入必须创建新作业并明确新作业的 Kafka 起点。终止作业不等于删除已写入表的数据或 Kafka Topic。管理页默认不显示终态作业，需要勾选“包含历史”；MCP 列表须传 `includeHistory:true`，才能查询 Doris 仍保留的 `STOPPED` / `CANCELLED` 作业。历史保留期有限，查询缺失不证明作业从不存在。子任务查询是当前状态观察，失败不能当作空列表。暂停原因、原始属性和错误 URL 可能包含敏感信息。对应官方文档：[PAUSE](https://doris.apache.org/docs/4.x/sql-manual/sql-statements/data-modification/load-and-export/PAUSE-ROUTINE-LOAD/)、[RESUME](https://doris.apache.org/docs/4.x/sql-manual/sql-statements/data-modification/load-and-export/RESUME-ROUTINE-LOAD/)、[STOP](https://doris.apache.org/docs/4.x/sql-manual/sql-statements/data-modification/load-and-export/STOP-ROUTINE-LOAD/)、[ALTER](https://doris.apache.org/docs/4.x/sql-manual/sql-statements/data-modification/load-and-export/ALTER-ROUTINE-LOAD/)、[SHOW ROUTINE LOAD](https://doris.apache.org/docs/4.x/sql-manual/sql-statements/data-modification/load-and-export/SHOW-ROUTINE-LOAD/)、[SHOW ROUTINE LOAD TASK](https://doris.apache.org/docs/4.x/sql-manual/sql-statements/data-modification/load-and-export/SHOW-ROUTINE-LOAD-TASK/)。

平台只根据已知 Doris 内部代码将暂停原因归一为手动暂停、错误行过多、创建子任务失败、子任务中止、通用内部错误或无法恢复，其余原因显示不可用；不会返回其中可能包含敏感信息的消息。代码定义见 Apache Doris [4.0 源码](https://github.com/apache/doris/blob/branch-4.0/fe/fe-core/src/main/java/org/apache/doris/common/InternalErrorCode.java) 和 [4.1 源码](https://github.com/apache/doris/blob/branch-4.1/fe/fe-core/src/main/java/org/apache/doris/common/InternalErrorCode.java)。`tasks_aborted`、`internal_error`、`cannot_resume` 都不是 offset 越界的专有码；该故障及具体排查见 [Doris 数据操作 FAQ](https://doris.apache.org/docs/4.x/faq/data-faq/)。

默认值必须核对目标版本：共享 4.0.8-rc02 的隔离实验中未显式设置 `max_filter_ratio` 时，作业属性显示 `1.0`；当前 4.x CREATE 参考写 `0`，Routine Load 指南写 `1.0`，不能把任一值当成所有版本和部署的事实。其他冲突见专项参考。

## Stream Load

Stream Load 是单次 HTTP 导入；FE 可能返回 307 指向协调 BE。`Expect: 100-continue` 用于在发送请求体前处理服务器初步响应。必须验证目标与认证边界，不能无条件信任重定向或把任意用户 URL 当作目标。[Stream Load 手册](https://doris.apache.org/docs/4.x/data-operate/import/import-way/stream-load-manual/)

| 参数或结果 | 原理和作用 |
| --- | --- |
| `label` | 数据库内事务身份；发生响应丢失时用原 label 核对，存在同名 label 本身不证明内容和目标一致。 |
| `format`、`column_separator`、`line_delimiter` | 控制 CSV/JSON 解析、列分隔与行分隔；须和数据字节实际一致。 |
| `columns`、`where` | 列映射、转换和筛选；业务过滤行与错误行分别计数。 |
| `jsonpaths`、`json_root`、`strip_outer_array`、`read_json_by_line` | JSON 提取路径、根节点、数组拆行、逐行 JSON 模式；数组文件与逐行对象需要不同配置。 |
| `max_filter_ratio`、`strict_mode` | 分别控制错误行容忍比例及特定类型转换的严格性。官方 Stream Load 文档的 `max_filter_ratio` 默认 0；不能默默改成容忍错误。 |
| `timeout`、`timezone`、`partitions` | 控制导入等待预算、时间解释和目标分区；超时不证明写入未发生。 |
| `Status`、`NumberLoadedRows`、`NumberFilteredRows`、`NumberUnselectedRows` | 解析响应状态并分别报告实际入表、质量过滤和条件过滤；HTTP 200 不能单独证明导入成功。`Publish Timeout` 表示提交和可见性需区分。 |
| `PREPARE`、`COMMITTED`、`VISIBLE`、`ABORTED`、`UNKNOWN` | 通过原数据库和 label 查询事务状态；`COMMITTED` 可能尚未可见，`VISIBLE` 可见，`UNKNOWN` 或记录过期不能证明从未提交。见 [Get Load State](https://doris.apache.org/docs/4.x/admin-manual/open-api/fe-http/get-load-state/)。 |

平台目前的 `options` 只接受 `column_separator`、`line_delimiter`、`columns`、`where`、`jsonpaths`、`json_root`、`strip_outer_array`、`read_json_by_line`、`max_filter_ratio`、`strict_mode`、`timezone`、`timeout` 和 `partitions`。`format` 是单独字段，`label` 由平台随机生成并绑定操作；不接受任意 HTTP 头、地址、认证信息或删除模式。未列选项不表示 Doris 不支持，而是平台尚未开放。参数详见官方 [Stream Load 手册](https://doris.apache.org/docs/4.x/data-operate/import/import-way/stream-load-manual/)；Doris 节点对文件大小的限制另见 [BE 配置](https://doris.apache.org/docs/4.x/admin-manual/config/be-config/)。

平台默认 128 MiB 上限并不覆盖 Doris BE 自身的格式限制：官方 4.x 配置页中 `streaming_load_json_max_mb` 默认值为 100 MiB，实际配置和版本可能不同。创建前应核对目标 BE 的限制，尤其不要把平台配额当作 Doris 端的接收保证。

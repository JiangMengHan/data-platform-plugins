# Routine Load：能力、参数和边界核对

本参考按 2026-11 查阅的 Doris 4.x 官方资料整理，面向设计和审查，不是把 Doris 支持等同于平台 MCP 已开放或已实测。服务端审查具体 SQL、目标、用户权限和连接范围；Doris 最终判断语法及所选版本的参数。共享环境为 Doris **4.0.8-rc02**、单 FE/BE 和 Kafka 3.4 PLAINTEXT，不能代表 4.1、云原生多计算组、TLS、SASL 或多节点。不同版本、参数默认值和输出字段以目标实例为准。官方资料：[Routine Load 指南](https://doris.apache.org/docs/4.x/data-operate/import/import-way/routine-load-manual/)、[CREATE ROUTINE LOAD](https://doris.apache.org/docs/4.x/sql-manual/sql-statements/data-modification/load-and-export/CREATE-ROUTINE-LOAD/)、[ALTER ROUTINE LOAD](https://doris.apache.org/docs/4.x/sql-manual/sql-statements/data-modification/load-and-export/ALTER-ROUTINE-LOAD/)。

## 原理和平台范围

Doris 以一个长驻 Job 订阅一个 Kafka Topic；FE 将 Job 拆分为多个 Task，交给 BE 消费并通过各自事务提交，之后继续调度。一个 Task 的时间、行数或字节阈值达到后结束。官方描述的消费语义不构成跨其他系统的端到端恰好一次承诺；目标表模型、上游生产和新建作业重设 offset 都会影响最终结果。

| 场景 | Doris 官方能力 | 当前平台 / MCP 边界 |
| --- | --- | --- |
| 单 Topic → 单表 | `CREATE ROUTINE LOAD db.job ON table ... FROM KAFKA`，支持 CSV / JSON。 | 经 `doris_sql_execute` 提交完整 SQL，必须能识别内部 Catalog 的单一目标表；单表 JSON、CSV 及生命周期已有指定环境实测。 |
| 单 Topic → 多表 | 省略 `ON table`，由 Kafka Value 带表名前缀动态路由，见下节。 | 经 MCP 执行时须同时传 `confirmed:true` 和 `routineMultiTableConfirmed:true`。固定内部数据库及权限范围，Kafka 消息可选择库内动态目标表，包括未来新增表；平台无逐消息表白名单。 |
| 映射、表达式与过滤 | `COLUMNS`、`PRECEDING FILTER`、`WHERE` 可作用于单表导入。 | 依完整 SQL 审查和引擎版本判断；本地守卫已识别简单组合，但不代表每个函数或组合已在服务器验收。 |
| MERGE / DELETE | Doris 在相应 Unique Key 场景支持。 | 平台现有删除审查拒绝明确删除语义，包括 `DELETE ON`；不能绕过。 |
| 观察与管理 | 列表、任务、暂停、恢复、停止和暂停后修改。 | 列表/任务为受控字段；暂停/恢复/停止用专用 MCP，创建/修改用 SQL MCP。诊断的未返回字段是不可用，不是 0。 |

## 单流多表：数据库范围内动态路由

官方做法是创建作业时省略目标表，消息 **Value** 以 `表名|数据` 表示目标，例如 `evt_login|{"player_id":"p1"}` 或 `evt_logout|p1,2026-11-05`。表名必须与同库 Doris 表名精确匹配；表不存在或不兼容会导致导入失败。不是按 Kafka key 自动路由，也不是平台替用户动态建表。以下为语法示意，提交前须核对数据库级影响，并在 MCP 显式传 `routineMultiTableConfirmed:true`：

```sql
CREATE ROUTINE LOAD game_demo.multi_event_job
PROPERTIES ("format" = "json")
FROM KAFKA (
  "kafka_broker_list" = "broker:9092",
  "kafka_topic" = "events",
  "property.kafka_default_offsets" = "OFFSET_BEGINNING"
);
```

动态多表不支持 `COLUMNS` 的列映射和 `PRECEDING FILTER`，也不支持 `partial_columns`；`WHERE` 若使用必须引用各目标表都兼容的公共列，`PARTITION`、`ORDER BY`、合并模式等也必须满足每张目标表的模型和结构。不能用单表转换示例推断多表同样可用。是否支持其他子句，以实际 Doris 版本和[单流多表说明](https://doris.apache.org/docs/4.x/data-operate/import/import-way/routine-load-manual/#single-stream-multi-table-import)及 [CREATE 参考](https://doris.apache.org/docs/4.x/sql-manual/sql-statements/data-modification/load-and-export/CREATE-ROUTINE-LOAD/)为准。

## 数据映射、转换和过滤

处理顺序是解析源数据 → `PRECEDING FILTER` 判断原始字段 → `COLUMNS` 映射、表达式转换 → `WHERE` 判断转换后的结果 → 写入。`PRECEDING FILTER` 不能引用转换生成的列；原始 `\N` 此时仍按源字符串比较，若要按 SQL NULL 判断应考虑后置过滤。`WHERE` 正常排除的数据与质量错误过滤分别计数，不能把 `unselectedRows` 当作错误数。来源：[导入时数据转换](https://doris.apache.org/docs/4.x/data-operate/import/load-data-convert/)。

`COLUMNS` 中未对应目标表的临时列可接收源字段、参与后续表达式，也可用于跳过源列；源数据缺失的目标列按默认值、可空性及约束处理，无默认值且不可空可能失败。JSON 指定 `jsonpaths` 时先按路径顺序提取，再按 `COLUMNS` 映射；未指定路径时需要核对 JSON key 与目标/中间字段的对应关系。Doris 支持多种内置函数和表达式，但不能假定所有函数、UDF、嵌套表达式或结果类型在目标版本及平台守卫中均可用。

CSV 中空字段与 NULL 不应混为一谈。Doris 的转换和脏数据文档以 `\N` 表示 NULL，但当前 4.x Routine Load 指南有一处写成 `\n`，两处文字不一致；应检查真实消息字节并在目标版本验证，不能仅凭复制到 SQL 中的转义显示判断。平台对 SQL 字符串中的反斜杠有安全限制，不等于禁止 Kafka 消息体包含数据中的反斜杠。

以下是**单表语法示意**，目标表须预先有 `player_id`、`score`、`amount` 等列，且消息各列顺序与声明一致；其中 broker、Topic、库和作业名均为占位。提交前检查实际列、范围、Kafka 起点并让目标服务器审查；相同类别的 CSV 临时列、类型转换、前后过滤组合已在 4.0.8-rc02 隔离实验中验证，此示例本身和其他组合未逐项执行。

```sql
CREATE ROUTINE LOAD game_demo.score_job ON score_events
COLUMNS TERMINATED BY ",",
COLUMNS(player_id, score_raw, amount_raw,
        score = CAST(score_raw AS INT),
        amount = CAST(amount_raw AS DECIMAL(18, 2))),
PRECEDING FILTER player_id != '',
WHERE score >= 0
PROPERTIES ("format" = "csv", "strict_mode" = "true",
            "max_error_number" = "0", "max_filter_ratio" = "0")
FROM KAFKA ("kafka_broker_list" = "broker:9092", "kafka_topic" = "score_events",
            "property.kafka_default_offsets" = "OFFSET_BEGINNING");
```

## 创建语法与 load 子句

| 参数或子句 | 作用及主要边界 |
| --- | --- |
| `db.job`、`ON table`、`COMMENT` | 指定数据库/作业、单目标表、作业备注；只允许在已授权连接及数据库范围中执行。一个数据库同名活动作业不能并存，终态历史可能仍保留。 |
| `FROM KAFKA`、`kafka_broker_list`、`kafka_topic` | 消费源、broker 地址和一个 Topic。由 Doris 节点发起连接，平台主机可达不代表 FE/BE 可达。 |
| `WITH APPEND` / `WITH MERGE` / `WITH DELETE` | 正常追加、根据条件合并删除、删除；后两者受 Unique Key 等限制，平台明确删除语义不可提交。 |
| `COLUMNS TERMINATED BY` | CSV 字段分隔符，官方 CREATE 参考的默认值为制表符；每条 Kafka CSV 消息通常是一行。 |
| `COLUMNS(...)` | 源字段顺序、临时字段、目标字段表达式；单表与动态多表限制不同。 |
| `PRECEDING FILTER`、`WHERE` | 分别在转换前对原始列和转换后对结果筛选。 |
| `PARTITION(...)` | 约束目标分区；未声明时由 Doris 计算目标分区。数据不匹配分区不能当作成功写入。 |
| `DELETE ON` | MERGE 下指定删除标记条件，依目标 Unique Key 约束；当前平台拒绝。 |
| `ORDER BY` | Unique Key 的序列列顺序控制，不是对全部数据的排序保证；以目标表配置为准。 |

原生作业属性展示中可能出现 `column_separator`，SQL 创建时应按目标版本使用上述 `COLUMNS TERMINATED BY` 子句；平台把某名称列入非敏感白名单，并不证明 Doris 接受它作为 `PROPERTIES` 参数。

## 作业属性 `PROPERTIES`

值、默认值和范围以所部署 Doris 版本为准，不因文档存在示例就假设可在本平台提交。对于未列为平台非敏感白名单的属性，即使值本身并非秘密，当前也会走受保护输入槽；这不代表 Doris 一定接受该属性。最多 8 个独立秘密槽，按技能主文件绑定完整 SQL、用户和连接上下文。

| 属性 | 作用、约束和注意点 |
| --- | --- |
| `desired_concurrent_number` | 希望同时运行的子任务数；官方指南给出分区数、期望值、FE 作业并发上限三者取最小值的计算说明，实际还受可用 BE 及调度资源约束，不是吞吐保证。 |
| `max_batch_interval` | 每个子任务的最大时间，单位秒；不是端到端可见延迟 SLA。 |
| `max_batch_rows` | 每个子任务读取行数上限，并参与质量统计窗口；官方资料列出的下限为 200,000、默认 20,000,000，需核对版本。 |
| `max_batch_size` | 每个子任务读取字节上限；与时间、行数任一阈值先满足即结束。官方资料均写下限 100 MB、默认 1 GB，但两份 4.x 资料的上限不同，不能任选。 |
| `max_error_number` | 在以 `max_batch_rows × 10` 计的样本窗口内容许的质量错误行数，官方参考默认 0；超过门槛可使作业暂停，条件正常筛选不计入错误。 |
| `max_filter_ratio` | 同一统计语境下错误行比例阈值，范围 0..1；需与 `max_error_number` 一起设定，不代表平台应自动放宽。 |
| `strict_mode` | 官方参考默认关闭。对特定类型转换，非空原值转换为 NULL 时严格模式可将行过滤；函数计算本身产生的 NULL 不属于这一判断。原始 NULL、数值范围、字符串长度等情况另按类型、约束和版本处理，并非所有脏数据都由它检测。 |
| `timezone` | 影响导入中涉及的时区函数/转换；未设置时官方描述继承会话时区。选择具体时区并与业务数据匹配。 |
| `format` | Kafka 消息数据格式，官方 Routine Load 主要为 `csv`、`json`，CREATE 参考默认 CSV；不要把 Stream Load 的文件格式列表直接套用到 Routine Load。 |
| `jsonpaths` | JSON 路径数组，按顺序提取字段，之后与 `COLUMNS` 配合；默认未指定，路径缺失、顺序和目标类型都需检查。 |
| `json_root` | 先从 JSON 提取指定根节点，再解析字段；官方参考默认空，路径与消息结构须一致。 |
| `strip_outer_array` | 将顶层 JSON 数组元素拆成多行；官方参考默认 false，数组/换行组合需按版本核对。 |
| `num_as_string` | JSON 数值解析成字符串以降低大数/精确小数解析阶段的损失，官方 JSON 文档默认 false；最终仍需目标类型及范围能表示。见 [JSON 格式](https://doris.apache.org/docs/4.x/data-operate/import/file-format/json/)。 |
| `fuzzy_parse` | JSON 按既定字段布局快速解析，官方 JSON 文档的默认值为 false，启用需数据各行字段顺序一致；**官方文档冲突**：JSON 支持矩阵标为 Routine Load 不支持，ALTER 参考又列为可修改。未经目标版本实验不要推荐或承诺。 |
| `read_json_by_line` | 官方 JSON 格式矩阵称 Routine Load 内部固定逐行、不可配置；另一篇转换示例却出现该属性。不要照搬示例推断可配置，按版本和真实结果判定。 |
| `enclose`、`escape`、`trim_double_quotes` | CSV 单字节包围符和转义符、去除外层双引号；官方 CREATE 说明双引号包围时需配合 `trim_double_quotes`。平台 SQL 守卫拒绝有歧义的反斜杠字面量；`trim_double_quotes` 目前不在非敏感白名单，不应改用绕过路径。 |
| `send_batch_parallelism` | 导入批次的发送并行度，实际受 BE `max_send_batch_parallelism_per_job` 上限约束。 |
| `load_to_single_tablet` | 默认 false；每个目标分区仅选单 tablet 写入，官方限定随机分桶 OLAP 表；不是普通 HASH 分桶表的通用优化。 |
| `partial_columns` | 默认 false；Unique Key Merge-on-Write 表的固定列部分更新，动态多表不支持。 |
| `unique_key_update_mode` | `UPSERT` 全行、`UPDATE_FIXED_COLUMNS` 固定列、`UPDATE_FLEXIBLE_COLUMNS` 不同记录可更新不同列；灵活更新需 JSON 和表的 skip bitmap，不能与 `jsonpaths`、`fuzzy_parse`、`COLUMNS`、`WHERE` 组合。该项当前不在平台非敏感白名单，未在共享环境验证。 |
| `partial_update_new_key_behavior` | 部分列更新遇到新 key 时，`APPEND` 允许插入，`ERROR` 使导入失败；当前不在平台非敏感白名单，具体支持与版本见[列更新](https://doris.apache.org/docs/4.x/data-operate/update/partial-column-update/)。 |
| `compute_group` | 官方指南称 4.1.5 起仅存算分离支持、创建时绑定，需组存在及 `USAGE` 权限，不能使用保留名 `DEFAULT`；测试实例未验证。 |
| `exec_mem_limit` | 与单次查询/导入执行的内存限制有关，通常以字节表示；官方作业结果示例会展示该字段。不要把其他导入方式的默认值当作当前 Routine Load 版本默认，适用范围和是否可设置需核对版本。参考 [Doris 执行内存说明](https://doris.apache.org/docs/4.x/admin-manual/trouble-shooting/memory-management/memory-analysis/query-cancelled-after-query-memory-exceeded/)。 |
| `line_delimiter`、`skip_lines`、`compress_type` | CSV 官方矩阵称 Routine Load 不支持自定义行分隔、跳过行及文件压缩；Kafka 一条消息本身有边界。JSON 文件格式资料与其他版本可能不同，不能把 Stream Load 选项照搬。参考 [CSV 格式](https://doris.apache.org/docs/4.x/data-operate/import/file-format/csv/) 和 [JSON 格式](https://doris.apache.org/docs/4.x/data-operate/import/file-format/json/)。 |

**官方默认值存在差异**：同一 4.x 的 CREATE 参考和 Routine Load 指南分别给出 `desired_concurrent_number` 5 / 256、`max_batch_interval` 10 / 60 秒、`max_batch_size` 上限 10 GB / 1 GB、`max_filter_ratio` 0 / 1.0。共享 4.0.8-rc02 的一次未显式设置过滤比例的实验观察为 1.0。这些不能推出其他版本或实例；重要参数应明确指定，并以目标实例实际接受的行为为准。

官方[脏数据处理](https://doris.apache.org/docs/4.x/data-operate/import/handling-messy-data/)按 `filtered / (filtered + loaded)` 解释过滤比例，前置/后置条件产生的 `unselected` 不计入；Routine Load 的采样窗口、阈值联动和目标版本实现仍需结合实际作业核对。该页面与 CREATE 参考对部分 DECIMAL 越界示例的 strict-mode 处理描述并不一致，不能以一种示例覆盖所有类型；对具体数据先在隔离环境验证。

## Kafka 数据源属性

| 属性 | 作用及边界 |
| --- | --- |
| `kafka_broker_list` | 一个或多个 `host:port`，逗号分隔；Doris FE/BE 必须能解析和访问实际广播地址。 |
| `kafka_topic` | 要消费的单一 Topic；变更 Topic 是数据来源变更，不等于继续原进度。 |
| `kafka_partitions`、`kafka_offsets` | 分区和起点列表按位置一一对应；offset 为非负数、`OFFSET_BEGINNING`、`OFFSET_END` 或版本支持的时间；时间格式不能与 offset 格式混用。`OFFSET_BEGINNING` 指 Kafka 当前仍可读取的最早位置，不保证已经过期的数据可恢复。ALTER 参考仅允许修改当前消费分区，不用于新增分区。 |
| `property.kafka_default_offsets` | 未显式指定分区/offset 的默认起点；官方 CREATE 参考给出 `OFFSET_END`，可能跳过已有消息；新建作业必须显式核对需求与目标版本。 |
| `property.auto.offset.reset` | Kafka 客户端遇到无效或缺失位置时的重置策略；与 `kafka_default_offsets` 不同，`earliest` 只到当前保留起点，`latest` / END 可能跳过仍保留的数据。Doris 4.0.8-rc02 实测过期起点可能自动重置至末尾，须核对有效配置、日志与业务数据，不能仅凭 RUNNING 认定完整。具体策略需按版本和业务确认，见 [恢复与故障演练](routine-load-recovery.md)。 |
| `property.group.id`、`property.client.id` | Kafka 客户端身份标识；与其他消费者复用时必须核对影响，不把 group 名称当作 Doris 作业 ID。 |
| `property.security.protocol` | 选择 PLAINTEXT、SSL、SASL 等通信方式；具体组合以 Doris/客户端版本为准。 |
| `property.sasl.mechanism` / `property.sasl.mechanisms`、`property.sasl.username`、`property.sasl.password` | SASL 机制、用户名、密码；密码走受保护输入，不放聊天、普通 SQL 或日志。 |
| `property.sasl.kerberos.service.name`、`property.sasl.kerberos.principal`、`property.sasl.kerberos.keytab` | Kerberos 服务、主体和 keytab 位置；需 Doris 节点配置及授权，路径是服务端语义。 |
| `property.ssl.ca.location`、`property.ssl.certificate.location`、`property.ssl.key.location`、`property.ssl.key.password` | CA、客户端证书、私钥位置及解锁秘密；证书可能使用 `FILE:` 引用已创建文件，是否需要客户端证书取决于服务端认证配置。 |
| `property.enable.ssl.certificate.verification` | 控制证书验证，关闭会削弱身份验证；不要为排障静默关闭。 |
| `property.broker.version.fallback`、`property.enable.partition.eof` | Kafka 客户端旧版本兼容和分区末尾通知相关选项；需核对目标 librdkafka 版本，不能假定所有部署默认一致。 |
| 其他 `property.*` | Doris 接受的自定义项取决于其实际链接的 librdkafka 和版本，并非一个静态有限列表；完整名称、类型、取值和默认值查 [librdkafka 配置](https://github.com/confluentinc/librdkafka/blob/master/CONFIGURATION.md)。平台未知属性按敏感值处理，不能靠枚举猜测或把秘密写在明文 SQL。 |

官方支持的 Kafka 认证示例见 [Kafka 安全认证](https://doris.apache.org/docs/4.x/data-operate/import/import-way/routine-load-manual/#kafka-security-authentication)。不要把测试用虚拟密码当作 SASL/TLS 验收。

## 集群级参数与版本差异

以下为官方指南列出的 **FE/BE 配置**，不是 `PROPERTIES` 中的作业参数；查看或修改集群配置需要对应运维权限和单独授权，插件不会替用户修改它们。

| 配置 | 所在组件 | 作用 |
| --- | --- | --- |
| `max_routine_load_task_concurrent_num` | FE | 单作业子任务并发的集群上限。 |
| `max_routine_load_task_num_per_be`、`routine_load_thread_pool_size` | FE / BE | 单 BE 任务数与 BE 线程池容量，需要结合版本核对约束。 |
| `max_routine_load_job_num` | FE | 限制活动导入作业数。 |
| `max_tolerable_backend_down_num`、`period_of_auto_resume_min` | FE | 特定故障时是否允许自动恢复及其检查间隔；不意味着人工暂停或数据质量暂停会自动恢复。 |
| `max_consumer_num_per_group` | BE | 子任务内部可使用的消费者数量上限。 |
| `max_send_batch_parallelism_per_job` | BE | 导入批次发送并行度的上限。 |
| `kafka_broker_version_fallback` | BE | 旧 Kafka 兼容版本；老版本可能不支持按时间指定 offset。 |

## 生命周期、修改和诊断

`NEED_SCHEDULE` 等待调度，`RUNNING` 消费中，`PAUSED` 暂停且可恢复，`STOPPED` / `CANCELLED` 为终态。手动暂停与质量超限通常需要人工处理；部分 Kafka 暂时故障可能符合自动恢复条件，必须按目标版本及实际状态确认。暂停可能仍有已派发任务完成，不能以暂停响应立即证明无新数据。

只对 `PAUSED` 作业执行 `ALTER`，之后需显式 `RESUME`。官方 ALTER 参考列出的作业项包括 `desired_concurrent_number`、`max_error_number`、`max_batch_interval`、`max_batch_rows`、`max_batch_size`、`jsonpaths`、`json_root`、`strip_outer_array`、`strict_mode`、`timezone`、`num_as_string`、`fuzzy_parse`、`partial_columns`、`max_filter_ratio`；数据源项包括 broker、Topic、分区、offset 与自定义属性。另一篇[列更新参考](https://doris.apache.org/docs/4.x/data-operate/update/partial-column-update/)还给出修改 `unique_key_update_mode` 的例子；支持范围存在文档/版本差异。修改 offset、Topic 或认证前需单独说明影响，不能自动重置进度。

停止是不可恢复的终止，不删除已导入数据或 Kafka Topic；以后需要导入须新建作业并重新确认起点。页面默认不显示终态，需勾“包含历史”；MCP 列表传 `includeHistory:true`，只可查 Doris 尚保留的历史。官方来源：[PAUSE](https://doris.apache.org/docs/4.x/sql-manual/sql-statements/data-modification/load-and-export/PAUSE-ROUTINE-LOAD/)、[RESUME](https://doris.apache.org/docs/4.x/sql-manual/sql-statements/data-modification/load-and-export/RESUME-ROUTINE-LOAD/)、[STOP](https://doris.apache.org/docs/4.x/sql-manual/sql-statements/data-modification/load-and-export/STOP-ROUTINE-LOAD/)、[SHOW](https://doris.apache.org/docs/4.x/sql-manual/sql-statements/data-modification/load-and-export/SHOW-ROUTINE-LOAD/)。

常见问题按证据处理：质量阈值超限先查可安全读取的统计并核对源数据；offset out of range 需检查 Kafka 保留、分区和现有进度，不能自动跳到最新；Kafka 网络错误要同时检查 Doris 节点的 DNS、broker 广播地址及认证；证书错误先核对 CA、证书、时间和主机名。平台不透传 `ErrorLogUrls`、原始错误或未经安全审查的作业定义，不直接访问任意诊断 URL。`SHOW ROUTINE LOAD TASK` 查询当前子任务，不提供终态作业的历史子任务。当前 4.0.8-rc02 测试中，停止作业后 Doris 拒绝该查询；旧平台误报 `database_unavailable`，现按已确认的同一作业终态返回 `doris_routine_tasks_unavailable`，应查包含历史的作业列表，而不是视为空列表或数据库故障。查询期间若状态变化，仅在复查同一 ID 为终态后才作该归类；无法复核时保留原错误。任务和统计字段受 Doris 版本、调度和保留影响。来源：[Routine Load 常见问题](https://doris.apache.org/docs/4.x/data-operate/import/import-way/routine-load-manual/#frequently-asked-questions-faq)、[SHOW TASK](https://doris.apache.org/docs/4.x/sql-manual/sql-statements/data-modification/load-and-export/SHOW-ROUTINE-LOAD-TASK/)。

### 作业与子任务可观察字段

Doris 原生 `SHOW ROUTINE LOAD` 还可能包含 `IsMultiTable`、`DataSourceType`、`Lag`、`CustomProperties`、`ErrorLogUrls`、`OtherMsg`、`FirstErrorMsg`、`User`、`Comment`、`ComputeGroup` 等；不同版本与权限下字段可变。当前 MCP 列表只返回审查过的 `id`、`name`、`database`、`table`、`isMultiTable`、`state`、`topic`、`concurrency`、`loadedRows`、`errorRows`、`createdAt`、`pausedAt`、`endedAt`、归一化 `pauseReason`，以及可解析的 `progress`、`properties`；当前不返回 `unselectedRows`、Lag、原始错误或秘密配置。`isMultiTable:null` 表示 Doris 没有提供可识别结果，不应猜测。

`properties` 当前只安全暴露 `desired_concurrent_number`、`current_concurrent_number`、`max_batch_interval`、`max_batch_rows`、`max_batch_size`、`max_error_number`、`max_filter_ratio`、`format`、`strict_mode` 中可识别的值，不代表其他属性未配置。子任务可观察 `id`、`jobId`、`txnId`、`txnStatus`、`createdAt`、`startedAt`、`timeout`、`backendId`、`startOffset`；缺失或 null 表示不可用。Doris 正常消费时的数字 Progress 按已消费 offset 展示；但创建或人工修改起点后即可能显示起点减 1，不能单凭数字认定该消息已写入。Task 起始 offset、Kafka 末尾 offset 和各类标记不是同一个量，见 [恢复与故障演练](routine-load-recovery.md)。

原生 [SHOW CREATE ROUTINE LOAD](https://doris.apache.org/docs/4.x/sql-manual/sql-statements/data-modification/load-and-export/SHOW-CREATE-ROUTINE-LOAD/) 可显示定义和待消费 offset，但官方说明其中进度可能不是实时值；Doris 不同版本的敏感属性遮蔽行为不同，4.0.8-rc02 不可默认具有正式版遮蔽修复。当前平台不提供不经安全验证的原始创建 SQL，也不能把遮蔽结果当成完整可执行 SQL。

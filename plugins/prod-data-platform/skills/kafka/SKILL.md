---
name: prod-data-platform-kafka
description: 线上：通过数据开发平台查看 Kafka 集群、创建和浏览 Topic、查询消费组与位点，以及读取或发送测试消息。
---

**当前环境：线上。** 只有用户对当前任务明确要求连接线上时才使用 `prod-data-platform` 对应的 MCP 工具，不混用测试服。环境不明确时先询问。只读授权不含写入。线上删除须先说明目标、影响和恢复限制，取得明确确认。

# Kafka 管理

先区分查看消息、向 Topic 发送、转换消息与实际入仓。采样先核实分区和时间范围。发消息先核实集群和下游副作用，确认分区位点后按[ETL 运行](../data-etl/SKILL.md)和 [Doris 消费](../doris-imports/SKILL.md)继续核实。

查找工具、确认要求或必填参数时，按需查[本模块工具表](references/tools.md)。

已知名称优先直接查询详情。枚举大量 Topic 或消费组时先筛选，按下方的目录版本翻页。消息样本指定分区和模式，默认 20、最多 100 条。每次只发一条，`value` 与 `tombstone:true` 二选一。最多 100 个 Header，Key、Value 和 Header 名值按传入文本合计不超过 1 MiB，Base64 也按编码后计算。消息发送和建 Topic 前先保存 `attemptId`，响应丢失先核对原尝试。

多项关联业务操作或单项高风险操作（含线上删除）先按[任务方案与高风险操作确认](../task-planning/SKILL.md)核对影响并取得明确认可。已批准的同一方案无需逐步重复确认。

规划、新建或改造 Topic 时，先读取[多项目数据开发规范](../development-standards/SKILL.md)。已有 Topic 沿用实际名称和配置，不因规范不符而调整。

涉及数据或 Topic 的业务含义时，按[业务知识工作流](../knowledge/SKILL.md)优先检索，并按该技能主动记录符合条件的长期业务逻辑。

使用平台部署配置的单个内部 Kafka 集群；无需在工具中填写 Kafka 地址、用户名或密码。先调用 `kafka_cluster_get` 或 `kafka_cluster_test`；`configured=false` 表示尚未配置，连接失败不是空集群。所有能力沿用当前平台管理员权限。本组工具不提供删除 Topic、修改已有 Topic 或重置位点。平台数据 ETL 使用独立技能，须先发现对应服务端工具；技能文件存在不代表该功能已开放。

需要在工作空间长期运行 Python 消息转换时，按[常驻任务的 Kafka SDK](../resident-tasks/references/kafka.md)核对输入输出、首次起点、组身份与事务。托管 Kafka 和数据 ETL 分别管理，不能互换消费进度、重放命令或回执。采样结果不能证明事务已提交。

### 浏览和分段读取

1. `kafka_topic_list` 和 `kafka_group_list` 按名称筛选、排序后切页。`page` 从 1 起，`pageSize` 默认 20、最大 100。第一响应保留 `total` 和 `catalogVersion`，续页保持筛选项及页长，传 `expectedCatalogVersion` 为初始版本。遇 `kafka_catalog_changed` 时放弃这轮拼接并刷新第一页。读取完毕再核对去重数量是否等于 `total`。
2. 列表版本只比对匹配的名称及 Kafka 可提供的 Topic ID。指标、分区状态、组成员和位点仍是各次观察。同名消费组被重建不一定能识别。旧工具没有版本字段时，标注观察不一致的风险。
3. 列表不再按匹配超过一万项拒绝。Broker 仍可能返回完整元数据，平台只取当页消费组的详情。名称索引按 32 MiB 预算估算。`kafka_limit_exceeded` 时进一步缩小筛选范围。因 Broker 响应过大或不可用而失败时，改用已知准确名称查询详情，不能把失败当空列表。

- `kafka_topic_list`：可传 `keyword`、`page`、`pageSize` 和 `includeInternal`；默认 page=1、pageSize=20，`total` 是筛选后数量。`kafka_topic_get` 传 `topic`，默认返回分区、Leader、副本、ISR、起止位点和配置；只需要部分信息时，可传 `sections:["summary"]`、`["partitions"]`、`["offsets"]` 或 `["configs"]`，也可组合。`offsets` 同时包含分区信息；未选择的字段不返回，不代表空值。配置中的敏感值仍隐藏。
- `kafka_topic_offsets`：传 `topic`、`mode`（`EARLIEST`、`LATEST`、`TIMESTAMP`）；时间模式传 Unix 毫秒 `timestamp`。offset 返回十进制字符串，末尾位置是下一条写入位置。
- `kafka_group_list`：可传 `keyword`、`page`、`pageSize`，`total` 是筛选后数量；先筛选组名再查询当前页的状态和成员数。`kafka_group_get` 传消费组 `id`，默认查看成员、各分区已提交 offset、末尾和 lag；仅需状态或成员时，可传 `sections:["summary"]` 或 `["members"]`，按需选择 `["partitions"]` 查询位点与 lag。未选择的字段不会返回。分页和详情均为 `best_effort` 当前观察，并非跨页或各字段一致快照；null 是不可用或没有提交，不能填 0；offset 差不保证是精确消息条数。
- Topic 或消费组详情选择分区信息时，可传 `partitionPage`（从 1 开始）和 `partitionPageSize`（默认及上限 100）限制本次返回；分页须显式选择含分区的 `sections`，例如 Topic 使用 `sections:["partitions"]` 或 `["offsets"]`，消费组使用 `sections:["partitions"]`；不能只在默认详情上加分页。结果 `partitionPagination` 给出页码、总数和 `hasMore`。分页按分区身份排序，不保证跨请求快照；Kafka 本身仍可能读取全部位点和 lag，分页只限制返回内容。
- `kafka_message_sample_checked`：必须明确传 `topic` 和单个 `partition`，可传 `mode`（`EARLIEST`、`OFFSET`、`TIMESTAMP`、`RECENT`，默认 `RECENT`）；`OFFSET` 模式还要传十进制字符串 `offset`，`TIMESTAMP` 传 Unix 毫秒 `timestamp`，`limit` 默认 20、最多 100。结果中的 `topic`、`partition`、`mode` 表示本次样本范围；单分区样本不能代表整个 Topic。近期样本只做有界回看，`truncated=true` 表示达到读取预算；读取不加入业务消费组、不提交位点。样本使用客户端默认的 `read_uncommitted`，可能包含尚未提交或已中止的事务记录；不能当作 ETL 的 `read_committed` 消费结果。二进制值以 Base64 和对应编码标记返回；null Header 值会显示为空字符串，不能据此保真复制。
### 创建和发送

先确定实际集群、Topic 与预期影响。`kafka_topic_create` 和 `kafka_message_send` 都需取得本次明确授权并传 `confirmed:true`。各命令调用前各自生成并保留新的 32 位小写十六进制 `attemptId`，该字段可选，仅用于查证。已批准同一方案时按范围执行。

- `kafka_topic_create` 传 `name`、`partitions`、`replicationFactor`。可选 `configs` 为字符串键值对象，省略配置由 Broker 决定。先查看 [Topic 参数与官方来源](references/topic-config.md)。
- `kafka_message_send` 传 `topic`、`value`，可选 `key`、`partition`、`headers` 和 `encoding`（`text` / `base64`，默认 text）；发送一条真实消息。发送 Kafka null Value 时省略 `value` 并设 `tombstone:true`，空字符串与 null 不同。顶层 `encoding` 同时作用于 Key 和 Value；混合文本及二进制时，应将两者都按所选编码提交。Headers 是按顺序排列的 `{name,value,encoding?}` 数组，各 Header 独立指定编码；该格式无法还原 null Header 值。Broker 确认只表示消息写入 Kafka，不代表 Doris 已导入；读取事务输出时，下游需使用 `read_committed` 才能避免读取未提交或已中止的事务记录。

发送前核对实际集群、Topic、消息数量、业务含义、Key、分区、下游影响及是否为 tombstone。测试消息也可能触发入库和通知，只有明确批准真实发送时才能发送。只验证转换逻辑时，优先在授权范围内使用 `data_etl_preview` 或本地样本，不向业务 Topic 投递。

成功发送后记录 Topic、`partition` 和十进制字符串 `offset`，不要在错误或日志中复制消息内容。超时或断连时，用 `operation_attempt_get` 传原 `tool` 和原 `attemptId`，不能把 Topic 名当成 `resourceId`。仅在本人、工具和尝试能对应唯一成功事实时确认成功。发送有完整证据时另返回分区和位点，旧记录缺失的坐标不能填零。查无记录、存在歧义或回执缺失时说明证据缺口，不重发。不能单凭同名 Topic 或相同 Key 判定本次成功。若原操作日志中有 `targetObservation`，将其当作目标配置或身份的辅助观测。`configuration_matches` 只能说明配置匹配，`same_topic` 也不能证明消息已写入。发现 `identity_changed` 时停止把同名 Topic 关联到原操作。

已确认发送但目标缺行时，按 [Kafka 到 Doris 的证据顺序](../data-etl/SKILL.md#从-kafka-核对到-doris) 逐段定位。

Kafka 到 Doris：先核对 Topic、分区和保留范围，再使用 Doris 导入技能创建/查看 Routine Load，并检查目标表。暂停可恢复、停止不可恢复；手动重建时按分区及业务 ID 对账。官方 [Routine Load](https://doris.apache.org/docs/4.x/data-operate/import/import-way/routine-load-manual/)。

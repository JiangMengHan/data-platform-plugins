---
name: prod-data-platform-kafka
description: 线上：通过数据开发平台查看 Kafka 集群、创建和浏览 Topic、查询消费组与位点，以及读取或发送测试消息。
---

**当前环境：线上。** 只有用户对当前任务明确要求连接线上时才使用 `prod-data-platform` 对应的 MCP 工具，不混用测试服。环境不明确时先询问。只读授权不含写入。线上删除须先说明目标、影响和恢复限制，取得明确确认。

# Kafka 管理

查找工具、确认要求或必填参数时，按需查[本模块工具表](references/tools.md)。

Topic 和消费组列表先筛选，匹配超过 10000 项会整体失败，缩小关键词比单纯减小页长有效。消息样本指定分区和模式，默认 20、最多 100 条。每次只发一条，`value` 与 `tombstone:true` 二选一。最多 100 个 Header，Key、Value 和 Header 名值按传入文本合计不超过 1 MiB，Base64 也按编码后计算。消息发送没有调用方尝试号，响应丢失不自动重发。

多项关联业务操作或单项高风险操作（含线上删除）先按[任务方案与高风险操作确认](../task-planning/SKILL.md)核对影响并取得明确认可。已批准的同一方案无需逐步重复确认。

规划、新建或改造 Topic 时，先读取[多项目数据开发规范](../development-standards/SKILL.md)。已有 Topic 沿用实际名称和配置，不因规范不符而调整。

涉及数据或 Topic 的业务含义时，按[业务知识工作流](../knowledge/SKILL.md)优先检索，并按该技能主动记录符合条件的长期业务逻辑。

使用平台部署配置的单个内部 Kafka 集群；无需在工具中填写 Kafka 地址、用户名或密码。先调用 `kafka_cluster_get` 或 `kafka_cluster_test`；`configured=false` 表示尚未配置，连接失败不是空集群。所有能力沿用当前平台管理员权限。本组工具不提供删除 Topic、修改已有 Topic 或重置位点。平台数据 ETL 使用独立技能，须先发现对应服务端工具；技能文件存在不代表该功能已开放。

- `kafka_topic_list`：可传 `keyword`、`page`、`pageSize` 和 `includeInternal`；默认 page=1、pageSize=20，`total` 是筛选后数量。`kafka_topic_get` 传 `topic`，默认返回分区、Leader、副本、ISR、起止位点和配置；只需要部分信息时，可传 `sections:["summary"]`、`["partitions"]`、`["offsets"]` 或 `["configs"]`，也可组合。`offsets` 同时包含分区信息；未选择的字段不返回，不代表空值。配置中的敏感值仍隐藏。
- `kafka_topic_create`：传 `name`、`partitions`、`replicationFactor` 和可选 `configs`（字符串键值对象）；按用户授权创建，省略配置由 Broker 决定。先查看 [Topic 参数与官方来源](references/topic-config.md)。
- `kafka_topic_offsets`：传 `topic`、`mode`（`EARLIEST`、`LATEST`、`TIMESTAMP`）；时间模式传 Unix 毫秒 `timestamp`。offset 返回十进制字符串，末尾位置是下一条写入位置。
- `kafka_group_list`：可传 `keyword`、`page`、`pageSize`，`total` 是筛选后数量；先筛选组名再查询当前页的状态和成员数。`kafka_group_get` 传消费组 `id`，默认查看成员、各分区已提交 offset、末尾和 lag；仅需状态或成员时，可传 `sections:["summary"]` 或 `["members"]`，按需选择 `["partitions"]` 查询位点与 lag。未选择的字段不会返回。分页和详情均为 `best_effort` 当前观察，并非跨页或各字段一致快照；null 是不可用或没有提交，不能填 0；offset 差不保证是精确消息条数。
- Topic 或消费组详情选择分区信息时，可传 `partitionPage`（从 1 开始）和 `partitionPageSize`（默认及上限 100）限制本次返回；分页须显式选择含分区的 `sections`，例如 Topic 使用 `sections:["partitions"]` 或 `["offsets"]`，消费组使用 `sections:["partitions"]`；不能只在默认详情上加分页。结果 `partitionPagination` 给出页码、总数和 `hasMore`。分页按分区身份排序，不保证跨请求快照；Kafka 本身仍可能读取全部位点和 lag，分页只限制返回内容。
- `kafka_message_sample_checked`：必须明确传 `topic` 和单个 `partition`，可传 `mode`（`EARLIEST`、`OFFSET`、`TIMESTAMP`、`RECENT`，默认 `RECENT`）；`OFFSET` 模式还要传十进制字符串 `offset`，`TIMESTAMP` 传 Unix 毫秒 `timestamp`，`limit` 默认 20、最多 100。结果中的 `topic`、`partition`、`mode` 表示本次样本范围；单分区样本不能代表整个 Topic。近期样本只做有界回看，`truncated=true` 表示达到读取预算；读取不加入业务消费组、不提交位点。样本使用客户端默认的 `read_uncommitted`，可能包含尚未提交或已中止的事务记录；不能当作 ETL 的 `read_committed` 消费结果。二进制值以 Base64 和对应编码标记返回；null Header 值会显示为空字符串，不能据此保真复制。
- `kafka_message_send`：传 `topic`、`value`，可选 `key`、`partition`、`headers` 和 `encoding`（`text` / `base64`，默认 text）；发送一条真实消息。发送 Kafka null Value 时省略 `value` 并设 `tombstone:true`，空字符串与 null 不同。顶层 `encoding` 同时作用于 Key 和 Value；混合文本及二进制时，应将两者都按所选编码提交。Headers 是按顺序排列的 `{name,value,encoding?}` 数组，各 Header 独立指定编码；该格式无法还原 null Header 值。Broker 确认只表示消息写入 Kafka，不代表 Doris 已导入；读取事务输出时，下游需使用 `read_committed` 才能避免读取未提交或已中止的事务记录。

`kafka_topic_create` 和 `kafka_message_send` 没有通用 `confirmed` 字段，仍要有相应授权。发送前核对实际集群、Topic、消息数量、业务含义、Key、分区、下游影响及是否为 tombstone。测试消息也可能触发入库和通知，只有明确批准真实发送时才能发送。只验证转换逻辑时，优先在授权范围内使用 `data_etl_preview` 或本地样本，不向业务 Topic 投递。

根据用户授权执行创建和发送，不要在错误或日志中复制消息内容。超时或断连后结果未知时不要自动重发；可查看 Topic、样本和下游结果，但不能仅凭同名 Topic 或相同 Key 断定某次请求成功。

Kafka 到 Doris：先核对 Topic、分区和保留范围，再使用 Doris 导入技能创建/查看 Routine Load，并检查目标表。暂停可恢复、停止不可恢复；手动重建时按分区及业务 ID 对账。官方 [Routine Load](https://doris.apache.org/docs/4.x/data-operate/import/import-way/routine-load-manual/)。

# 工具用途、限制与参数

先按用途选工具，再核对影响和参数。表内为源码声明的根字段，空格分隔。嵌套结构、互斥或按条件必填项看本次工具签名和该技能流程。部署缺少工具或字段时停止依赖它的步骤，不擅自删参数。

命令·确认、命令·确认影响和确认指纹的测试须在本人明确认可本次操作后传 `confirmed: true`。标为确认影响的工具遇危险操作还须明确授权并传 `impactConfirmed: true`。无确认字段仍需相应授权。查询可能执行 SQL、读取敏感结果或消耗资源。`PROFILE` 须明确同意并传 `confirmExecution: true`。

| 工具 | 行为 | 用途与限制 | 声明必填 | 其他根字段 |
|---|---|---|---|---|
| `kafka_cluster_get` | 查询 | 读取部署配置的 Kafka 集群和 Broker；未配置时 configured=false。 | — | — |
| `kafka_cluster_test` | 测试集群 | 测试平台到部署配置的 Kafka 集群的当前连接。 | — | — |
| `kafka_group_get` | 查询 | 查看消费组成员、分区、已提交位点和积压。 | `id` | `partitionPage` `partitionPageSize` `sections` |
| `kafka_group_list` | 查询 | 按组名筛选排序，仅读取当页组详情。续页可用 expectedCatalogVersion 核对组名列表一致性。成员数及状态是本次观测。 | — | `expectedCatalogVersion` `includeInternal` `keyword` `page` `pageSize` |
| `kafka_message_sample_checked` | 查询 | 读取明确指定 Topic 和 partition 的有界单分区消息样本；不加入消费组、不提交位点。 | `topic` `partition` | `limit` `mode` `offset` `timestamp` |
| `kafka_message_send` | 命令·确认 | 确认后向 Kafka Topic 发送一条真实消息。保存 attemptId，原结果不明用 operation_attempt_get 核对分区和位点，Kafka 成功不代表下游已消费。 | `confirmed` `topic` | `attemptId` `encoding` `headers` `key` `partition` `tombstone` `value` |
| `kafka_topic_create` | 命令·确认 | 确认后创建真实 Kafka Topic。建议保存 attemptId，原结果不明用 operation_attempt_get 核对，不重发。 | `confirmed` `name` `partitions` `replicationFactor` | `attemptId` `configs` |
| `kafka_topic_get` | 查询 | 查询 Kafka Topic 的分区、副本、位点和配置。 | `topic` | `partitionPage` `partitionPageSize` `sections` |
| `kafka_topic_list` | 查询 | 按名称筛选并按 Topic 名排序分页。续页传首个响应的 catalogVersion 到 expectedCatalogVersion，变化时从第一页重新查询。Kafka 仍读取全量元数据。 | — | `expectedCatalogVersion` `includeInternal` `keyword` `page` `pageSize` |
| `kafka_topic_offsets` | 查询 | 查询 Topic 每个分区的最早、末尾或指定时间对应 offset；offset 为字符串。 | `topic` `mode` | `timestamp` |

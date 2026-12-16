# 工具参数速查

按工具全名定位。表内为源码声明的根字段，空格分隔。嵌套结构、互斥或按条件必填项看本次工具签名和该技能流程。部署缺少工具或字段时停止依赖它的步骤，不擅自删参数。

命令·确认和确认指纹的测试须在本人明确认可本次操作后传 `confirmed: true`。无确认字段仍需相应授权。查询可能执行 SQL、读取敏感结果或消耗资源。`PROFILE` 须明确同意并传 `confirmExecution: true`。

| 工具 | 行为 | 声明必填 | 其他根字段 |
|---|---|---|---|
| `kafka_cluster_get` | 查询 | — | — |
| `kafka_cluster_test` | 测试集群 | — | — |
| `kafka_group_get` | 查询 | `id` | `partitionPage` `partitionPageSize` `sections` |
| `kafka_group_list` | 查询 | — | `includeInternal` `keyword` `page` `pageSize` |
| `kafka_message_sample_checked` | 查询 | `topic` `partition` | `limit` `mode` `offset` `timestamp` |
| `kafka_message_send` | 命令·无确认字段 | `topic` | `encoding` `headers` `key` `partition` `tombstone` `value` |
| `kafka_topic_create` | 命令·无确认字段 | `name` `partitions` `replicationFactor` | `configs` |
| `kafka_topic_get` | 查询 | `topic` | `partitionPage` `partitionPageSize` `sections` |
| `kafka_topic_list` | 查询 | — | `includeInternal` `keyword` `page` `pageSize` |
| `kafka_topic_offsets` | 查询 | `topic` `mode` | `timestamp` |

# 工具参数速查

按工具全名定位。表内为源码声明的根字段，空格分隔。嵌套结构、互斥或按条件必填项看本次工具签名和该技能流程。部署缺少工具或字段时停止依赖它的步骤，不擅自删参数。

命令·确认和确认指纹的测试须在本人明确认可本次操作后传 `confirmed: true`。无确认字段仍需相应授权。查询可能执行 SQL、读取敏感结果或消耗资源。`PROFILE` 须明确同意并传 `confirmExecution: true`。

| 工具 | 行为 | 声明必填 | 其他根字段 |
|---|---|---|---|
| `connection_candidates` | 查询 | — | `enabled` `groupId` `keyword` `page` `pageSize` `type` `ungrouped` |
| `connection_columns` | 查询 | `id` `object` | — |
| `connection_columns_batch` | 查询 | `id` `database` `tables` | — |
| `connection_create` | 命令·确认 | `poolConfig` `name` `credentialAction` `confirmed` `type` `host` `port` `username` `tlsMode` | `allowEmptyPassword` `database` `description` `doris` `groupId` `id` `identifier` `inputRef` `revision` `sessionParameters` `ssh` |
| `connection_credential_revoke` | 命令·确认 | `id` `revision` `confirmed` `versionId` | — |
| `connection_credential_versions` | 查询 | `id` | `cursor` `pageSize` |
| `connection_delete` | 命令·确认 | `id` `revision` `confirmed` | — |
| `connection_dependencies` | 查询 | `id` | `page` `pageSize` |
| `connection_get` | 查询 | `id` | — |
| `connection_group_create` | 命令·确认 | `confirmed` `name` | — |
| `connection_group_delete` | 命令·确认 | `id` `revision` `confirmed` | — |
| `connection_group_list` | 查询 | — | — |
| `connection_group_update` | 命令·确认 | `id` `revision` `confirmed` `name` | — |
| `connection_list` | 查询 | — | `enabled` `groupId` `keyword` `page` `pageSize` `type` `ungrouped` |
| `connection_namespaces` | 查询 | `id` | `object` |
| `connection_preview` | 查询 | `id` `object` | — |
| `connection_primary_doris_get` | 查询 | — | — |
| `connection_primary_doris_set` | 命令·确认 | `confirmed` `input` | — |
| `connection_set_enabled` | 命令·确认 | `id` `revision` `confirmed` `enabled` | — |
| `connection_table_ddl` | 查询 | `id` `object` | — |
| `connection_tables` | 查询 | `id` `object` | — |
| `connection_test` | 测试并记录观测 | `id` | — |
| `connection_test_draft` | 测试·换密时消费引用 | `poolConfig` `name` `credentialAction` `type` `host` `port` `username` `tlsMode` | `allowEmptyPassword` `database` `description` `doris` `groupId` `id` `identifier` `inputRef` `revision` `sessionParameters` `ssh` |
| `connection_types` | 查询 | — | — |
| `connection_update` | 命令·确认 | `poolConfig` `name` `credentialAction` `confirmed` `id` `revision` `type` `host` `port` `username` `tlsMode` | `allowEmptyPassword` `database` `description` `doris` `groupId` `identifier` `inputRef` `sessionParameters` `ssh` |
| `sql_console_attempt_get` | 查询 | `connectionId` `attemptId` | — |
| `sql_console_execute` | 命令·确认 | `confirmed` `connectionId` `expectedRuntimeGeneration` `attemptId` `sql` | `database` `maxBytes` `maxRows` |
| `sql_console_metadata` | 查询 | `connectionId` `expectedRuntimeGeneration` `kind` | `database` `keyword` `objectName` `objectType` `page` `schema` `table` |
| `sql_console_query_cancel` | 命令·确认 | `confirmed` `connectionId` `attemptId` | — |
| `sql_console_query_get` | 查询 | `connectionId` `attemptId` | — |
| `sql_console_query_start` | 启动远程查询 | `connectionId` `expectedRuntimeGeneration` `attemptId` `sql` | `database` `maxRows` |
| `ssh_bastion_create` | 命令·确认 | `confirmed` `input` `inputRef` | — |
| `ssh_bastion_delete` | 命令·确认 | `id` `revision` `confirmed` | — |
| `ssh_bastion_get` | 查询 | `id` | — |
| `ssh_bastion_host_key` | 查询 | `host` `port` | — |
| `ssh_bastion_list` | 查询 | — | — |
| `ssh_bastion_set_enabled` | 命令·确认 | `id` `revision` `confirmed` `enabled` | — |
| `ssh_bastion_test` | 查询 | `id` | — |
| `ssh_bastion_test_draft` | 测试·确认指纹并消费引用 | `confirmed` `input` `inputRef` | — |
| `ssh_bastion_update` | 命令·确认 | `id` `confirmed` `input` `credentialAction` | `inputRef` |

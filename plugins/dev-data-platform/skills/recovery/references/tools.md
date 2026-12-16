# 工具参数速查

按工具全名定位。表内为源码声明的根字段，空格分隔。嵌套结构、互斥或按条件必填项看本次工具签名和该技能流程。部署缺少工具或字段时停止依赖它的步骤，不擅自删参数。

命令·确认和确认指纹的测试须在本人明确认可本次操作后传 `confirmed: true`。无确认字段仍需相应授权。查询可能执行 SQL、读取敏感结果或消耗资源。`PROFILE` 须明确同意并传 `confirmExecution: true`。

| 工具 | 行为 | 声明必填 | 其他根字段 |
|---|---|---|---|
| `data_api_cache_clear` | 命令·确认 | `namespaceId` `revision` `confirmed` | `attemptId` |
| `data_api_cache_current_namespace` | 查询 | `id` | — |
| `data_api_cache_delete_entry` | 命令·确认 | `namespaceId` `revision` `confirmed` `entryId` `generation` | `attemptId` |
| `data_api_cache_entries` | 查询 | `namespaceId` | `page` `pageSize` |
| `data_api_cache_entry` | 查询 | `namespaceId` `keyJSON` | `includeContent` `maxBytes` |
| `data_api_cache_namespace` | 查询 | `namespaceId` | — |
| `data_api_cache_namespaces` | 查询 | `id` | `page` `pageSize` |
| `data_api_cache_operation` | 查询 | `operationId` | — |
| `data_api_cache_prune` | 命令·确认 | `namespaceId` `revision` `confirmed` `before` | `attemptId` `limit` |
| `data_api_query_log_get` | 查询 | `logId` | — |
| `data_api_query_logs` | 查询 | — | `apiId` `apiType` `from` `page` `pageSize` `source` `status` `summaryOnly` `to` `traceId` `versionId` |
| `data_api_query_trace` | 查询 | `traceId` | `limit` |
| `native_read_lease_reconcile` | 可回收租约 | `id` `leaseId` `revision` | — |
| `native_read_leases` | 查询 | `id` | — |
| `native_read_leases_page` | 查询 | `id` | `cursor` `pageSize` |
| `operation_attempt_get` | 查询 | `tool` `attemptId` | `resourceId` |
| `operation_log_actions` | 查询 | — | — |
| `operation_log_actors` | 查询 | — | — |
| `operation_log_get` | 查询 | `id` | — |
| `operation_log_list` | 查询 | `filter` | — |

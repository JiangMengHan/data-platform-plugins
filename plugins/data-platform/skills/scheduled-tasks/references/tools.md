# 工具参数速查

按工具全名定位。表内为源码声明的根字段，空格分隔。嵌套结构、互斥或按条件必填项看本次工具签名和该技能流程。部署缺少工具或字段时停止依赖它的步骤，不擅自删参数。

命令·确认和确认指纹的测试须在本人明确认可本次操作后传 `confirmed: true`。无确认字段仍需相应授权。查询可能执行 SQL、读取敏感结果或消耗资源。`PROFILE` 须明确同意并传 `confirmExecution: true`。

| 工具 | 行为 | 声明必填 | 其他根字段 |
|---|---|---|---|
| `scheduled_task_api_acknowledge` | 命令·确认 | `id` `requestId` `revision` `confirmed` | — |
| `scheduled_task_api_contracts` | 查询 | — | `apiIds` `revision` `taskId` |
| `scheduled_task_api_create` | 命令·确认 | `requestId` `name` `rule` `definition` `confirmed` | `notifyChannelIds` `notifyMode` |
| `scheduled_task_api_run_now` | 命令·确认 | `id` `revision` `requestId` `steps` `confirmed` | — |
| `scheduled_task_api_steps` | 查询 | `id` | — |
| `scheduled_task_api_update_safe` | 命令·确认 | `id` `revision` `requestId` `name` `rule` `definition` `confirmed` | `notifyChannelIds` `notifyMode` |
| `scheduled_task_create` | 命令·确认 | `requestId` `name` `sourceVersionId` `rule` `definition` `confirmed` | `notifyChannelIds` `notifyMode` |
| `scheduled_task_delete` | 命令·确认 | `id` `requestId` `revision` `confirmed` | — |
| `scheduled_task_get` | 查询 | `id` | — |
| `scheduled_task_hook_contract` | 查询 | `id` | — |
| `scheduled_task_import_acknowledge` | 命令·确认 | `id` `requestId` `revision` `confirmed` | — |
| `scheduled_task_import_evidence` | 查询 | `id` | `page` `pageSize` |
| `scheduled_task_import_target_check` | 查询 | `connectionId` `database` `table` | `observedMicrosColumn` `schema` `sourceColumnNames` |
| `scheduled_task_list` | 查询 | — | `deletedUnresolved` `enabled` `keyword` `page` `pageSize` |
| `scheduled_task_request_get` | 查询 | `action` `requestId` | — |
| `scheduled_task_restore` | 命令·确认 | `id` `requestId` `revision` `confirmed` | — |
| `scheduled_task_run_cancel` | 命令·确认 | `id` `requestId` `revision` `confirmed` | — |
| `scheduled_task_run_get` | 查询 | `id` | — |
| `scheduled_task_run_list` | 查询 | `taskId` | `page` `pageSize` |
| `scheduled_task_run_now` | 命令·确认 | `id` `requestId` `revision` `steps` `confirmed` | — |
| `scheduled_task_run_reconcile` | 命令·确认 | `id` `requestId` `revision` `confirmed` | — |
| `scheduled_task_set_enabled` | 命令·确认 | `id` `requestId` `revision` `enabled` `confirmed` | — |
| `scheduled_task_source_candidates` | 查询 | — | `keyword` `page` `pageSize` |
| `scheduled_task_source_contract` | 查询 | `id` | — |
| `scheduled_task_trigger_list` | 查询 | `taskId` | `page` `pageSize` |
| `scheduled_task_types` | 查询 | — | — |
| `scheduled_task_update_safe` | 命令·确认 | `id` `revision` `requestId` `name` `sourceVersionId` `rule` `definition` `confirmed` | `notifyChannelIds` `notifyMode` |
| `scheduled_task_worker_status` | 查询 | — | — |
| `scheduled_task_workspace_acknowledge` | 命令·确认 | `id` `requestId` `revision` `confirmed` | — |
| `scheduled_task_workspace_create` | 命令·确认 | `requestId` `name` `rule` `definition` `confirmed` | `notifyChannelIds` `notifyMode` |
| `scheduled_task_workspace_run_now` | 命令·确认 | `id` `requestId` `revision` `confirmed` | — |
| `scheduled_task_workspace_update_safe` | 命令·确认 | `id` `revision` `requestId` `name` `rule` `definition` `confirmed` | `notifyChannelIds` `notifyMode` |

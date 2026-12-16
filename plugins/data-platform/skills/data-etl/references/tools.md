# 工具参数速查

按工具全名定位。表内为源码声明的根字段，空格分隔。嵌套结构、互斥或按条件必填项看本次工具签名和该技能流程。部署缺少工具或字段时停止依赖它的步骤，不擅自删参数。

命令·确认和确认指纹的测试须在本人明确认可本次操作后传 `confirmed: true`。无确认字段仍需相应授权。查询可能执行 SQL、读取敏感结果或消耗资源。`PROFILE` 须明确同意并传 `confirmExecution: true`。

| 工具 | 行为 | 声明必填 | 其他根字段 |
|---|---|---|---|
| `data_etl_preview` | 查询 | `id` `revision` `messages` | — |
| `data_etl_request_get` | 查询 | `requestId` | — |
| `data_etl_run_batches` | 查询 | `id` | `page` `pageSize` |
| `data_etl_run_get` | 查询 | `id` | — |
| `data_etl_run_list` | 查询 | `taskId` | `page` `pageSize` |
| `data_etl_run_reconcile` | 命令·确认 | `id` `requestId` `confirmed` | — |
| `data_etl_run_replay` | 命令·确认 | `id` `requestId` `revision` `acknowledgeDuplicates` `confirmed` | — |
| `data_etl_start_checked` | 命令·确认 | `id` `requestId` `confirmed` `expectedRevision` | — |
| `data_etl_stop_checked` | 命令·确认 | `id` `requestId` `confirmed` `expectedRunId` | — |
| `data_etl_task_create` | 命令·确认 | `requestId` `config` `confirmed` | — |
| `data_etl_task_delete` | 命令·确认 | `id` `requestId` `revision` `confirmed` | — |
| `data_etl_task_get` | 查询 | `id` | — |
| `data_etl_task_list` | 查询 | — | `keyword` `page` `pageSize` |
| `data_etl_task_patch` | 命令·确认 | `id` `revision` `requestId` `patch` `confirmed` | — |
| `data_etl_task_status` | 查询 | `id` | — |

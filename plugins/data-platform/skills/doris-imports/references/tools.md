# 工具参数速查

按工具全名定位。表内为源码声明的根字段，空格分隔。嵌套结构、互斥或按条件必填项看本次工具签名和该技能流程。部署缺少工具或字段时停止依赖它的步骤，不擅自删参数。

命令·确认和确认指纹的测试须在本人明确认可本次操作后传 `confirmed: true`。无确认字段仍需相应授权。查询可能执行 SQL、读取敏感结果或消耗资源。`PROFILE` 须明确同意并传 `confirmExecution: true`。

| 工具 | 行为 | 声明必填 | 其他根字段 |
|---|---|---|---|
| `doris_routine_load_attempt_get` | 查询 | `connectionId` `attemptId` | — |
| `doris_routine_load_list` | 查询 | `connectionId` `expectedRuntimeGeneration` `primaryRevision` `database` `page` `pageSize` | `includeHistory` `keyword` `state` |
| `doris_routine_load_pause_checked` | 命令·确认 | `confirmed` `connectionId` `expectedRuntimeGeneration` `primaryRevision` `database` `jobId` `jobName` `attemptId` | `confirmationName` |
| `doris_routine_load_resume_checked` | 命令·确认 | `confirmed` `connectionId` `expectedRuntimeGeneration` `primaryRevision` `database` `jobId` `jobName` `attemptId` | `confirmationName` |
| `doris_routine_load_stop_checked` | 命令·确认 | `confirmed` `connectionId` `expectedRuntimeGeneration` `primaryRevision` `database` `jobId` `jobName` `attemptId` | `confirmationName` |
| `doris_routine_load_tasks` | 查询 | `connectionId` `expectedRuntimeGeneration` `primaryRevision` `database` `jobId` `jobName` | — |
| `doris_stream_load_append` | 命令·无确认字段 | `operationId` `offset` `dataBase64` `sha256` | — |
| `doris_stream_load_begin` | 命令·确认 | `confirmed` `connectionId` `expectedRuntimeGeneration` `primaryRevision` `idempotencyKey` `database` `table` `format` | `expectedBytes` `expectedSha256` `options` |
| `doris_stream_load_cleanup` | 命令·确认 | `confirmed` `operationId` | — |
| `doris_stream_load_commit` | 命令·确认 | `confirmed` `operationId` | — |
| `doris_stream_load_get` | 查询 | — | `idempotencyKey` `operationId` |
| `doris_stream_load_inspect` | 命令·无确认字段 | `operationId` | — |
| `doris_stream_load_seal` | 命令·无确认字段 | `operationId` | — |

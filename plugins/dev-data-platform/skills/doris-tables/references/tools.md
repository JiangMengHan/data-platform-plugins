# 工具参数速查

按工具全名定位。表内为源码声明的根字段，空格分隔。嵌套结构、互斥或按条件必填项看本次工具签名和该技能流程。部署缺少工具或字段时停止依赖它的步骤，不擅自删参数。

命令·确认和确认指纹的测试须在本人明确认可本次操作后传 `confirmed: true`。无确认字段仍需相应授权。查询可能执行 SQL、读取敏感结果或消耗资源。`PROFILE` 须明确同意并传 `confirmExecution: true`。

| 工具 | 行为 | 声明必填 | 其他根字段 |
|---|---|---|---|
| `doris_operation_get` | 查询 | `operationId` | — |
| `doris_operation_inspect` | 可修复审计 | `operationId` | — |
| `doris_sql_attempt_get` | 查询 | `connectionId` `attemptId` | — |
| `doris_sql_execute` | 命令·确认 | `confirmed` `attemptId` `connectionId` `expectedRuntimeGeneration` `sql` | `inputRef` `namespace` `primaryRevision` `routineJobId` `routineMultiTableConfirmed` `routineSecrets` |
| `doris_sql_query` | 查询 | `connectionId` `expectedRuntimeGeneration` `sql` | `maxBytes` `maxRows` `namespace` `primaryRevision` |

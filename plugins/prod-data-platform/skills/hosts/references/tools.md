# 工具参数速查

按工具全名定位。表内为源码声明的根字段，空格分隔。嵌套结构、互斥或按条件必填项看本次工具签名和该技能流程。部署缺少工具或字段时停止依赖它的步骤，不擅自删参数。

命令·确认和确认指纹的测试须在本人明确认可本次操作后传 `confirmed: true`。无确认字段仍需相应授权。查询可能执行 SQL、读取敏感结果或消耗资源。`PROFILE` 须明确同意并传 `confirmExecution: true`。

| 工具 | 行为 | 声明必填 | 其他根字段 |
|---|---|---|---|
| `host_add` | 命令·确认 | `confirmed` `plan` `inputRef` | — |
| `host_add_verified` | 命令·确认 | `confirmed` `plan` `inputRef` | — |
| `host_command_get` | 查询 | `requestId` | — |
| `host_file_find` | 查询 | `hostId` `directory` | `cursor` `glob` `keyword` `limit` `recursive` |
| `host_file_read` | 查询 | `hostId` `path` | `limit` `maxBytes` `startLine` |
| `host_file_search` | 查询 | `hostId` `path` `keyword` | `contextLines` `limit` `maxBytes` `regex` `startLine` |
| `host_get` | 查询 | `hostId` | — |
| `host_list` | 查询 | — | `keyword` `page` `pageSize` `status` |
| `host_log_search` | 查询 | `hostId` `source` `keyword` | `contextLines` `limit` `maxBytes` `path` `regex` `service` `since` `startLine` `until` |
| `host_log_tail` | 查询 | `hostId` `source` | `limit` `maxBytes` `path` `service` `since` `until` |
| `host_metrics` | 查询 | `hostId` | `connectionStatus` `localPort` `sections` |
| `host_process_list` | 查询 | `hostId` | `afterPid` `limit` `name` `pid` `strictPid` |
| `host_remove` | 命令·确认 | `confirmed` `hostId` `requestId` `expectedUpdatedAt` | — |
| `host_service_list` | 查询 | `hostId` | `activeState` `afterName` `keyword` `limit` `name` |
| `host_test_draft` | 测试·消费引用 | `plan` `inputRef` | — |
| `host_update` | 命令·确认 | `confirmed` `plan` `credentialAction` | `inputRef` |

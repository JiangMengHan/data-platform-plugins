# 工具参数速查

按工具全名定位。表内为源码声明的根字段，空格分隔。嵌套结构、互斥或按条件必填项看本次工具签名和该技能流程。部署缺少工具或字段时停止依赖它的步骤，不擅自删参数。

命令·确认和确认指纹的测试须在本人明确认可本次操作后传 `confirmed: true`。无确认字段仍需相应授权。查询可能执行 SQL、读取敏感结果或消耗资源。`PROFILE` 须明确同意并传 `confirmExecution: true`。

| 工具 | 行为 | 声明必填 | 其他根字段 |
|---|---|---|---|
| `knowledge_create` | 命令·无确认字段 | `id` `input` | `attemptId` |
| `knowledge_delete` | 命令·确认 | `id` `revision` `confirmed` | `attemptId` |
| `knowledge_folder_create` | 命令·无确认字段 | `input` | `attemptId` |
| `knowledge_folder_delete` | 命令·确认 | `id` `revision` `confirmed` | `attemptId` |
| `knowledge_folder_patch` | 命令·确认 | `id` `confirmed` `revision` `input` | `attemptId` |
| `knowledge_folders_list` | 查询 | — | — |
| `knowledge_get` | 查询 | `id` | — |
| `knowledge_history` | 查询 | `id` | `page` `pageSize` |
| `knowledge_history_get` | 查询 | `id` `revision` | — |
| `knowledge_history_summaries` | 查询 | `id` | `page` `pageSize` |
| `knowledge_new_id` | 查询 | — | — |
| `knowledge_patch` | 命令·无确认字段 | `id` `revision` `input` | `attemptId` |
| `knowledge_search` | 查询 | `input` | — |
| `knowledge_tree_move_checked` | 命令·确认 | `confirmed` `input` | `attemptId` |

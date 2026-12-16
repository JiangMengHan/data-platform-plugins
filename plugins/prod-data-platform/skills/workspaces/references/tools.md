# 工具参数速查

按工具全名定位。表内为源码声明的根字段，空格分隔。嵌套结构、互斥或按条件必填项看本次工具签名和该技能流程。部署缺少工具或字段时停止依赖它的步骤，不擅自删参数。

命令·确认和确认指纹的测试须在本人明确认可本次操作后传 `confirmed: true`。无确认字段仍需相应授权。查询可能执行 SQL、读取敏感结果或消耗资源。`PROFILE` 须明确同意并传 `confirmExecution: true`。

| 工具 | 行为 | 声明必填 | 其他根字段 |
|---|---|---|---|
| `environment_create` | 命令·确认 | `confirmed` `id` `input` | — |
| `environment_delete` | 命令·确认 | `confirmed` `id` `revision` | — |
| `environment_get` | 查询 | `id` | — |
| `environment_list` | 查询 | — | `keyword` `page` `size` |
| `environment_new_id` | 查询 | — | — |
| `environment_package_versions` | 查询 | `language` `name` | `latestOnly` `version` |
| `environment_runtimes` | 查询 | — | — |
| `environment_update` | 命令·确认 | `confirmed` `id` `revision` `input` | — |
| `environment_version_get` | 查询 | `id` `versionId` | — |
| `workspace_context` | 查询 | `workspaceId` | `versionId` |
| `workspace_create` | 命令·确认 | `confirmed` `id` `requestId` `input` | — |
| `workspace_delete` | 命令·确认 | `confirmed` `id` `requestId` `revision` `draftRevision` | — |
| `workspace_file_read` | 查询 | `workspaceId` | `nodeId` `path` |
| `workspace_file_read_bytes` | 查询 | `workspaceId` | `expectedRevision` `expectedSha256` `maxBytes` `nodeId` `offset` `path` `snapshotId` `versionId` |
| `workspace_get` | 查询 | `workspaceId` | — |
| `workspace_limits` | 查询 | — | — |
| `workspace_list` | 查询 | — | `keyword` `page` `size` |
| `workspace_new_id` | 查询 | — | — |
| `workspace_node_create` | 命令·无确认字段 | `workspaceId` `id` `requestId` `draftRevision` | `content` `contentFile` `kind` `name` `parentId` |
| `workspace_node_create_binary` | 命令·无确认字段 | `workspaceId` `id` `requestId` `parentId` `name` `draftRevision` `contentBase64` | — |
| `workspace_node_delete` | 命令·确认 | `confirmed` `workspaceId` `id` `requestId` `draftRevision` | `content` `kind` `name` `parentId` `revision` |
| `workspace_node_move` | 命令·确认 | `confirmed` `workspaceId` `id` `requestId` `draftRevision` | `content` `kind` `name` `parentId` `revision` |
| `workspace_node_save` | 命令·无确认字段 | `workspaceId` `id` `requestId` `draftRevision` `revision` | `content` `contentFile` |
| `workspace_node_save_binary` | 命令·无确认字段 | `workspaceId` `id` `requestId` `draftRevision` `revision` `contentBase64` | — |
| `workspace_pending` | 查询 | `workspaceId` | — |
| `workspace_publish` | 命令·确认 | `confirmed` `id` `workspaceId` `requestId` `name` `draftRevision` | `description` |
| `workspace_reconcile` | 命令·确认 | `confirmed` `workspaceId` `action` `requestId` | — |
| `workspace_request_get` | 查询 | `action` `requestId` | — |
| `workspace_restore` | 命令·确认 | `confirmed` `workspaceId` `versionId` `requestId` `draftRevision` | — |
| `workspace_run_acknowledge` | 命令·确认 | `confirmed` `workspaceId` `runId` `requestId` | — |
| `workspace_run_file_read` | 查询 | `workspaceId` `runId` `scope` | `maxBytes` `offset` `path` `revision` `strict` |
| `workspace_run_files` | 查询 | `workspaceId` `runId` `scope` | `path` |
| `workspace_run_files_delete` | 命令·确认 | `confirmed` `workspaceId` `runId` `requestId` | — |
| `workspace_run_get` | 查询 | `workspaceId` `runId` | — |
| `workspace_run_output` | 查询 | `workspaceId` `runId` | `offset` |
| `workspace_run_request_get` | 查询 | `workspaceId` `action` `requestId` | — |
| `workspace_run_start` | 命令·确认 | `confirmed` `workspaceId` `entryPath` `requestId` `connectionScope` `networkMode` | `arguments` `draftRevision` `versionId` |
| `workspace_run_stop` | 命令·确认 | `confirmed` `workspaceId` `runId` `requestId` | — |
| `workspace_runs` | 查询 | `workspaceId` | `activeOnly` `entryPath` `page` `size` |
| `workspace_tree` | 查询 | `workspaceId` | — |
| `workspace_update` | 命令·确认 | `confirmed` `id` `requestId` `revision` `input` | — |
| `workspace_variable_delete` | 命令·确认 | `confirmed` `workspaceId` `id` `requestId` `revision` | — |
| `workspace_variable_input_begin` | 建立变量引用 | `workspaceId` `id` `requestId` `revision` `create` `name` | — |
| `workspace_variable_request_get` | 查询 | `workspaceId` `action` `requestId` | — |
| `workspace_variable_save` | 命令·确认 | `confirmed` `workspaceId` `id` `requestId` `revision` `create` `name` | `inputRef` `sensitive` `value` `valueAction` |
| `workspace_variables` | 查询 | `workspaceId` | — |
| `workspace_version_file` | 查询 | `workspaceId` `versionId` `path` | — |
| `workspace_version_get` | 查询 | `workspaceId` `versionId` | — |
| `workspace_versions` | 查询 | `workspaceId` | `page` `size` |

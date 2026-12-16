# 工具参数速查

按工具全名定位。表内为源码声明的根字段，空格分隔。嵌套结构、互斥或按条件必填项看本次工具签名和该技能流程。部署缺少工具或字段时停止依赖它的步骤，不擅自删参数。

命令·确认和确认指纹的测试须在本人明确认可本次操作后传 `confirmed: true`。无确认字段仍需相应授权。查询可能执行 SQL、读取敏感结果或消耗资源。`PROFILE` 须明确同意并传 `confirmExecution: true`。

| 工具 | 行为 | 声明必填 | 其他根字段 |
|---|---|---|---|
| `data_api_archive` | 命令·确认 | `id` `revision` `confirmed` | — |
| `data_api_copy` | 命令·确认 | `id` `revision` `confirmed` `folderId` `name` `source` | `versionId` `versionNumber` |
| `data_api_create` | 命令·确认 | `folderId` `name` `apiType` `definitionJSON` `confirmed` | `description` `references` |
| `data_api_development_context` | 查询 | `id` | — |
| `data_api_dictionary_candidates` | 查询 | `excludeApiId` | `cursor` `keyword` `page` `pageSize` |
| `data_api_expression_check` | 查询 | `expression` | `previousFields` |
| `data_api_expression_functions` | 查询 | — | — |
| `data_api_folder_create` | 命令·确认 | `name` `confirmed` | `parentId` `sortOrder` |
| `data_api_folder_delete` | 命令·确认 | `id` `revision` `confirmed` | — |
| `data_api_folder_update` | 命令·确认 | `id` `revision` `confirmed` `name` | `parentId` `sortOrder` |
| `data_api_folders_list` | 查询 | — | — |
| `data_api_get` | 查询 | `id` | — |
| `data_api_import_candidates_snapshot` | 查询 | — | `cursor` `keyword` `pageSize` |
| `data_api_list` | 查询 | — | `apiType` `archived` `enabled` `folderId` `keyword` `page` `pageSize` `publishedOnly` |
| `data_api_move` | 命令·确认 | `id` `revision` `confirmed` `folderId` | `sortOrder` |
| `data_api_publish` | 命令·确认 | `id` `revision` `confirmed` `versionId` | `namespaceMode` |
| `data_api_published_get` | 查询 | `id` | — |
| `data_api_query` | 查询 | `id` | `expectedVersionId` `paramsJSON` |
| `data_api_query_checked` | 查询 | `id` `expectedVersionId` | `paramsJSON` |
| `data_api_references_get` | 查询 | `id` | `versionId` |
| `data_api_saved_query` | 查询 | `id` `versionId` | `paramsJSON` |
| `data_api_saved_sql_analysis` | 分析·实跑须确认 | `id` `versionId` `mode` `expectedResourceRevision` `expectedRuntimeGeneration` | `confirmExecution` `paramsJSON` |
| `data_api_saved_sql_debug` | 查询 | `id` `versionId` | `paramsJSON` |
| `data_api_set_enabled` | 命令·确认 | `id` `revision` `confirmed` `enabled` | — |
| `data_api_sql_analysis` | 分析·实跑须确认 | `id` `expectedVersionId` `mode` | `confirmExecution` `paramsJSON` |
| `data_api_sql_attempt_get` | 查询 | `id` `attemptId` | — |
| `data_api_sql_execute` | 命令·确认 | `id` `attemptId` `expectedVersionId` `confirmed` | `batchItemsJSON` `paramsJSON` |
| `data_api_tree_move` | 命令·确认 | `confirmed` `input` | — |
| `data_api_types` | 查询 | — | — |
| `data_api_update` | 命令·确认 | `id` `revision` `confirmed` `name` | `description` |
| `data_api_version_get` | 查询 | `id` `versionId` | — |
| `data_api_version_latest` | 查询 | `id` | — |
| `data_api_version_save` | 命令·确认 | `id` `revision` `confirmed` `definitionJSON` | `references` |
| `data_api_versions_list` | 查询 | `id` | `page` `pageSize` `summaryOnly` |
| `data_api_workbench_analysis` | 分析·实跑须确认 | `connectionId` `expectedRuntimeGeneration` `database` `sql` `mode` | `argumentsJSON` `confirmExecution` `limits` |
| `data_api_workbench_query` | 查询 | `connectionId` `expectedRuntimeGeneration` `database` `sql` | `argumentsJSON` `limits` |

# 工具参数速查

按工具全名定位。表内为源码声明的根字段，空格分隔。嵌套结构、互斥或按条件必填项看本次工具签名和该技能流程。部署缺少工具或字段时停止依赖它的步骤，不擅自删参数。

命令·确认和确认指纹的测试须在本人明确认可本次操作后传 `confirmed: true`。无确认字段仍需相应授权。查询可能执行 SQL、读取敏感结果或消耗资源。`PROFILE` 须明确同意并传 `confirmExecution: true`。

| 工具 | 行为 | 声明必填 | 其他根字段 |
|---|---|---|---|
| `report_api_impact` | 查询 | `apiId` `versionId` | — |
| `report_archive` | 命令·确认 | `id` `revision` `confirmed` | — |
| `report_available` | 查询 | — | `keyword` `page` `pageSize` |
| `report_capabilities` | 查询 | — | — |
| `report_copy` | 命令·确认 | `id` `confirmed` `input` | `attemptId` |
| `report_create` | 命令·确认 | `confirmed` `name` `definitionJSON` | `attemptId` `code` `description` `folderId` |
| `report_definition_validate` | 查询 | `definitionJSON` | — |
| `report_development_context` | 查询 | `id` | `includeDefinition` |
| `report_export` | 命令·确认 | `id` `publicationId` `confirmed` `attemptId` `bindingKey` `apiVersionId` | — |
| `report_export_evidence` | 查询 | `id` `attemptId` | — |
| `report_export_receipt` | 查询 | `id` `attemptId` | — |
| `report_folder_create` | 命令·确认 | `confirmed` `input` | `attemptId` `id` |
| `report_folder_delete` | 命令·确认 | `id` `revision` `confirmed` | — |
| `report_folder_list` | 查询 | — | `id` `keyword` `page` `pageSize` `parentId` |
| `report_folder_update` | 命令·确认 | `confirmed` `input` `id` | `attemptId` |
| `report_get` | 查询 | `id` | — |
| `report_list` | 查询 | — | `archived` `enabled` `folderId` `keyword` `page` `pageSize` |
| `report_panel_attempt` | 查询 | `id` `versionId` `apiId` `attemptId` | — |
| `report_panel_bindings` | 查询 | `id` `versionId` | `preview` |
| `report_panel_execute` | 命令·确认 | `id` `versionId` `apiId` `attemptId` `expectedApiVersionId` `confirmed` | `batchItemsJSON` `paramsJSON` `preview` |
| `report_preview` | 查询 | `id` `publicationId` `bindingKey` | `paramsJSON` |
| `report_preview_schema` | 查询 | `id` `publicationId` | — |
| `report_preview_schema_summary` | 查询 | `id` `publicationId` | — |
| `report_publication_get` | 查询 | `id` `publicationId` | — |
| `report_publication_summaries` | 查询 | `id` | `page` `pageSize` |
| `report_publications` | 查询 | `id` | `page` `pageSize` |
| `report_publish_compact` | 命令·确认 | `id` `revision` `confirmed` | `versionId` `versionNumber` |
| `report_query` | 查询 | `id` `publicationId` `bindingKey` | `paramsJSON` |
| `report_schema` | 查询 | `id` | — |
| `report_schema_summary` | 查询 | `id` | — |
| `report_set_enabled` | 命令·确认 | `id` `revision` `confirmed` `enabled` | — |
| `report_tree` | 查询 | — | — |
| `report_tree_move` | 命令·确认 | `confirmed` `input` | — |
| `report_update` | 命令·确认 | `id` `confirmed` `input` | — |
| `report_version_get` | 查询 | `id` `versionId` | — |
| `report_version_latest` | 查询 | `id` | — |
| `report_version_save_compact` | 命令·确认 | `id` `revision` `confirmed` `definitionJSON` | `metadata` |
| `report_versions` | 查询 | `id` | `page` `pageSize` |

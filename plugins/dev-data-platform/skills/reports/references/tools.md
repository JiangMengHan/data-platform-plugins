# 工具用途、限制与参数

先按用途选工具，再核对影响和参数。表内为源码声明的根字段，空格分隔。嵌套结构、互斥或按条件必填项看本次工具签名和该技能流程。部署缺少工具或字段时停止依赖它的步骤，不擅自删参数。

命令·确认、命令·确认影响和确认指纹的测试须在本人明确认可本次操作后传 `confirmed: true`。标为确认影响的工具遇危险操作还须明确授权并传 `impactConfirmed: true`。无确认字段仍需相应授权。查询可能执行 SQL、读取敏感结果或消耗资源。`PROFILE` 须明确同意并传 `confirmExecution: true`。

| 工具 | 行为 | 用途与限制 | 声明必填 | 其他根字段 |
|---|---|---|---|---|
| `report_api_impact` | 查询 | 只读核对候选版本的结果、源行和写入能力，列出父接口、关联报表及任务步骤。仅直接报表绑定检查兼容性。每份最多列 200 项问题。检查 truncated、usage.truncated、tasksAvailable、parametersCompared 与 needsRebind，覆盖不足不得认定无影响。 | `apiId` `versionId` | — |
| `report_archive` | 命令·确认 | 确认后按报表id/revision归档消费资源，保留历史事实。 | `id` `revision` `confirmed` | `attemptId` |
| `report_available` | 查询 | 分页读取当前身份可查询的已启用发布报表。 | — | `keyword` `page` `pageSize` |
| `report_capabilities` | 查询 | 读取当前服务支持的固定报表和面板配置能力，用于检查插件契约。 | — | — |
| `report_copy` | 命令·确认 | 确认后将报表最新保存版本复制到指定目录；input同时携带源管理revision与versionNumber，副本未发布且禁用。 | `id` `confirmed` `input` | `attemptId` |
| `report_create` | 命令·确认 | 确认后创建初始禁用资源；类型由 definitionJSON 确定，面板定义使用 reportType=PANEL 和接口 ID 列表。 | `confirmed` `name` `definitionJSON` | `attemptId` `code` `description` `folderId` |
| `report_definition_validate` | 查询 | 管理员只读预检固定报表 v3 或面板 v1 定义及当前已发布接口契约，不保存、不发布、不执行数据查询或写入。 | `definitionJSON` | — |
| `report_development_context` | 查询 | 一次读取报表管理和保存版本上下文；完整定义按需提供。 | `id` | `includeDefinition` |
| `report_export` | 命令·确认 | 仅登记报表导出意图并校验当前报表及接口版本，同一 attemptId 只返回原回执。工具不生成文件，不证明下载完成。 | `id` `publicationId` `confirmed` `attemptId` `bindingKey` `apiVersionId` | — |
| `report_export_evidence` | 查询 | 按本人和原尝试编号读取有限历史登记事实；不授权恢复或下载原内容。 | `id` `attemptId` | — |
| `report_export_receipt` | 查询 | 按本人导出核对编号读取意图回执并复核当前报表与接口版本。不返回下载链接或文件完成证据。 | `id` `attemptId` | — |
| `report_folder_create` | 命令·确认 | 确认后创建报表目录。 | `confirmed` `input` | `attemptId` `id` |
| `report_folder_delete` | 命令·确认 | 确认后删除空报表目录，携带目录修订。 | `id` `revision` `confirmed` | `attemptId` |
| `report_folder_list` | 查询 | 按目录 ID、名称或父目录筛选分页读取报表目录及修订。 | — | `id` `keyword` `page` `pageSize` `parentId` |
| `report_folder_update` | 命令·确认 | 确认后修改报表目录，携带目录修订。 | `confirmed` `input` `id` | `attemptId` |
| `report_get` | 查询 | 按报表id读取管理revision、versionNumber及当前发布指向。 | `id` | — |
| `report_list` | 查询 | 超级管理员和管理员可分页列出报表资源，按keyword、folderId、enabled和archived筛选；已启用发布报表可使用report_available。 | — | `archived` `enabled` `folderId` `keyword` `page` `pageSize` |
| `report_panel_attempt` | 查询 | 按面板版本、绑定和原尝试身份核对本人审计结果；查无证据保持 unknown。 | `id` `versionId` `apiId` `attemptId` | — |
| `report_panel_bindings` | 查询 | 读取面板绑定及当前接口契约；preview 为 true 时 versionId 是保存版本。 | `id` `versionId` | `preview` |
| `report_panel_execute` | 命令·确认 | 真实执行面板写绑定。preview=true 选择保存版，仍会实际写库。仅查看时不得调用。先核对目标、版本、参数与影响。attemptId 仅用于查证，未知不重发。 | `id` `versionId` `apiId` `attemptId` `expectedApiVersionId` `confirmed` | `batchItemsJSON` `paramsJSON` `preview` |
| `report_preview` | 查询 | 管理员预览任意已保存报表版本，publicationId填报表保存版本ID；目标接口自动采用当前发布版本。 | `id` `publicationId` `bindingKey` | `paramsJSON` |
| `report_preview_schema` | 查询 | 管理员读取任意已保存报表版本的安全预览配置；无需先发布，publicationId填报表保存版本ID。 | `id` `publicationId` | — |
| `report_preview_schema_summary` | 查询 | 读取保存版本的报表预览配置摘要；面板不返回 HTML。 | `id` `publicationId` | — |
| `report_publication_get` | 查询 | 按报表id和publicationId读取固定发布定义。 | `id` `publicationId` | — |
| `report_publication_summaries` | 查询 | 分页读取报表发布记录摘要；id 用作 publicationId。 | `id` | `page` `pageSize` |
| `report_publications` | 查询 | 按报表id分页读取固定发布记录，每项 id 可作为后续工具的 publicationId。 | `id` | `page` `pageSize` |
| `report_publish_compact` | 命令·确认 | 按管理修订发布报表并返回发布摘要；完整定义可按需读取。 | `id` `revision` `confirmed` | `attemptId` `versionId` `versionNumber` |
| `report_query` | 查询 | 按报表发布版本和绑定 key 查询，使用目标接口当前发布版。带前置时只传表单对外参数，后端自动取参。 | `id` `publicationId` `bindingKey` | `paramsJSON` |
| `report_schema` | 查询 | 读取已启用报表当前发布版本的安全配置，包括publicationId、bindingKey及表单参数；查询前先读取。输入仅需id。 | `id` | — |
| `report_schema_summary` | 查询 | 读取报表调用配置摘要；面板不返回 HTML。 | `id` | — |
| `report_set_enabled` | 命令·确认 | 确认后按报表id/revision设置enabled；查询使用报表发布配置和接口当前发布版本。 | `id` `revision` `confirmed` `enabled` | `attemptId` |
| `report_tree` | 查询 | 读取报表目录及报表节点。 | — | — |
| `report_tree_move` | 命令·确认 | 确认后移动报表树节点，携带源和目标修订。 | `confirmed` `input` | `attemptId` |
| `report_update` | 命令·确认 | 确认后更新报表名称、编码和说明，input携带当前revision/name/code/description；生成新的保存版本，不改变发布指向。 | `id` `confirmed` `input` | `attemptId` |
| `report_version_get` | 查询 | 读取指定报表保存版本。 | `id` `versionId` | — |
| `report_version_latest` | 查询 | 按报表id读取最新保存定义及revision，供编辑后保存；不切换发布版本。 | `id` | — |
| `report_version_save_compact` | 命令·确认 | 按保存修订追加报表定义并返回版本摘要；完整定义可按需读取。 | `id` `revision` `confirmed` `definitionJSON` | `attemptId` `metadata` |
| `report_versions` | 查询 | 分页读取每次保存产生的报表版本。 | `id` | `page` `pageSize` |

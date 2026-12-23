# 工具用途、限制与参数

先按用途选工具，再核对影响和参数。表内为源码声明的根字段，空格分隔。嵌套结构、互斥或按条件必填项看本次工具签名和该技能流程。部署缺少工具或字段时停止依赖它的步骤，不擅自删参数。

命令·确认、命令·确认影响和确认指纹的测试须在本人明确认可本次操作后传 `confirmed: true`。标为确认影响的工具遇危险操作还须明确授权并传 `impactConfirmed: true`。无确认字段仍需相应授权。查询可能执行 SQL、读取敏感结果或消耗资源。`PROFILE` 须明确同意并传 `confirmExecution: true`。

| 工具 | 行为 | 用途与限制 | 声明必填 | 其他根字段 |
|---|---|---|---|---|
| `data_api_archive` | 命令·确认 | 确认后按 revision 软归档；保留引用门禁及历史事实。 | `id` `revision` `confirmed` | `attemptId` |
| `data_api_copy` | 命令·确认 | 确认后复制指定 LATEST 或 PUBLICATION 为最新保存版本。 | `id` `revision` `confirmed` `folderId` `name` `source` | `attemptId` `versionId` `versionNumber` |
| `data_api_create` | 命令·确认 | 确认后创建接口。definitionJSON 为精确 JSON 文本，可选 preQuery，parameters 声明主逻辑参数，后端合并对外入参。 | `folderId` `name` `apiType` `definitionJSON` `confirmed` | `attemptId` `description` `references` |
| `data_api_development_context` | 查询 | 一次读取接口管理资源、启用发布版的结果查询、原始行导入及写入能力 publishedUsage、当前发布指针及最新保存版本的 ID、修订和引用；不返回定义或执行查询。结果为时点观察，提交时仍须核对对应修订。 | `id` | — |
| `data_api_dictionary_candidates` | 查询 | 读取可绑定的接口字典候选目录树，排除当前接口及闭环并固定具体发布版本；只读元数据，不执行 SQL 或脚本、不返回 SQL 原文。 | `excludeApiId` | `cursor` `keyword` `page` `pageSize` |
| `data_api_expression_check` | 查询 | 有界编译 JOIN 表达式，只允许已声明前序字段；不执行脚本或数据库查询。 | `expression` | `previousFields` |
| `data_api_expression_functions` | 查询 | 读取已编译表达式函数名及真实参数个数边界。 | — | — |
| `data_api_folder_create` | 命令·确认 | 确认后创建接口目录。 | `name` `confirmed` | `attemptId` `parentId` `sortOrder` |
| `data_api_folder_delete` | 命令·确认 | 确认后删除无接口、无子目录的指定修订目录。 | `id` `revision` `confirmed` | `attemptId` |
| `data_api_folder_update` | 命令·确认 | 确认后按 revision 更新目录名称、父目录及排序。 | `id` `revision` `confirmed` `name` | `attemptId` `parentId` `sortOrder` |
| `data_api_folders_list` | 查询 | 读取接口目录树原始资源列表。 | — | — |
| `data_api_get` | 查询 | 读取接口稳定身份、修订、启停及当前发布指针。 | `id` | — |
| `data_api_import_candidates_snapshot` | 查询 | 按本人 OAuth 和筛选读取短期导入来源候选快照；续页校验原游标并复核本页，total 为创建时快照，不授予执行权限。 | — | `cursor` `keyword` `pageSize` |
| `data_api_list` | 查询 | 分页列出接口管理资源；此分页不用于数据查询。 | — | `apiType` `archived` `enabled` `folderId` `keyword` `page` `pageSize` `publishedOnly` |
| `data_api_move` | 命令·确认 | 确认后按 revision 移动接口目录或排序。 | `id` `revision` `confirmed` `folderId` | `attemptId` `sortOrder` |
| `data_api_publish` | 命令·确认 | 将保存版本设为当前版本。首次发布可选择缓存空间；已发布版本沿用其原绑定，省略namespaceMode。 | `id` `revision` `confirmed` `versionId` | `attemptId` `namespaceMode` |
| `data_api_published_get` | 查询 | 读取当前发布版本的固定定义和执行产物。配置前置时 parameters 为对外参数，mainParameters 供内部执行。 | `id` | — |
| `data_api_query` | 查询 | 通过统一 FINAL 链查询，不接受分页。 | `id` | `expectedVersionId` `paramsJSON` |
| `data_api_query_checked` | 查询 | 按预期当前发布版本查询完整 FINAL 并返回实际版本。带前置时只传发布版 parameters，禁止传入前置生成的参数。版本变化时拒绝，FINAL 不分页或重复。 | `id` `expectedVersionId` | `paramsJSON` |
| `data_api_references_get` | 查询 | 读取版本与指定（缺省当前）发布的实际出向引用。 | `id` | `versionId` |
| `data_api_saved_query` | 查询 | 按 id 和保存版 versionId 查询完整 FINAL，无需先发布主接口，不支持业务结果分页。有前置时按 externalParametersJSON 填写 paramsJSON 对象文本。结果为 versionId、result 和 tableAvailable，result 只返回一次。 | `id` `versionId` | `paramsJSON` |
| `data_api_saved_sql_analysis` | 分析·实跑须确认 | 分析无前置的数据库 SQL_QUERY 保存版。mode为EXPLAIN_ONLY或PROFILE。PROFILE实际执行须confirmExecution=true，需最新资源revision和连接runtimeGeneration。 | `id` `versionId` `mode` `expectedResourceRevision` `expectedRuntimeGeneration` | `confirmExecution` `paramsJSON` |
| `data_api_saved_sql_debug` | 查询 | 仅调试无前置的数据库 SQL_QUERY 保存版。需要前置取参时用 data_api_saved_query。按当前守卫返回 dialect、guardContract、templateContract 和当前发布 ID。DATETIME 按所选版本绑定，v4 的 dateTimeZone 为换算时区，v3 保留偏移。所选版本曾发布时，publishedGuardAccepted 说明本次生成的 SQL 能否通过该版本原有守卫。不执行数据库查询，不覆盖其他模板分支。 | `id` `versionId` | `paramsJSON` |
| `data_api_set_enabled` | 命令·确认 | 确认后按 revision 启用或禁用接口。 | `id` `revision` `confirmed` `enabled` | `attemptId` |
| `data_api_sql_analysis` | 分析·实跑须确认 | 分析不含前置查询的当前 SQL_QUERY 发布。EXPLAIN_ONLY 不执行数据查询；PROFILE 须显式 confirmExecution=true，未就绪能力明确拒绝。 | `id` `expectedVersionId` `mode` | `confirmExecution` `paramsJSON` |
| `data_api_sql_attempt_get` | 查询 | 按接口 ID 和原 attemptId 查询本人写入的审计证据；记录缺失或不明确时仍为未知，不代表未执行。 | `id` `attemptId` | — |
| `data_api_sql_execute` | 命令·确认 | 本人已确认发布版本、外部参数、前置取值范围及影响后执行写接口。DELETE 和 UPDATE 要明确目标与范围，不以出现 WHERE 认定安全。明确失败按 code 和 message 反馈，结果未知或响应丢失时用原 attemptId 核对，不能自动重试。 | `id` `attemptId` `expectedVersionId` `confirmed` | `batchItemsJSON` `paramsJSON` |
| `data_api_tree_move` | 命令·确认 | 确认后通过input原子移动目录/接口并排序；使用input中声明的资源类型、身份及修订。 | `confirmed` `input` | `attemptId` |
| `data_api_types` | 查询 | 读取接口类型和前置查询能力 preQuerySupported；前置仅可选择一个普通数据库 SQL_QUERY 的固定发布版。 | — | — |
| `data_api_update` | 命令·确认 | 确认后按当前 revision 更新接口名称和说明。 | `id` `revision` `confirmed` `name` | `attemptId` `description` |
| `data_api_version_get` | 查询 | 读取保存版原始配置与引用。配置前置时，externalParametersJSON 为合并后的对外参数，缺失时先核对映射。 | `id` `versionId` | — |
| `data_api_version_latest` | 查询 | 读取最新保存版本精确 JSON 和显式依赖。 | `id` | — |
| `data_api_version_save` | 命令·确认 | 确认后追加保存版本，revision 取 data_api_version_latest 的保存修订。以保存版为底稿保留 preQuery 和主参数，不回填发布版 mainParameters。不会切换发布指向。 | `id` `revision` `confirmed` `definitionJSON` | `attemptId` `references` |
| `data_api_versions_list` | 查询 | 分页读取保存版本；默认保留完整定义，summaryOnly=true 时返回有续页标识的摘要。 | `id` | `page` `pageSize` `summaryOnly` |
| `data_api_workbench_analysis` | 分析·实跑须确认 | 受控工作台 EXPLAIN_ONLY/PROFILE；真实 PROFILE 必须 confirmExecution=true。 | `connectionId` `expectedRuntimeGeneration` `database` `sql` `mode` | `argumentsJSON` `confirmExecution` `limits` |
| `data_api_workbench_query` | 查询 | 管理员受控单 SELECT 工作台。可查询数据库账号有权读取的表和视图，直接引用的对象仍须在允许的库范围内。MySQL 默认限当前库，未固定库可传 readDatabases 显式限定跨库来源，不改变其他入口。NOW 和 CURRENT_TIMESTAMP 可用 0 至 6 的精度字面量，使用来源库时钟。参数用精确 JSON 数组，仍经同一守卫、命名空间和限额。 | `connectionId` `expectedRuntimeGeneration` `database` `sql` | `argumentsJSON` `limits` `readDatabases` |

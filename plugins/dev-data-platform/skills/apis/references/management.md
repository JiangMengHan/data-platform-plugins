# 版本与目录维护

用 `data_api_folders_list` 找目录原始记录，按需 `data_api_folder_create`、`data_api_folder_update`。配置接口字典时，使用 `data_api_dictionary_candidates` 取得排除闭环后的候选和具体发布版本，它不执行源查询。

先读取目录/接口的稳定id和管理revision。data_api_tree_move在input中传sourceKind/sourceId/sourceRevision、targetKind/targetId/targetRevision和position。

kind为folder或api，position为before/after/inner：前后位置以目标节点为参照；inner只可移入目录。移动目录到根时targetKind=folder、targetId为空、targetRevision=0、position=inner；接口必须在目录内，不能移到根。源和目标各自使用当前资源revision，不填版本号；不移入自身或后代。

复制source为LATEST或PUBLICATION；后者明确versionId，目标从保存版本1开始。复制不隐式发布或启用。版本列表/详情供读取保存视图；实际编译后的发布视图使用data_api_published_get。

接口保存版本通过 `published` 标识是否曾发布；SQL 缓存绑定已核对时由 `cacheBindingChecked` 与 `cacheNamespaceId` 明示。切回已发布版本不创建新版本或缓存空间，发布工具须省略 `namespaceMode`；需要 `NEW`/`REUSE` 时先保存为新版本，再明确选择。

## 归档与删除目录

- `data_api_archive` 按接口 `id` 和管理 `revision` 归档并停用，历史保留。通过 `data_api_development_context` 同时核对管理修订、最新保存版本和发布指向。仅保存新定义可能只推进版本号。确认后若最新保存版本或发布指向发生意外变化，即使管理修订相同也要暂停核实。
- `data_api_references_get` 只列出向引用。`latestVersion` 是最新保存的声明引用，`publication` 是指定发布编译后的固定引用，缺省使用当前 `publishedVersionId`。二者可能不同。`report_api_impact` 检查候选版本与当前已发布报表的兼容性，`reports` 只列问题项，空列表不能证明无人依赖。
- 在可见范围内检查其他接口、报表、面板、定时任务和已知外部使用方，标明未覆盖部分。告知停用影响、恢复限制，确认后按工具要求传 `confirmed:true`。引用阻塞时报告原错误，不代删、代解绑或改走其他入口。没有通用反归档工具时不能承诺可恢复。
- `data_api_folder_delete` 只删除无子目录、无接口的目录。核对完整路径、目录 `id` 和 `revision`。用户只要求删除空目录时，不移动或归档其中资源。

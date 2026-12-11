# 版本与目录维护

先读取目录/接口的稳定id和管理revision。data_api_tree_move在input中传sourceKind/sourceId/sourceRevision、targetKind/targetId/targetRevision和position。

kind为folder或api，position为before/after/inner：前后位置以目标节点为参照；inner只可移入目录。移动目录到根时targetKind=folder、targetId为空、targetRevision=0、position=inner；接口必须在目录内，不能移到根。源和目标各自使用当前资源revision，不填版本号；不移入自身或后代。

复制source为LATEST或PUBLICATION；后者明确versionId，目标从保存版本1开始。复制不隐式发布或启用。版本列表/详情供读取保存视图；实际编译后的发布视图使用data_api_published_get。

接口保存版本通过 `published` 标识是否曾发布；SQL 缓存绑定已核对时由 `cacheBindingChecked` 与 `cacheNamespaceId` 明示。切回已发布版本不创建新版本或缓存空间，发布工具须省略 `namespaceMode`；需要 `NEW`/`REUSE` 时先保存为新版本，再明确选择。

data_api_references_get返回latestVersion（最新保存时的声明引用）和publication（实际发布编译后的固定引用），缺省当前publishedVersionId；两者可不同。归档前核对引用和消费依赖，保护门禁不是清理失败可绕过的步骤。

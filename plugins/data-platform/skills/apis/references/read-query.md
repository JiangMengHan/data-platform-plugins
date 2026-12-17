# 读取、定义与版本

先读取data_api_types、连接元数据或目标接口详情。参数以当前工具inputSchema为准，所有占位符替换为真实读取结果。

类型能力中的 `queryAvailable` 表示普通查询能力；`scriptSupported`、`scriptAvailable` 和 `scriptIsolated` 分别表示该类型支持脚本、脚本宿主已装配、脚本宿主配置了硬隔离。脚本未就绪不代表普通 SQL 不可用；准备使用 transform 或脚本合计前须核对脚本能力，不能将开发用未隔离宿主称为硬隔离。该信息反映服务启动时装配状态，具体执行仍可能失败。

编写或审查SQL_QUERY模板前先读[动态SQL完整指南](dynamic-sql.md)，包括条件、循环、表达式、全部模板函数、空值与绑定规则。平台只实现受限XML语法，不按完整MyBatis推断。

## 三种SQL输入不要混淆

| 场景 | 连接与版本 | SQL/参数 |
| --- | --- | --- |
| 工作台 | 根级connectionId、expectedRuntimeGeneration、database | 原始只读SELECT，使用`?`占位符；argumentsJSON是有序数组文本 |
| 保存SQL_QUERY | definitionJSON内connectionId、semanticRevision、namespace.database | XML `<select>...</select>`模板，用`#{参数property}`绑定 |
| 查询保存/发布版本 | 根级id及工具要求的versionId/expectedVersionId | paramsJSON是参数对象文本，不再提交SQL或替换连接 |

连接管理工具里的同一ID叫id；不要把该名字机械地搬到工作台或定义内部。

## 最小配置例子

FIXED_DATA 的固定内容使用 `fixedData`，例如 `{"fixedData":[{"value":"example"}]}`。可选 [preQuery](pre-query.md) 判断是否有记录。保存版不另加 SQL、连接、主逻辑参数或缓存。

以下 `SQL_QUERY` 示例供普通查询使用，默认关闭原始行导入。若新建、迁移或改版后要用于定时导入，先按[导入来源配置与核对](import-source.md)确认原始列，并在 `definitionJSON` 内设 `"allowImportSource":true`。

```json
{
  "queryEnabled": true,
  "allowImportSource": false,
  "connectionId": "<读取的连接ID>",
  "semanticRevision": 1,
  "namespace": {"database": "<实际可访问数据库>"},
  "sql": "<select>SELECT #{amount} AS amount</select>",
  "parameters": [{"property":"amount","fieldType":"NUMBER","required":true}],
  "responseFields": [{"property":"amount","fieldType":"NUMBER"}],
  "cache": {"strategy":"NONE"}
}
```

semanticRevision必须替换为connection_get实际返回值。该JSON作为`definitionJSON`字符串提交，不作为嵌套对象提交。参数/响应字段的类型字段是`fieldType`，不是`type`；可用类型STRING、NUMBER、BOOLEAN、OBJECT、DATE、DATETIME，数组另设array。参数可含property/name/description/required/default；响应字段不接受required/default。

SQL来自真实表时先发现表/字段，用已确认的标识符，参数值继续绑定。保留SQL_QUERY的已保存XML模板，不把工作台的问号数组搬进定义。JOIN/UNION见[组合查询](composite.md)，加工/字典/汇总/缓存见[结果处理](processing.md)，按需读取。

## 从保存到执行

1. 先列目录，必要时经用户授权创建目录；data_api_create的根级字段为folderId、name、apiType、definitionJSON及confirmed。
2. 用 `data_api_development_context({"id":"<接口ID>"})` 一次读取 `resource`、当前发布指针和 `latestVersion` 的 ID、revision、引用；它不返回定义。需要完整定义时再用 `data_api_version_latest`。修改用 data_api_version_save，revision 采用 **latestVersion.revision / 资源 versionNumber**，不是 resource.revision。结果是读取时的观察，提交仍按修订校验。
3. 保存只追加版本。用 data_api_saved_query 验证指定的 versionId，paramsJSON 例如 `{"amount":9007199254740993.000000000000000002}`；保留此精确文本，不先经过 JS Number。`data_api_saved_query` 返回 `versionId`、`result` 和 `tableAvailable`，完整结果只在 `result` 中出现一次；不依赖旧版 `JSON` / `TableJSON` 字段。
4. 发布前用 `report_api_impact` 检查该接口保存版本对当前已发布报表的影响，传接口 `apiId` 和保存 `versionId`。`checkedReportCount` 是实际检查的关联已发布报表数量，`reports` 仅列不兼容项；检查结果为时点快照，`truncated:true` 表示不完整；`parametersCompared:false` 表示面板新旧参数未比较，不能凭空问题列表认定参数兼容，应人工核对。报表或接口并发变化后重新检查。向用户说明受影响报表，再按用户已授权的范围决定发布。读取资源当前管理revision，data_api_publish固定指定保存versionId。发布返回Publication版本对象，不返回最新管理revision；启用前用data_api_get重读管理revision。
   启用 RAW 缓存的版本首次发布可选择 `namespaceMode` 为 `NEW` 或 `REUSE`。先从 `data_api_version_get` 查看 `published`、`cacheBindingChecked`、`cacheNamespaceId`：已发布版本切回时须省略 `namespaceMode` 并沿用原绑定；若绑定不可核对或缺失，先排查，不要宣称已新建或更换缓存。要选择其他缓存空间，先把配置保存为新版本。
5. 查询当前发布前先从 `data_api_get` 读取 `publishedVersionId`。需要把结果固定到已核对的版本时调用 `data_api_query_checked`，填写 `id`、`expectedVersionId` 和 `paramsJSON`；响应的 `versionId` 是实际执行版本，完整 FINAL 仅在 `result` 中返回一次，包括 FIXED_DATA 的原始 JSON。版本冲突时重读并重新核对，不自动改用其他版本。旧 `data_api_query` 也可选传 `expectedVersionId`，原始输出格式不变。业务查询不能传page/pageSize/limit假装分页。

仅无前置且启用数据库的 SQL_QUERY 支持 SQL 调试与分析。带 [preQuery](pre-query.md) 的主查询用合并后的对外参数做完整查询验证。SQL_EXECUTE 不能用查询预览试写。调试先生成保存版本SQL。分析mode为EXPLAIN_ONLY或PROFILE；后者实际执行查询，需confirmExecution=true，并遵守连接实际能力。expectedResourceRevision来自data_api_get，expectedRuntimeGeneration来自connection_get；冲突后重读目标，不自动换资源或放宽条件。

校验失败先读code、fieldErrors及schema修正本次输入；不要反复更换猜测的字段名。保存成功而刷新失败时保留成功事实，不能再保存一次。

连接池达到上限时查询可能等待并受超时约束；出现连接错误时保留已有结果。普通数据接口查询不创建持久原生读取租约；按需查看[查询日志阶段的原生状态](../../recovery/references/diagnostics.md)，缺失或停止状态不明不代表已停止。其他具有原生读取租约的操作才通过 `native_read_leases` 核对其租约；未知读取事实不再消耗独立并发名额，不重放写入或重建连接。

## 版本标识

- data_api_version_latest返回的是保存版本，其id供保存版本查询、调试与发布输入使用。
- data_api_publish返回编译发布快照，与所选保存版本共享稳定id，但定义和派生引用可以不同。其id供当前发布查询的expectedVersionId、组合来源的versionId使用；管理资源的publishedVersionId指向已发布快照。data_api_version_get读取保存视图，data_api_published_get读取实际编译发布视图；名称和说明取对应保存版本，有些缺少保存元数据的旧发布可能为空，不用当前资源名称冒充历史名称。
- 浏览版本时优先使用 `data_api_versions_list` 的 `summaryOnly:true`：它返回版本摘要、`hasMore` 和 `best_effort` 一致性；完整定义仍需 `data_api_version_get`。复制 `source=LATEST` 时 `versionNumber` 必须填写最新保存版本的 `revision`，不要使用资源管理修订。
- 保存revision来自最新保存版本；接口启停、发布、改名等管理revision来自data_api_get。每次写后若返回类型不是管理资源，重读对应详情再继续。

MySQL、MariaDB 与 Doris 按 connection_types 声明的各自方言编写；MySQL 协议兼容不表示所有 SQL 类型转换都通用。先用最小直接绑定验证，再添加引擎支持的转换。参数值不能进入标识符或 ${} 文本替换。

## 使用范围与发布检查

`data_api_development_context` 对启用的当前发布版本返回 `publishedUsage`。`final` 表示可查询完整业务结果，`write` 表示可执行写入。`sourceRows` 仅表示可以申请导入原始 SQL 行，实际使用仍须验证表、权限及字段。需保持导入能力时，发布前核对 `candidate.sourceRows`，发布并启用后核对 `publishedUsage.sourceRows` 和同版本的来源契约。遇到查询正常但无法导入，按[发布版本排查](import-source.md)区分保存定义与实际发布快照。

发布前调用 `report_api_impact`，核对候选能力 `candidate`、直接和间接消费者 `consumers`、父接口 `usage.parents` 及任务步骤 `usage.tasks`。`needsRebind` 表示发布后需更新对应任务绑定，`step` 从 1 开始。仅直接报表绑定检查兼容性。检查 `truncated`、`usage.truncated`、`usage.tasksAvailable`，缺失或截断时不能断言没有影响。

## MySQL 查询时间与库范围

新版本只读查询允许 `NOW(6)`、`CURRENT_TIMESTAMP(6)`，精度须为 0 至 6 的单个整数字面量。`CAST(UNIX_TIMESTAMP(CURRENT_TIMESTAMP(6)) * 1000000 AS SIGNED)` 取来源数据库时钟。它不能替代执行机的观测时刻。旧版发布定义保持原语法。已发布查询与导入的每条 SQL 仍只许访问所选 MySQL 库。临时工作台仅在未固定库且已明确授权多个库时可用 [readDatabases](sql-paths.md#临时跨库查询)。零行查询同样校验范围。多库复用见[导入来源](import-source.md)。

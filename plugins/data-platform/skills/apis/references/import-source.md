# 定时导入的原始行

配置[前置查询](pre-query.md)时，任务使用合并后的外部参数。取参读取前置的 FINAL，流式导入只取主查询的原始行。

**开发接口前**先[逐列比较源表、实际 SQL 输出和目标](../../development-standards/references/table-mapping.md)。有表就核实两端，没有目标就先设计并在获准建表后回读。若只维护来源能力且尚无指定目标，说明已核对的原始输出和待定条件，不声称兼容任何目标。

只对任务的首个来源和 `additionalSources` 使用下列规则。前后接口按自身逻辑执行。导入直接读取 SQL 输出，跳过脚本、字典、合计与缓存，可能包含最终结果隐藏的列。先核对实际列、目标表和授权范围。若业务依赖加工或脱敏后的结果，先解决输出差异，不能直接开放原始行。

目标为 Doris Unique Key 时，按[定时导入目标检查](../../scheduled-tasks/references/import-checks.md)核实同名原始列。默认整行提供，显式开启 [部分列更新](../../scheduled-tasks/references/import-checks.md#部分列更新) 时按每个来源的实际原始列写入。存在 `sequenceColumn` 且未明确配置执行机取时时，核对所有来源都能提供非空且不丢精度的顺序值。只在响应脚本中生成该字段无法满足原始行导入。

来源 SQL 的 DATETIME 筛选参数遵循[所选版本的时间绑定规则](dynamic-sql.md#datetime-参数绑定)。任务计划时区用于计算窗口，数据库绑定时区由来源发布版本固定。已受理运行继续用原快照。

来源有 MySQL TIMESTAMP 时优先保留原列和精度。先核对来源会话的时区与目标时间口径，见[时间字段示例](../../scheduled-tasks/references/import-checks.md#mysql-时间字段示例)。不要用不带精度的 DATETIME 转换来绕过旧版限制。

## 创建或改版

仅在明确用作导入来源且已获相应授权时，将以下两个布尔字段合入 `SQL_QUERY` 的完整 `definitionJSON`。它们与 `sql` 同级，不放在 MCP 工具外层或定时任务定义中。

```json
{"queryEnabled": true, "allowImportSource": true}
```

1. 按[接口保存和发布流程](read-query.md)用 `data_api_create` 或 `data_api_version_save` 提交完整定义和引用。已有接口先核对最新保存版与当前发布版的差异，保留未改配置，避免把无关改动一并发布。
2. 发布前用 `report_api_impact` 传 `apiId` 和待发布的保存 `versionId`。核对 `candidate.versionId` 和 `candidate.sourceRows`。若计划用作导入来源却未确认 `sourceRows=true`，先暂停发布。查看 `usage.tasks` 中引用该接口的 `kind=import` 步骤。旧任务即使 `needsRebind=false` 也可能因新版本关闭导入而中断。结果截断或 `usage.tasksAvailable=false` 时不能断言没有依赖。
3. 按已批准范围发布指定版本并按需启用。启用后用 `data_api_development_context` 核实 `publishedUsage.sourceRows=true`，再用 `scheduled_task_source_contract` 传接口 `id`，确认返回的 `versionId`、`publishedUsage.versionId` 和预期版本一致。成功只证明能读取来源契约，实际读写另行核验。
4. 版本变化或 `data_api_revision_conflict` 时先重查所有步骤。对 `needsRebind=true` 的任务，按[定时任务流程](../../scheduled-tasks/SKILL.md)获准后用 `scheduled_task_update_safe` 更新绑定，保留其他步骤和通知。发布接口不会替任务切换绑定。

## 能查询却不能导入

来源候选中找不到指定接口，或读取来源契约返回 `data_api_capability_not_ready`、`data_api_unavailable` 时，先用 `data_api_development_context` 传接口 `id` 只读核对。不要为排查而启停、重新发布或试跑任务。

| 观察结果 | 判断与处理 |
| --- | --- |
| `publishedUsage` 缺失 | 查 `resource.archived`、`resource.enabled` 和 `resource.publishedVersionId`。归档、停用或未发布均可能导致缺失，不能把缺失当作 `sourceRows=false`。 |
| `resource.apiType` 为其他类型 | 仅 `SQL_QUERY` 支持原始行来源，添加开关不能改变接口类型。 |
| `publishedUsage.final=true` 且 `publishedUsage.sourceRows=false`，或要核对已停用接口的发布配置 | 用 `data_api_published_get` 传接口 `id`，确认返回的 `id` 与 `resource.publishedVersionId` 一致后，检查发布快照的 `definition`。 |
| 发布定义的 `queryEnabled=false` | 接口未启用数据库查询，不能提供原始 SQL 行。仅开启导入开关无法解决。 |
| 数据库查询已启用，发布定义的 `allowImportSource=false` | 告知用户“当前发布版本未开启‘允许作为导入源’。需核对原始列，开启后保存为新版本并发布。”重新启用接口或重复发布同一版不会改变该设置。 |
| 保存定义或旧发布快照缺少 `allowImportSource` | 新版本首次发布时缺省写入 `false`。旧发布快照保留原能力，以实际发布能力和来源契约为准，不按保存定义猜测。 |

保留原错误码和请求编号。开关已开启仍失败、版本不一致或证据不足时，说明已确认的状态及未查明项，不能仅按通用错误码推断原因。无需读取或展示业务结果来判断开关。

## MySQL 分库复用

仅在功能已部署且逐库授权后启用。`SQL_QUERY` 的 `definitionJSON` 顶层配置 `allowImportSource: true` 和 `importDatabases`，例如 `["orders00","orders01"]`。列表包含接口默认库，精确列出 1 至 32 个不重复库名。连接须为未固定库的 MySQL。先逐库核对账号可读的表或视图、字段、参数分支和键冲突。共用表名用不带库的表标识，避免把库名作为 SQL 文本参数。普通接口查询仍使用默认库。授权清单变更须重新发布并核对下游版本。

需要分片键时按[分库与参数对应示例](../../development-standards/references/table-mapping.md#把分库身份写入目标)显式输出。读取 `scheduled_task_source_contract`。返回 `importDatabases` 时，首个来源和各附加来源均在自己的配置里明确选择一个 `sourceDatabase`。确认是单库接口才省略选库字段。预期多库却读不到清单或工具没有选库字段时，停止并核对环境、发布版本、连接范围和客户端工具签名。逐项省略选库可能重复读取默认库。版本变化后先核对任务，不用当前库以外的限定表名或跨库 UNION 绕过 `namespace_not_allowed`。

若任务显式指定 `observedMicrosColumn`，该列由 Worker 生成，所有查询均须省略该列，包括大小写变体。此选项不对已有的业务时间顺序列自动生效。

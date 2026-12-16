# 报表 MCP 工作流

查已发布报表历史时，`report_publications` 按页返回发布记录，记录 ID 用于查对应发布。保存版本、发布 ID 与接口版本分别核对。

## 发现与目录

超级管理员和管理员可调用 `report_folder_list` 按目录 ID、名称、父目录和页码读取目录与修订，`hasMore` 表示是否有下一页；省略 `parentId` 查询全部目录，空字符串表示根目录。分页是逐次观察，并非固定树快照。需要完整树时使用 `report_tree`；`report_list` 支持 `keyword/folderId/enabled/archived/page/pageSize`，响应含 `items/total`。查询当前已启用、已发布报表时，使用 `report_available` 按 `keyword/page/pageSize` 筛选；它不返回草稿或数据接口管理信息。

`report_folder_create` 接收 `confirmed`、`attemptId` 和 `input:{name,parentId?,sortOrder?}`；空父目录表示根目录。`report_folder_update` 需要 `id` 和完整 `input:{revision,name,parentId,sortOrder}`；先用目录列表中的当前值填充不变字段。`report_folder_delete` 需 `id/revision/confirmed`，仅能删除空目录，系统“未分类”目录不能删除。

`report_tree_move` 的 `input` 包含 `sourceKind/sourceId/sourceRevision/targetKind/targetId/targetRevision/position`。种类为 `folder/report`；`before/after` 依目标排序，`inner` 进入目标目录。目录移动到根使用 `targetKind:"folder",targetId:"",targetRevision:0,position:"inner"`；报表必须位于目录。读取源、目标当前修订，不能将节点移入自身或后代。`report_copy` 接收 `id/confirmed/attemptId` 和 `input:{revision,versionNumber,folderId,name}`：复制最新保存配置到指定目录，副本创建为版本 1、未发布、禁用。

## 归档报表或面板

用 `report_get` 核实对象类型、目录、名称、管理 `revision`、当前保存和发布版本。核对在用入口和用户影响，说明归档将停用该资源、保留历史且不删除来源接口。仅在用户确认归档后，调用 `report_archive` 传 `id`、管理 `revision` 和 `confirmed:true`。不能承诺反归档。若用户只想暂停使用，应说明停用选项。删除目录不能替代归档。

## 创建和版本

1. 从平台查询主接口当前发布参数和响应字段，并按 [definition.md](definition.md)、[forms.md](forms.md) 构造完整定义。需要选项接口时先核对其当前发布版本及无必填参数限制；不用填写接口版本。
2. 先用 `report_definition_validate` 传 `definitionJSON` 只读预检；它检查完整定义与当前发布接口契约，但不创建版本或执行数据查询。随后 `report_create` 接收 `name`、可选 `folderId/description/code`、`definitionJSON` 文本、`attemptId` 和 `confirmed:true`。省略编码由平台生成；省略目录使用“未分类”。返回资源 ID、管理 `revision`、`versionNumber` 和初始 `latestSavedVersionId`；初始版本未发布、禁用。
3. 编辑时调用 `report_development_context` 并显式传 `includeDefinition:true`，一次获取资源与最新保存版本的修订和定义；并发变化导致冲突时重读。完整保留未修改的配置和数值原文，然后以最新保存版本的 `revision` 和完整 `definitionJSON` 调用 `report_version_save_compact`，返回新版本身份、校验和与修订而不重复返回刚提交的定义。需要同时修改名称或说明时，同时提供 `metadata:{resourceRevision,name,code,description}`，其中 `resourceRevision` 来自上下文的管理资源；保留未修改的内部 `code`。基本信息和定义在同一事务中保存为一个版本。版本列表 `report_versions` 为数组且不含完整定义；按页读取直到不足 `pageSize`，详情用 `report_version_get`。
4. 只修改名称/说明也可用 `report_update`，`input` 须完整提供当前 `revision/name/code/description`；从 `report_get` 读取现值，保留未修改的内部 `code`。该操作也会生成保存版本，未发布修改不会改变当前发布版本的名称与配置。
5. 发布先用 `report_get` 取当前资源管理 `revision`，`report_publish_compact` 用 `{id,revision,versionId,confirmed:true}` 指定报表保存版本；也可省略 `versionId` 并传最新 `versionNumber`。重复发布同一版本不新增保存版本。成功响应的 `resourceRevision` 可用于后续启用；如发生并发变化或结果未知，重新读取 `report_get` 核对。发布和启用是两个独立操作。查询发布历史优先使用 `report_publication_summaries`，返回各项 `id`、校验和及 `hasMore`；该 `id` 即其他工具要求的 `publicationId`。需要完整定义时使用 `report_publication_get`。

管理员 `report_preview_schema` 和 `report_preview` 的 `publicationId` 字段接受**报表保存版本 ID**，即使该版本未发布；预览使用接口当前发布版本。`report_publish_compact` 可选择历史保存版本并切换发布指向，不创建版本。报表定义采用当前格式，只读能力不执行行为。

## 查询和结果

`report_schema_summary` 输入 `{id}`，读取当前已启用发布版本的 `publicationId`、`parameters`、`formConfig` 和可用 `bindings`。对于面板，该工具保留绑定信息但不返回 HTML；需要完整 HTML 时仍用 `report_schema` 或版本详情。预览对应使用 `report_preview_schema_summary`。将 `QUERY` 的 `key` 作为 `bindingKey`，以已发布表单参数名构造 `paramsJSON` 精确文本：

```json
{"id":"<报表ID>","publicationId":"<报表当前发布版本ID>","bindingKey":"main","paramsJSON":"{\"start_day\":\"2026-01-01\",\"end_day\":\"2026-01-31\"}"}
```

用 `report_query` 查询完整 FINAL，不能传数据接口 ID、数据接口版本或 SQL。选项源使用同一 `report_query` 及 `OPTION` 绑定 key，`paramsJSON` 通常为 `{}`；该接口返回的数组或 JSON 不能误作主表结果。查询条件错误的 `fieldErrors` 可包含 `parameter` 和稳定原因，按字段修正，不复制输入值到日志。普通查询只接受当前已启用的发布版本；查看已保存的历史版本使用管理员预览入口。旧 `publicationId`、停用、归档、会话失效或接口契约不兼容会明确失败；先重新读取当前报表及接口状态，再由管理员修复配置。

发布数据接口版本前，可调用 `report_api_impact`，传接口资源 `apiId` 与待发布的接口保存 `versionId`；`checkedReportCount` 是实际检查的关联已发布报表数，结果列出其中不兼容的报表、绑定和字段，`apiRevision` 是检查时接口管理修订，`truncated:true` 表示检查不完整。还须检查 `parametersCompared`；为 false 时旧发布契约不可用，面板新旧参数未比较，即使未截断且 `reports` 为空也不能认定参数兼容，应人工核对。它是时点预检，不阻止发布、不代替发布并发检查；报表或接口发生并发修改时重新检查。

用户实际发起导出时，`report_export` 接收 `{id,attemptId,publicationId,bindingKey,apiVersionId,confirmed:true}`；`attemptId` 由调用方生成并保存（32 位小写十六进制），同一操作者与 `attemptId` 的相同内容只返回原回执且不重复成功审计，不同内容冲突。`apiVersionId` 必须来自刚才成功查询结果的 `versionId`，只是检查结果是否过期，不是选择接口版本。响应丢失时用 `report_export_evidence` 按原 `id` 和 `attemptId` 核对本人是否曾登记；`status=unknown` 不证明未执行，不要重新提交。该历史事实不授予下载权限；`report_export_receipt` 仍复核当前报表及接口版本。导出工具只登记意图及权限复核，不返回文件、不代表文件已保存；如果需要交付 Excel，仍需使用受控客户端对同一完整结果生成文件。

创建报表、创建目录或复制报表时，调用前生成并保存 32 位小写十六进制 `attemptId`。响应丢失时调用 `operation_attempt_get`，例如 `{"tool":"report_create","attemptId":"原编号"}`；`resourceId` 指审计结果中的新资源 ID，创建结果未知时通常应省略。特别是 `report_copy` 的输入 `id` 是源报表，不是新副本 ID，不能用它作为 `resourceId`。该编号用于查证，不是幂等键；查无唯一证据返回 `unknown`，不要据此重发。

所有命令的 `confirmed:true` 只反映用户已经授权本次具体操作；未授权时不能自行变更。修订冲突先重读，写入结果不确定先按操作编号、资源 ID 和版本事实核对，不自动重放。工具错误按稳定 code 判断；不向日志或聊天泄露原始敏感参数、SQL 或密钥。

## 报表和接口发布前的下游核对

- `report_api_impact` 一次最多检查 100 个直接关联的已发布报表或面板，定义合计最多 8 MiB，每份最多展示 200 项问题。父接口沿引用最多追踪 8 层、合计 100 条引用，间接报表最多返回 100 条引用。任务最多检查 50 份定义、加密载荷合计 8 MiB，最多列 128 条步骤。直接绑定才参与兼容性判定，面板 HTML 中的业务字段仍须对照实际返回。分别看顶层 `truncated`、`parametersCompared`、`usage.truncated` 和 `usage.tasksAvailable`。任何截断、任务不可用或参数未比较，都须说明未覆盖范围。
- 从 `usage.parents` 和 `consumers` 定位间接依赖。`data_api_references_get` 传父接口 `id` 和该接口 `versionId` 检查实际出向引用，按接口与版本组合去重，不能假设父接口自动切到新版本。需要时用相关父接口的版本继续查 `report_api_impact`。查不到完整范围时明确剩余盲区，不能报告零影响。
- `usage.tasks[].needsRebind` 标记需要重绑的已确认步骤。核对任务修订、实际发布版本和每步参数，原始行导入再查 `scheduled_task_source_contract`。遇到并发改版先重读并重新检查。发布接口不自动替用户修改任务。

## 导出时先确定交付物

交付给他人前，先核实接收范围、敏感字段、能否获得同版完整结果和获准的文件传递渠道。缺少客户端文件生成能力时给出限制，不凭登记回执宣称已交付。[公告与通知](../../notifications/SKILL.md)没有文件附件参数。`data_export_link` 是可转发的下载凭据，申请链接和对外分享各自需要授权，不默认写进公告。核对文件生成、发送、渠道接收、对方实际下载或收件各自的证据。

- 源 SQL 明细用 `data_export_create`，通过 `data_export_get` 查看完成状态。它不运行接口转换、字典或合计。
- 报表主查询的处理结果用 `report_query` 取得完整 FINAL。检验有无脚本计算列、字典、合计和精确小数，逐列对照。需要报表文件时，客户端从同一完整结果按报表列生成。`report_export` 和 `report_export_receipt` 只证明登记或版本核对，不能据此宣称已生成、已下载或已保存文件。

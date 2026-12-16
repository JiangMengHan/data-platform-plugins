# 面板配置和操作

`PANEL` 是独立的面板类型，创建后不能转换成 `STANDARD`。管理端两类管理员可配置、预览和使用。按[客户端报表权限](../../portal-access/SKILL.md)授权的客户端用户只能查看、查询及导出已启用的发布版，不能执行写绑定。先读取 `report_capabilities` 并确认支持面板 v1。页面运行时与示例见[运行时说明](panel-runtime.md)。

## 定义和接口

`definitionJSON` 是精确 JSON 文本，只需提供接口 ID 列表及 HTML，例如：

```json
{"reportType":"PANEL","schemaVersion":1,"apiIds":["11111111111111111111111111111111","22222222222222222222222222222222"],"panel":{"html":"<div id=\"app\"></div>"}}
```

示例 ID 不是实际资源，必须从数据接口工具查询后替换。`apiIds` 可为空，最多 64 个且不能重复。直接用接口 ID 作为 HTML 的调用标识；不需要配置别名、用途、显示名称、字段依赖或写入操作类型。查询接口支持 `SQL_QUERY`、`JOIN_QUERY`、`UNION_QUERY` 和 `FIXED_DATA`；写入只支持 `SQL_EXECUTE`。固定数据保持原 JSON 形状，不能假设有 `rows`。

服务端根据接口资源自动判断用途，并在每次保存面板版本时固定已发布写接口的 `INSERT` / `UPDATE` / `DELETE` 类型。接口后来更改写操作类型，旧版本的该接口不可执行，须核对后重新保存面板版本。草稿允许选择暂未发布或禁用的接口；未发布的写接口没有可固定的操作类型，发布接口后须重新保存面板版本。发布面板前所有接口都必须可用。面板不再提供人工字段依赖声明，不能提前保证 HTML 使用的字段存在；按真实接口契约编写和核对代码。

## 生命周期与查询

1. 从数据接口工具读取真实 ID 和契约；使用 `report_create` 传名称、目录和以上完整 `definitionJSON`；服务端根据定义中的 `reportType` 判断面板类型。读取 `report_version_latest` 取得保存版本及 revision，后续用 `report_version_save_compact` 追加版本；复制、移动、归档沿用报表工具。
2. `report_definition_validate` 检查输入和当前接口可用性，不执行数据查询或写入。用 `report_panel_bindings` 传面板 `id`、保存版本 `versionId` 和 `preview:true`，读取接口用途、发布版本、参数、响应字段及写操作类型；返回的 `previewPath` 可与管理端地址组合，交给有权管理员预览。
3. `report_preview_schema` 和 `report_preview` 使用保存版本作为 `publicationId`；已发布并启用后用 `report_schema` 和 `report_query`。这两个共享报表查询工具的 `bindingKey` 对面板填写所选的**接口 ID**；保留 `paramsJSON` 和结果中的精确数字文本。
4. 已获授权时用 `report_publish_compact` 指定保存版本并用 `report_set_enabled` 启用。资源操作的 revision 从 `report_get` 取，保存定义的 revision 从 `report_version_latest` 取。接口重新发布影响后续调用，不改变已经准入的调用快照；参数与返回字段变化须根据真实契约修复 HTML。

查询和预览不自动执行写入。多个接口不保证同一快照；接口可能命中自身 RAW 缓存。`report_api_impact` 是带数量和截断标记的时点预检，不能静态识别 HTML 中的字段依赖。

## 写入和结果核对

`report_panel_execute` 仅在用户明确授权该具体数据库修改后调用。传面板 `id`、面板 `versionId`、已选接口 `apiId`、从 `report_panel_bindings` 取得的 `expectedApiVersionId`、32 位小写十六进制随机 `attemptId`、`confirmed:true`，以及互斥的 `paramsJSON` 或 `batchItemsJSON` 精确 JSON 文本。预览时设置 `preview:true`；正式调用使用当前发布版本。接口 ID 不是任意调用权限：服务端检查该 ID 确实属于指定面板版本、用途为写入，且当前操作类型与保存快照一致。预期接口版本用于并发核对，不能指定旧版本执行。

```json
{"id":"<面板ID>","versionId":"<面板版本ID>","preview":true,"apiId":"<已选择的写接口ID>","expectedApiVersionId":"<当前接口版本ID>","attemptId":"<32位小写十六进制随机数>","paramsJSON":"{\"name\":\"示例\"}","confirmed":true}
```

所有占位值须替换为真实契约和用户授权的输入。尝试身份仅供核对，不是幂等键。明确返回 `effect=not_applied` 时直接反馈失败原因和修正建议，不发起核对。响应丢失或 `effect=unknown` 时，用 `report_panel_attempt` 按同一面板 ID、版本、接口 ID 和尝试身份查询本人审计事实，并结合经授权的目标数据核对；查无、多条或证据不足保持未知，不自动重试。`effect:applied` 也应先核对，不能重放。预览写入会修改真实数据；不同目标及批次的事务和部分成功语义沿用数据接口实际能力。

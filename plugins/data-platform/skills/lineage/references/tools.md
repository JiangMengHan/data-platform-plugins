# 工具用途、限制与参数

先按用途选工具，再核对影响和参数。表内为源码声明的根字段，空格分隔。嵌套结构、互斥或按条件必填项看本次工具签名和该技能流程。部署缺少工具或字段时停止依赖它的步骤，不擅自删参数。

命令·确认、命令·确认影响和确认指纹的测试须在本人明确认可本次操作后传 `confirmed: true`。标为确认影响的工具遇危险操作还须明确授权并传 `impactConfirmed: true`。无确认字段仍需相应授权。查询可能执行 SQL、读取敏感结果或消耗资源。`PROFILE` 须明确同意并传 `confirmExecution: true`。

| 工具 | 行为 | 用途与限制 | 声明必填 | 其他根字段 |
|---|---|---|---|---|
| `lineage_change_apply_checked` | 命令·确认 | 确认后只提交本人当前连接预览的血缘批次。先保存 attemptId，结果未知用 operation_attempt_get 核对，不重放。 | `confirmed` `token` `attemptId` | — |
| `lineage_change_preview` | 预览·签发一次性凭证 | 预览血缘变更或撤销指定批次，最多 240 项、256 KiB。返回差异、影响和 5 分钟一次性凭证。 | `reason` | `items` `revertBatch` |
| `lineage_changes_get` | 查询 | 分页查血缘历史或指定 batch 查看前后差异。 | — | `batch` `id` `page` `pageSize` |
| `lineage_resolve` | 查询 | 按技术路径、名称或平台 resourceId 定位已登记的资产、字段及规则。区分全局血缘批次 batch 与单项 revision。 | — | `assetId` `batch` `id` `keyword` `kind` `page` `pageSize` `resourceId` |
| `lineage_review` | 查询 | 只读核对已登记的字段和上游版本，含条件。缺失的登记及外部定义须另查。 | `id` | — |
| `lineage_trace` | 查询 | 按资产或字段 id 查上游或下游。输入序号从 0 开始。注意缺口、版本、隐藏条件和截断。指定 batch 仅查历史。 | `id` | `batch` `conditions` `cursor` `depth` `direction` |

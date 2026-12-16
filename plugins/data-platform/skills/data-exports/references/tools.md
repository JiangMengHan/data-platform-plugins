# 工具用途、限制与参数

先按用途选工具，再核对影响和参数。表内为源码声明的根字段，空格分隔。嵌套结构、互斥或按条件必填项看本次工具签名和该技能流程。部署缺少工具或字段时停止依赖它的步骤，不擅自删参数。

命令·确认、命令·确认影响和确认指纹的测试须在本人明确认可本次操作后传 `confirmed: true`。标为确认影响的工具遇危险操作还须明确授权并传 `impactConfirmed: true`。无确认字段仍需相应授权。查询可能执行 SQL、读取敏感结果或消耗资源。`PROFILE` 须明确同意并传 `confirmExecution: true`。

| 工具 | 行为 | 用途与限制 | 声明必填 | 其他根字段 |
|---|---|---|---|---|
| `data_export_create` | 命令·确认 | 按明确授权的连接、数据库、SQL 和格式提交后台导出；先保存 attemptId，结果未知按原编号核对，不自动重发。支持五类连接、视图及 ClickHouse 分布式表。 | `confirmed` `name` `connectionId` `expectedRuntimeGeneration` `database` `sql` `format` | `attemptId` `csvSafe` |
| `data_export_get` | 查询 | 按任务 ID 查询导出状态、已写行数和失败原因，不返回 SQL 或数据。 | `id` | — |
| `data_export_link` | 命令·确认 | 明确授权后为已完成任务生成持有者下载链接，有效期最长 15 分钟且不晚于文件到期。以本次返回的 expiresAt 为准，不支持逐条撤销。 | `confirmed` `id` | `attemptId` |
| `data_export_list` | 查询 | 分页查询数据导出任务摘要、执行状态和文件清理回执。失败任务的 fileDeleted 为 false 时，尚未确认清理完成。 | — | `keyword` `page` `pageSize` `phase` |

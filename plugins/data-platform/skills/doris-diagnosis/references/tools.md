# 工具用途、限制与参数

先按用途选工具，再核对影响和参数。表内为源码声明的根字段，空格分隔。嵌套结构、互斥或按条件必填项看本次工具签名和该技能流程。部署缺少工具或字段时停止依赖它的步骤，不擅自删参数。

命令·确认、命令·确认影响和确认指纹的测试须在本人明确认可本次操作后传 `confirmed: true`。标为确认影响的工具遇危险操作还须明确授权并传 `impactConfirmed: true`。无确认字段仍需相应授权。查询可能执行 SQL、读取敏感结果或消耗资源。`PROFILE` 须明确同意并传 `confirmExecution: true`。

| 工具 | 行为 | 用途与限制 | 声明必填 | 其他根字段 |
|---|---|---|---|---|
| `doris_query_list` | 查询 | 管理员查询主Doris运行查询或历史审计；kind为active或history，历史默认最近一小时，最多31天。按page/pageSize分页，检查resourceStatus与auditEnabled；SQL可能敏感。 | `kind` | `database` `from` `keyword` `minDurationMs` `page` `pageSize` `queryId` `state` `to` `user` |
| `doris_query_profile` | 查询 | 按Query ID只读获取已有Profile，不执行SQL；用列表结果connectionId作为expectedConnectionId防止切换主Doris后混淆。缺失可能是未采集、过期或不可见。 | `queryId` | `expectedConnectionId` |

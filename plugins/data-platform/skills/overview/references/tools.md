# 工具用途、限制与参数

先按用途选工具，再核对影响和参数。表内为源码声明的根字段，空格分隔。嵌套结构、互斥或按条件必填项看本次工具签名和该技能流程。部署缺少工具或字段时停止依赖它的步骤，不擅自删参数。

命令·确认、命令·确认影响和确认指纹的测试须在本人明确认可本次操作后传 `confirmed: true`。标为确认影响的工具遇危险操作还须明确授权并传 `impactConfirmed: true`。无确认字段仍需相应授权。查询可能执行 SQL、读取敏感结果或消耗资源。`PROFILE` 须明确同意并传 `confirmExecution: true`。

| 工具 | 行为 | 用途与限制 | 声明必填 | 其他根字段 |
|---|---|---|---|---|
| `platform_overview_get` | 查询 | 读取管理员可见的平台概览或指定类型的明细分页。load 区块返回 host 主机资源与调度状态、loads 活跃及等待数。缺失数值表示未知，不可按零处理。常驻行 tasks 是活动任务数，active 和 waiting 按实例统计。常驻任务见 current 和 recent 的 resident_task 区块，items.kind=resident_task 支持 pending、running、failed_current、failed。失败及跳过可返回稳定 errorCode；计划可返回当前生效的 cron、zone 和工作空间入口。区块可能为 unavailable、stale 或 not_configured；时间窗及跨页一致性以结果为准。不返回 SQL、脚本或凭据。 | — | `items` `limit` `sections` |

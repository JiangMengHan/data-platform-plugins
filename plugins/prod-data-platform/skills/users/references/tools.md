# 工具用途、限制与参数

先按用途选工具，再核对影响和参数。表内为源码声明的根字段，空格分隔。嵌套结构、互斥或按条件必填项看本次工具签名和该技能流程。部署缺少工具或字段时停止依赖它的步骤，不擅自删参数。

命令·确认、命令·确认影响和确认指纹的测试须在本人明确认可本次操作后传 `confirmed: true`。标为确认影响的工具遇危险操作还须明确授权并传 `impactConfirmed: true`。无确认字段仍需相应授权。查询可能执行 SQL、读取敏感结果或消耗资源。`PROFILE` 须明确同意并传 `confirmExecution: true`。

| 工具 | 行为 | 用途与限制 | 声明必填 | 其他根字段 |
|---|---|---|---|---|
| `user_create` | 命令·确认 | 仅超级管理员可确认后创建用户，email/role位于根级；先建立action=user_create、target=该邮箱的敏感输入引用。 | `confirmed` `email` `role` `inputRef` | `attemptId` |
| `user_list` | 查询 | 仅超级管理员可分页读取用户，支持keyword/role/active筛选；不返回密码。 | — | `active` `keyword` `page` `pageSize` `role` |
| `user_password_change` | 命令·确认 | 超级管理员和管理员可确认后修改本人密码；inputRef用途user_password_change，target为空。成功后当前连接须重新认证。 | `confirmed` `inputRef` | `attemptId` |
| `user_password_reset` | 命令·确认 | 仅超级管理员确认后可重置目标用户密码。inputRef 用途 user_password_reset，target 为用户 id，expected 与受保护计划 context.expected 一致。 | `id` `confirmed` `expected` `inputRef` | `attemptId` |
| `user_set_active` | 命令·确认 | 仅超级管理员可确认后按用户 id 和 expected 确认的旧邮箱、角色和状态设置 active。安全变更撤销该用户会话/OAuth连接，不能禁用本人。 | `id` `confirmed` `expected` `active` | `attemptId` |
| `user_update` | 命令·确认 | 仅超级管理员可确认后按用户 id 和 expected 确认的旧邮箱、角色和状态更新 input 内的新邮箱或角色。安全变更会撤销该用户会话及OAuth连接。 | `id` `confirmed` `expected` `input` | `attemptId` |

# 工具用途、限制与参数

先按用途选工具，再核对影响和参数。表内为源码声明的根字段，空格分隔。嵌套结构、互斥或按条件必填项看本次工具签名和该技能流程。部署缺少工具或字段时停止依赖它的步骤，不擅自删参数。

命令·确认、命令·确认影响和确认指纹的测试须在本人明确认可本次操作后传 `confirmed: true`。标为确认影响的工具遇危险操作还须明确授权并传 `impactConfirmed: true`。无确认字段仍需相应授权。查询可能执行 SQL、读取敏感结果或消耗资源。`PROFILE` 须明确同意并传 `confirmExecution: true`。

| 工具 | 行为 | 用途与限制 | 声明必填 | 其他根字段 |
|---|---|---|---|---|
| `identity_me` | 查询 | 读取当前OAuth代表的本人账号与实时角色；输入{}。开始业务或重新连接后先核对身份。 | — | — |
| `sensitive_input_begin` | 建立输入引用 | 为action/target建立五分钟单次秘密输入引用，返回受保护网页和inputRef。用户创建与重置密码仅限超级管理员；连接用途须context.connection，SSH 跳板机用途须context.sshBastion完整非秘密配置，新用户须context.role，企业微信 Webhook 用途须context.notification。页面展示并绑定本次计划，后续不能换配置取用。请本人在网页填写。 | `action` | `context` `target` |
| `sensitive_input_status` | 查询 | 按inputRef查询用途、到期与是否就绪，永不返回秘密；就绪后向原用途工具提交同一inputRef。 | `inputRef` | — |

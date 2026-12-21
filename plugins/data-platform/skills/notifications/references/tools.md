# 工具用途、限制与参数

先按用途选工具，再核对影响和参数。表内为源码声明的根字段，空格分隔。嵌套结构、互斥或按条件必填项看本次工具签名和该技能流程。部署缺少工具或字段时停止依赖它的步骤，不擅自删参数。

命令·确认、命令·确认影响和确认指纹的测试须在本人明确认可本次操作后传 `confirmed: true`。标为确认影响的工具遇危险操作还须明确授权并传 `impactConfirmed: true`。无确认字段仍需相应授权。查询可能执行 SQL、读取敏感结果或消耗资源。`PROFILE` 须明确同意并传 `confirmExecution: true`。

| 工具 | 行为 | 用途与限制 | 声明必填 | 其他根字段 |
|---|---|---|---|---|
| `notification_announcement_get` | 查询 | 读取系统通知公告内容及投递数量。 | `id` | — |
| `notification_announcement_list` | 查询 | 分页列出系统通知公告及投递数量。 | — | `page` `pageSize` |
| `notification_announcement_preview` | 查询 | 提交 requestId 和完整 input 预览受众。返回绑定请求、标题、正文、格式、渠道修订和收件集合的 audienceToken，不返回地址。发送仍需确认。 | `requestId` `input` | — |
| `notification_announcement_send` | 命令·确认 | 须先用相同 requestId 和完整 input 预览并提交 audienceToken。向全部启用用户或指定邮件组发送系统通知，可同时发送到企业微信。requestId 为调用方生成的唯一 32 位小写十六进制编号，同时作为公告 ID；重复提交相同编号和内容只返回原公告与原操作编号，不会重复投递。发送异步受理并生成投递记录。 | `confirmed` `requestId` `input` `audienceToken` | — |
| `notification_announcement_summaries` | 查询 | 分页读取公告摘要；按 ID 查询全文及投递。 | — | `page` `pageSize` |
| `notification_channel_create` | 命令·确认 | 新增通知渠道。WECOM 须先通过 sensitive_input_begin 和受保护页面填写 Webhook 地址，再传 inputRef；不要在聊天或工具参数中填写地址。EMAIL_GROUP 需要收件人列表。 | `confirmed` `input` | `attemptId` `inputRef` |
| `notification_channel_delete` | 命令·确认 | 可恢复地删除通知渠道：同一事务停用并标记删除，默认列表隐藏，历史投递仍可查询。被当前或待发布任务配置、未终结运行、待发送投递引用时拒绝删除。恢复不会自动启用渠道。 | `id` `confirmed` | `attemptId` |
| `notification_channel_get` | 查询 | 按渠道 ID 读取配置；Webhook 地址只显示脱敏摘要。 | `id` | — |
| `notification_channel_list` | 查询 | 分页列出通知渠道（企业微信 Webhook 与邮件组）。默认隐藏已删除渠道；status=DELETED 仅列出已删除渠道，status=ALL 返回两者。Webhook 只返回脱敏地址摘要，不返回完整地址。 | — | `keyword` `page` `pageSize` `status` `type` |
| `notification_channel_patch` | 命令·确认 | 按修订局部修改通知渠道；省略字段保留，Webhook 更换仍须受保护输入。 | `confirmed` `id` `revision` `patch` | `attemptId` |
| `notification_channel_restore` | 命令·确认 | 恢复已删除的通知渠道。恢复只清除删除标记并保持停用；必须再显式启用后才会产生新投递。 | `confirmed` `id` `revision` | `attemptId` |
| `notification_channel_set_enabled_checked` | 命令·确认 | 确认后按修订启停通知渠道；必须显式提供目标 enabled 状态。 | `confirmed` `id` `revision` `enabled` | `attemptId` |
| `notification_channel_test` | 命令·确认 | 向渠道发送一条测试通知。requestId 为调用方生成的唯一 32 位小写十六进制编号，同时作为投递 ID；重复提交相同编号和内容只返回原投递与原操作编号，不会重复发送。 | `confirmed` `id` `requestId` | — |
| `notification_channel_update` | 命令·确认 | 按当前 revision 完整替换通知字段，省略字段会使用零值；局部更新优先使用 notification_channel_patch。Webhook 更换须受保护输入。 | `confirmed` `id` `revision` `input` | `attemptId` `inputRef` |
| `notification_delivery_get` | 查询 | 读取单条投递记录及安全消息正文。未取得回执的投递记失败，可能已送达，禁止自动重发。不含收件人地址明细。 | `id` | — |
| `notification_delivery_list` | 查询 | 分页查询通知投递记录，可按状态、渠道类型、事件、来源和日期筛选。常驻任务传 sourceType=RESIDENT_TASK 并按需指定 sourceId。不返回收件人地址明细。 | — | `channelType` `eventType` `from` `page` `pageSize` `sourceId` `sourceType` `status` `to` |
| `notification_delivery_resend` | 命令·确认 | 先用新 requestId 预览，带回同一编号和 previewToken 重发失败的投递。缺少回执时可能已送达。原记录保留。企业微信重发使用渠道当前 Webhook 地址，可能造成重复消息，请先核对渠道侧记录。requestId 同时作为新投递 ID；重复提交相同编号和内容不会再次投递。 | `confirmed` `id` `requestId` `previewToken` | — |
| `notification_delivery_resend_preview` | 查询 | 用原投递 id 和新 requestId 预览差异及人数，不返回地址。确认后重发须带回同一 requestId 和 previewToken。 | `id` `requestId` | — |

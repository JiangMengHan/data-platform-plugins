# 工具参数速查

按工具全名定位。表内为源码声明的根字段，空格分隔。嵌套结构、互斥或按条件必填项看本次工具签名和该技能流程。部署缺少工具或字段时停止依赖它的步骤，不擅自删参数。

命令·确认和确认指纹的测试须在本人明确认可本次操作后传 `confirmed: true`。无确认字段仍需相应授权。查询可能执行 SQL、读取敏感结果或消耗资源。`PROFILE` 须明确同意并传 `confirmExecution: true`。

| 工具 | 行为 | 声明必填 | 其他根字段 |
|---|---|---|---|
| `notification_announcement_get` | 查询 | `id` | — |
| `notification_announcement_list` | 查询 | — | `page` `pageSize` |
| `notification_announcement_preview` | 查询 | `input` | — |
| `notification_announcement_send` | 命令·确认 | `confirmed` `requestId` `input` | `audienceToken` |
| `notification_announcement_summaries` | 查询 | — | `page` `pageSize` |
| `notification_channel_create` | 命令·确认 | `confirmed` `input` | `inputRef` |
| `notification_channel_delete` | 命令·确认 | `id` `confirmed` | — |
| `notification_channel_get` | 查询 | `id` | — |
| `notification_channel_list` | 查询 | — | `keyword` `page` `pageSize` `status` `type` |
| `notification_channel_patch` | 命令·确认 | `confirmed` `id` `revision` `patch` | — |
| `notification_channel_restore` | 命令·确认 | `confirmed` `id` `revision` | — |
| `notification_channel_set_enabled_checked` | 命令·确认 | `confirmed` `id` `revision` `enabled` | — |
| `notification_channel_test` | 命令·确认 | `confirmed` `id` `requestId` | — |
| `notification_channel_update` | 命令·确认 | `confirmed` `id` `revision` `input` | `inputRef` |
| `notification_delivery_get` | 查询 | `id` | — |
| `notification_delivery_list` | 查询 | — | `channelType` `eventType` `from` `page` `pageSize` `sourceId` `sourceType` `status` `to` |
| `notification_delivery_resend` | 命令·确认 | `confirmed` `id` `requestId` | `previewToken` |
| `notification_delivery_resend_preview` | 查询 | `id` | — |

---
name: prod-data-platform-notifications
description: 线上：在数据开发平台管理企业微信 Webhook 与邮件组渠道、发送系统通知，并为定时任务显式配置运行通知和核对投递记录。
---

**当前环境：线上。** 只有用户对当前任务明确要求连接线上时才使用 `prod-data-platform` 对应的 MCP 工具；不混用测试服，未明确时先询问。

# 通知中心

需要多项关联业务操作共同完成当前任务时，先遵循[多操作任务的方案与确认](../task-planning/SKILL.md)，澄清需求、统一展示详细方案并取得用户明确认可后再执行；制定方案所需的只读核对按该技能处理。

通知中心是管理员共享资源：企业微信机器人 Webhook 和邮件组是投递渠道，定时任务按版本显式选择通知模式与渠道，管理员也可以向平台全部启用用户或指定邮件组发送系统公告。全部操作通过平台 MCP 完成，先发现 `notification_*` 工具并以实际 schema 为准。默认没有任何通知：任务不配置就不发送；不存在按渠道自动订阅。

## 渠道

- `notification_channel_list` 支持 `type`（`WECOM` / `EMAIL_GROUP`）和 `keyword`。Webhook 渠道只返回 `urlSummary` 脱敏摘要，永远不要索取或猜测完整地址。
- 新增 `WECOM` 时先调用 `sensitive_input_begin`：`action=notification_webhook_create`，`target` 为渠道名，`context.notification` 包含与后续 `input` 一致的 `name`、`description`、`enabled`、`messageType`（`TEXT` / `MARKDOWN_V2`）、`mentionAll` 和 `revision:0`。请本人打开返回的受保护网页填写企业微信机器人地址；就绪后调用 `notification_channel_create`，传相同非秘密 `input`、`inputRef` 和 `confirmed:true`。地址不得放入聊天或工具参数，平台加密保存并只返回脱敏摘要。`EMAIL_GROUP` 使用 1–50 个合法 `recipients`，不传 `inputRef`。
- 优先使用 `notification_channel_patch` 修改部分字段：传 `id`、最新 `revision`、`patch` 和 `confirmed:true`，省略字段保持原值，Webhook 不可通过 patch 更换。`notification_channel_update` 是完整替换，必须传完整非秘密 `input`，缺省字段会使用零值；默认保留原 Webhook。需要更换时，先用 `action=notification_webhook_update`、`target=渠道 ID`、`context.notification`（包含新配置和当前 `revision`）建立受保护输入，并在完整更新时传 `inputRef`。页面与提交内容、目标、用户和连接必须一致。启停优先用 `notification_channel_set_enabled_checked`，传最新 `revision` 并明确传 `enabled:true/false`。删除只传 `id` 和 `confirmed:true`，被任务版本或未终结投递引用时拒绝删除。
- `notification_channel_test` 向渠道发送固定测试消息；`requestId` 用于结果未知时核对，`status` 为 `SUCCEEDED` 才代表渠道可用。

## 任务通知

定时任务的创建和更新工具接受：

- `notifyMode`：`NONE`（默认，不通知）、`SUCCESS`、`FAILURE`（包含 `needs_verification`）、`ALWAYS`。
- `notifyChannelIds`：显式选择的渠道 ID；模式非 `NONE` 时必填，渠道必须启用。

通知配置随任务版本固定；后续编辑只影响新版本和之后受理的运行。主动取消不通知。除非用户明确要求，不要为任务添加通知或猜测渠道；先列出渠道并与用户确认目标。消息只包含任务名、运行 ID、触发方式、计划时刻、错误码和管理端链接，不包含 SQL、结果或凭据。

## 系统公告

`notification_announcement_send` 传 `input`：

- `title`、`content`、`contentType`（`TEXT` / `HTML`）。
- `recipientScope`：`ALL_USERS`（平台全部启用用户，邮件密送，最多 500 人）或 `EMAIL_GROUPS`（配合 `emailGroupIds`）。
- `webhookChannelIds`：可选，同时发送企业微信；企业微信收到纯文本正文。

发送前先使用 `notification_announcement_preview`，`input` 传相同的 `recipientScope`、`emailGroupIds`、`webhookChannelIds`，向用户确认范围、人数与渠道；预览不发送消息或返回收件人地址。把返回的 `audienceToken` 原样用于 `notification_announcement_send`，平台在受理时复核当前用户、收件人集合和渠道修订。渠道或用户目录变化、服务重启后需重新预览，不能猜测令牌或复用旧确认。使用令牌的投递固定渠道修订；派发前修订已变化时标记失败且不发送，匹配时使用已核对的渠道快照；邮件收件人使用受理时快照。未传令牌的旧调用保持原有派发行为。公告正文与收件人明细不进入审计；不要将密码、令牌或敏感凭据写入公告。需要筛选历史时优先 `notification_announcement_summaries`，正文按需使用 `notification_announcement_get`；原 `notification_announcement_list` 仍返回完整历史。

## 投递记录与重发

`notification_delivery_list` 可按 `status`、`channelType`、`eventType`、`sourceType`、`sourceId`、`from`、`to` 筛选；核对单条公告传 `sourceType=ANNOUNCEMENT` 和公告 ID 作为 `sourceId`。`notification_delivery_get` 读取安全正文。状态含义：`PENDING` 待发送、`SENDING` 发送中、`SUCCEEDED` 成功、`FAILED` 明确失败、`UNKNOWN` 结果待核对。列表不返回收件人地址明细。

只有 `FAILED` 或 `UNKNOWN` 可以人工重发。先调用 `notification_delivery_resend_preview` 查看原投递人数、当前人数及新增/移除人数，结果不包含地址；向用户解释重发目标和可能产生重复。邮件重发使用原投递收件人快照，即使邮件组成员后来变化。确认后 `notification_delivery_resend` 传投递 `id`、新的稳定 `requestId`、预览的 `previewToken` 和 `confirmed:true`；目标变化时重新预览。使用令牌的重发固定渠道修订，派发前已变化则失败并且不发送，匹配时使用已核对的快照；未传令牌的旧重发仍使用实际派发时的渠道。新投递保留原记录；未知结果先核对渠道与企业微信/邮件侧记录，不直接重发。

## 限制

唯一支持企业微信机器人与 SMTP 邮件；无短信或钉钉。邮件以 SMTP relay 接受为成功，不保证最终送达；企业微信以 `errcode=0` 为成功。投递记录不自动清理。仅管理员可操作，凭据不进入聊天、参数日志或审计。

---
name: prod-data-platform-notifications
description: 线上：在数据开发平台管理企业微信 Webhook 与邮件组渠道、发送系统通知，并为定时任务显式配置运行通知和核对投递记录。
---

**当前环境：线上。** 只有用户对当前任务明确要求连接线上时才使用 `prod-data-platform` 对应的 MCP 工具，不混用测试服。环境不明确时先询问。只读授权不含写入。线上删除须先说明目标、影响和恢复限制，取得明确确认。

# 通知中心

先判断是配置任务通知、主动公告、测试渠道还是重新投递。核对收件范围、版本、正文和外发授权，配置成功不代表消息已发出。渠道接受也不证明个人已读。公告工具没有附件字段，不能代替[报表文件交付](../reports/references/workflows.md#导出时先确定交付物)。

查找工具、确认要求或必填参数时，按需查[本模块工具表](references/tools.md)。

公告标题最多 200 个字符，正文最多 32000 字节。指定邮件组和 Webhook 各最多 20 个，收件用户并集最多 500 人。发送前用 `notification_announcement_preview`，重发前用 `notification_delivery_resend_preview`。发送时传 `audienceToken`，重发时传 `previewToken` 绑定经确认的目标，发生变化就重新核对。渠道测试也会真实外发。

多项关联业务操作或单项高风险操作（含线上删除）先按[任务方案与高风险操作确认](../task-planning/SKILL.md)核对影响并取得明确认可。已批准的同一方案无需逐步重复确认。

通知中心是管理员共享资源：企业微信机器人 Webhook 和邮件组是投递渠道，定时任务按版本显式选择通知模式与渠道，管理员也可以向平台全部启用用户或指定邮件组发送系统公告。全部操作通过平台 MCP 完成，先发现 `notification_*` 工具并以实际 schema 为准。默认没有任何通知：任务不配置就不发送；不存在按渠道自动订阅。

## 渠道

- `notification_channel_list` 支持 `type`（`WECOM` / `EMAIL_GROUP`）、`keyword` 和 `status`（默认 `ACTIVE`，亦可 `DELETED` / `ALL`）。删除为软删除；需要恢复时先查已删除渠道，再以当前 `revision` 和确认调用 `notification_channel_restore`，恢复后仍停用。Webhook 渠道只返回 `urlSummary` 脱敏摘要，永远不要索取或猜测完整地址。
- 新增 `WECOM` 时先调用 `sensitive_input_begin`：`action=notification_webhook_create`，`target` 为渠道名，`context.notification` 包含与后续 `input` 一致的 `name`、`description`、`enabled`、`messageType`（`TEXT` / `MARKDOWN_V2`）、`mentionAll` 和 `revision:0`。请本人打开返回的受保护网页填写企业微信机器人地址；就绪后调用 `notification_channel_create`，传相同非秘密 `input`、`inputRef` 和 `confirmed:true`。地址不得放入聊天或工具参数，平台加密保存并只返回脱敏摘要。`EMAIL_GROUP` 使用 1–50 个合法 `recipients`，不传 `inputRef`。
- 优先使用 `notification_channel_patch` 修改部分字段：传 `id`、最新 `revision`、`patch` 和 `confirmed:true`，省略字段保持原值，Webhook 不可通过 patch 更换。`notification_channel_update` 是完整替换，必须传完整非秘密 `input`，缺省字段会使用零值；默认保留原 Webhook。需要更换时，先用 `action=notification_webhook_update`、`target=渠道 ID`、`context.notification`（包含新配置和当前 `revision`）建立受保护输入，并在完整更新时传 `inputRef`。页面与提交内容、目标、用户和连接必须一致。启停优先用 `notification_channel_set_enabled_checked`，传最新 `revision` 并明确传 `enabled:true/false`。

- 删除前用 `notification_channel_get` 核对名称、ID、修订、启用状态和脱敏目标，说明投递影响和恢复后仍停用。`notification_channel_delete` 只接收 `id` 和 `confirmed:true`，不校验用户看过的修订。执行前重读，变化时暂停并重新确认。重读无法消除并发窗口，若用户要求严格限定某一修订，说明限制并暂停。服务端在事务内检查当前或待发布任务配置、活动运行、待发送或发送中投递等引用，若受阻不得自动改任务或取消投递。普通历史版本和终结投递不因此阻塞。
- `notification_channel_test` 会真实发送固定测试消息，须先确认渠道、接收范围及实际投递意图；`requestId` 用于结果未知时核对，`status=SUCCEEDED` 只表示本次测试被渠道接受；发送失败先查原投递，不自动再发测试消息。测试允许停用渠道，正式投递还须核对渠道是否启用。SMTP 接受也不保证最终送达。

## 数据通知

按数据条件告警、定期发送日报时，使用[数据通知任务](../scheduled-tasks/references/data-notice.md)。任务配置模板和渠道，查询接口正常返回数据。业务事件 `DATA_NOTIFICATION` 与执行失败提醒分开。渠道和修订从 `notification_channel_list` 取得，试算不外发，投递按运行查看 `deliveries` 和 `notification_delivery_get`。

## 任务通知

[工作空间常驻任务](../resident-tasks/SKILL.md)按配置中的 `channelId`、`channelRevision` 核对渠道。用 `notification_delivery_list` 传 `sourceType=RESIDENT_TASK`，`sourceId` 传任务 ID。可按下表的 `eventType` 过滤，再按投递记录里的原运行编号查实例和进度。投递成功只证明渠道已接受告警。常驻任务与下述定时任务使用各自的通知配置。

| 常驻告警事件 | 核对内容 |
|---|---|
| `RESIDENT_FAILED` | 运行失败，查原运行和实例错误码 |
| `RESIDENT_EXIT_UNKNOWN` | 未证实进程退出，保留原实例身份核对 |
| `RESIDENT_RESTART_EXHAUSTED` | 达到自动恢复上限，核查连续失败的尝试和外部写入影响 |
| `RESIDENT_STALLED` | 有积压却未持续提交，检查分区进度与最近提交时间 |
| `RESIDENT_LAG_GROWTH` | 积压持续增长，对比输入增长与已提交位点的推进速度 |

数据导入、接口执行、工作空间脚本的创建和更新工具接受：

- `notifyMode`：`NONE`（默认，不通知）、`SUCCESS`、`FAILURE`、`ALWAYS`。
- `notifyChannelIds`：显式选择的渠道 ID；模式非 `NONE` 时必填，渠道必须启用。

通知配置随任务版本固定；后续编辑只影响新版本和之后受理的运行。主动取消不通知。除非用户明确要求，不要为任务添加通知或猜测渠道；先列出渠道并与用户确认目标。消息可包含任务及运行编号、触发方式、计划时刻、脱敏失败原因、错误码和管理端链接。失败原因可带失败步骤、后续跳过数及部分批次统计。消息不包含 SQL、结果原文或凭据。

## 系统公告

1. 先生成 32 位小写十六进制随机 `requestId`，同时用作公告 ID。调用 `notification_announcement_preview` 时传 `requestId` 和完整 `input`。预览不会发送或返回邮箱地址。
2. `input` 填 `title`、`content`、`contentType`（`TEXT` 或 `HTML`）、`recipientScope`。`ALL_USERS` 邮件密送全部启用用户，`EMAIL_GROUPS` 必须提供 `emailGroupIds`。收件人并集为 1 至 500 人。`webhookChannelIds` 可同时发送企业微信。HTML 不自动转纯文本。按渠道设置，企业微信 text 最多 2048 字节，markdown_v2 最多 4096 字节。`notification_body_limit` 需明确调整正文或目标，不能自行截断。
3. 向用户说明最终标题、正文、收件范围、人数、渠道及提醒所有人的影响。同一方案已明确认可时不重复询问。调用 `notification_announcement_send`，顶层传预览时的 `requestId`、完整的相同 `input`、返回的 `audienceToken` 和 `confirmed:true`。没有相应令牌不得提交。
4. 预览令牌绑定本人、请求编号、正文、标题、格式、收件人集合及渠道修订。`notification_preview_conflict` 或服务重启后先重新预览，内容或目标发生变化才重新确认。派发前渠道修订已变时会失败，不会改发新地址。历史已受理投递沿用原回执和绑定方式。
5. 受理后异步投递。查历史先用 `notification_announcement_summaries`，按需用 `notification_announcement_get` 读取公告。`notification_announcement_list` 仍返回完整历史。响应未知只用原公告 ID 核对，不重放。不要将密码、令牌或敏感凭据写入公告。

## 投递记录与重发

`notification_delivery_list` 可按 `status`、`channelType`、`eventType`、`sourceType`、`sourceId`、`from`、`to` 筛选；核对单条公告传 `sourceType=ANNOUNCEMENT` 和公告 ID 作为 `sourceId`。`notification_delivery_get` 读取安全正文。状态含义：`PENDING` 待发送、`SENDING` 发送中、`SUCCEEDED` 成功、`FAILED` 投递失败。未取得渠道接受回执时也记为失败，`notification_delivery_unknown` 提示可能已送达。运行和投递结果分别查看。列表不返回收件人地址明细。

仅在用户明确要求时为 `FAILED` 投递安排重发。先查原渠道侧记录。消息已送达时无需重发。预览若有 `mayHaveBeenDelivered=true`，必须明确说明可能重复送达，字段缺失也不能证明未送达。生成新的稳定 `requestId` 作为新投递 ID，将原投递 `id` 和新 `requestId` 一同传给 `notification_delivery_resend_preview`，核对原收件人数、当前人数及差异。邮件重发沿用原投递的收件人快照。企业微信使用预览确认的当前渠道地址，地址可能已与原发送时不同。

向用户展示预览结果和重复风险，取得本次重发的明确授权后，`notification_delivery_resend` 须传相同 `id`、`requestId`、返回的 `previewToken` 和 `confirmed:true`。目标改变后重新预览并确认。新投递保留原记录。响应丢失时通过 `notification_delivery_get` 查新投递 ID 和 `resendOf`，不再次重发。

## 限制

唯一支持企业微信机器人与 SMTP 邮件；无短信或钉钉。邮件以 SMTP relay 接受为成功，不保证最终送达；企业微信以 `errcode=0` 为成功。投递记录不自动清理。仅管理员可操作，凭据不进入聊天、参数日志或审计。

企业微信返回明确业务拒绝时按失败报告，检查渠道及消息条件。只有有效回执中的显式成功码才确认成功。响应缺字段、截断或发送后失联不能确认投递，先查看原渠道记录，不能直接重发。定时任务的运行结果和通知投递结果分别报告。

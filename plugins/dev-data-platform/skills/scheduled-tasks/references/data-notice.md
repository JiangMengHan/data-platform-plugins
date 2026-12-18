# 数据通知任务

适用于跨库核对、数据质量告警、超期清单和日报。先核对环境、业务窗口、允许外发的数据范围、模板和接收人。多资源操作继续遵循[任务方案](../../task-planning/SKILL.md)。发现 `scheduled_task_notice_*` 和必要的公共工具后再操作。工具新装默认关闭，不能绕过环境策略。

1. 用 `scheduled_task_notice_contract` 的 `id` 读取当前启用的表格查询接口。只用稳定标量列 `fields[].property` 和 `parametersJSON` 中的外部参数。支持 SQL_QUERY、JOIN_QUERY、UNION_QUERY，禁用写接口。业务逻辑可用普通查询、前置或组合查询。核对时区和过滤条件，跨库无共享快照。任务读取完整 FINAL，跳过跨次缓存，无需开放原始行导入。
2. 用 `notification_channel_list` 核对启用渠道及修订。业务通知 `channels` 至少一个，执行失败提醒 `failures` 可空，两组合计最多 20 个不同渠道。确认收件范围与可外发字段。渠道或接口版本变化时重新核对，不自动切换目标。
3. `scheduled_task_notice_preview` 传以下结构，示例 ID 需替换。可另传 `scheduledAt` 指定带时区的试算计划时刻。执行只读查询和模板校验，不投递。核对 `matched`、`rowCount`、比较值以及命中时的标题与正文。渠道字节限制按实际消息检查。

```json
{
  "name":"订单对账",
  "rule":{"zone":"Asia/Shanghai","cron":"0 3 * * *"},
  "definition":{
    "apiId":"<接口 ID>","versionId":"<当前发布版本>",
    "params":{"bizDate":{"source":"PREVIOUS_DAY_START"}},
    "condition":{"mode":"COMPARE","field":"source_count","operator":"NE","otherField":"target_count"},
    "title":"{{params.bizDate}} 订单对账",
    "body":"源库 {{row.source_count}} 笔，目标库 {{row.target_count}} 笔。",
    "channels":[{"id":"<已确认渠道 ID>","revision":1}],
    "failures":[]
  }
}
```

4. 确认后移除试算时刻，用 `scheduled_task_notice_create`，另传 `requestId` 和 `confirmed:true`。默认停用，按授权用 `scheduled_task_set_enabled` 启用。`scheduled_task_get` 的 `notice` 是任务定义。更新先核对当前任务修订，用 `scheduled_task_notice_update_safe` 加 `id` 和 `revision` 全量替换。已启用任务更新后会按新配置执行，省略失败渠道会清空该项。空 Cron 表示仅手动，手动按受理时刻解析已保存的参数来源。
5. 正式运行需确认外发影响，`scheduled_task_notice_run_now` 传任务 `id`、`revision`、新 `requestId` 和 `confirmed:true`。命令响应未知先用 `scheduled_task_request_get` 按原动作和请求核对。`scheduled_task_run_get` 中查询成功且没有投递表示未触发，有投递时按 `deliveries` 的编号查询实际状态。执行失败无法判断业务是否异常，失败提醒独立投递。渠道缺少接受回执时投递记为失败，消息可能已送达，不得直接重发。一次运行每个渠道最多一条，不同运行独立判断。

## 条件和模板

- `NON_EMPTY` 有明细、`EMPTY` 无明细、`ALWAYS` 查询成功均发送。`COUNT(*)` 等于 0 通常仍返回一行。`COMPARE` 要求一行，比较符为 EQ、NE、GT、GE、LT、LE，大小比较仅支持数值。右侧可用同类型 `otherField` 或精确 JSON 标量文本 `valueJSON`，二选一。不能将查询失败、缺列、NULL 或结果超限当作零。
- 标题和正文用 `{{task.name}}`、`{{task.scheduledAt}}`、`{{meta.rowCount}}`、`{{params.参数名}}`。参数来源为 STATIC 配合精确 valueJSON 或 SCHEDULED_AT、PREVIOUS_DAY_START、PREVIOUS_DAY_END。单行模式 COMPARE 或 NON_EMPTY 可直接用 `{{row.字段名}}`。多行时将行字段放在 `line`，如 `{{row.project}} 相差 {{row.diff_count}} 笔`，汇总后每渠道一条。EMPTY 不得用行字段或 line。
- 只替换一次，不执行表达式。标题最多 200 字，正文含明细最多 32768 字节，最多展开 200 行。企业微信另有标题和正文合并后的纯文本 2048 字节或 Markdown 4096 字节限制。`scheduled_notice_template` 核对变量及模式，`scheduled_notice_result` 核对行数与空值，`scheduled_notice_limit` 汇总或缩短正文，`scheduled_notice_query` 核对接口运行日志。禁止向模板放入凭据和未授权数据。

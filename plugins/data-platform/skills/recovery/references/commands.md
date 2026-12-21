# 原操作核对索引

每次写入前先查实际工具契约。仅生成该工具支持的请求或尝试编号，随原动作、环境、本人身份、资源 ID 和版本保留，收到回执后记下操作编号。不要保存密码、令牌、SQL 或原始业务数据。

| 原命令 | 响应丢失时优先查询 |
| --- | --- |
| 支持可选 `attemptId` 的命令，如连接维护、运行环境、接口保存与发布、通知渠道、报表、Kafka 建 Topic 或发消息、知识、缓存和数据导出 | `operation_attempt_get` 传原 `tool`、原 `attemptId` 和已知的结果 `resourceId`。复制目标未知时省略，不填源 ID。 |
| [接口开放](../../open-api/SKILL.md) `open_api_change_apply_checked` | 用 `operation_attempt_get` 查原工具与原 attemptId。不得重放，密钥只能在网页签发。 |
| [客户端报表权限](../../portal-access/SKILL.md) `portal_group_create`、`portal_group_patch`、`portal_group_delete`、`portal_access_patch` | 用 `operation_attempt_get` 查原命令和原 `attemptId`。核对权限组及用户权限只能辅助判断。令牌已消费或过期无法证明原操作结果，结果未知时不得重新预览后重发。 |
| 工作空间、草稿节点、发布或恢复 | `workspace_request_get` 传原动作和 `requestId`。变量用 `workspace_variable_request_get`，运行、停止及运行文件删除用 `workspace_run_request_get`，后两者另需原 `workspaceId`。 |
| [工作空间常驻任务](../../resident-tasks/SKILL.md#操作与原回执) | `resident_task_request_get` 传原 `requestId`、完整 `action`、原 `taskId`（创建时可省略）。按原 `runId` 另查 `resident_run_get`，核实实例与提交证据。 |
| 定时任务、ETL、主机管理 | 分别用 `scheduled_task_request_get`（原完整动作和 `requestId`）、`data_etl_request_get` 或 `host_command_get`（原 `requestId`）。核对返回目标、动作和关联运行。 |
| 定时导入 | 受理后查 `scheduled_task_run_get` 和 `scheduled_task_import_evidence`。按[失败诊断与对账](import-failures.md)查看全部批次、前后置接口和被跳过的来源。数据已齐无需补数，有缺口先列方案，获批后只补仍缺失的记录。 |
| 接口执行任务 | 用 `scheduled_task_run_get`、`scheduled_task_api_steps` 按 `interruption` 和各步 `requestId`、`operationId` 定位中断点。列出已提交、未发送、无回执和已跳过的步骤。各步独立提交，失败不授权重跑。 |
| SQL 工作台执行、写接口、面板写绑定 | 按原 `attemptId` 分别查 `sql_console_attempt_get`、`data_api_sql_attempt_get`、`report_panel_attempt`，带齐原连接、接口或面板版本及绑定。 |
| Doris SQL、Routine Load 控制作业、定时 Job | 用原连接及 `attemptId` 分别查 `doris_sql_attempt_get`、`doris_routine_load_attempt_get`、`doris_scheduled_job_attempt_get`。定时 Job 另传完整审计动作。有操作号先查领域命令 `doris_operation_get({operationId})` 和审计 `operation_log_get({id:operationId})`。发送前拒绝可能尚未建立领域命令。原回执 `effect=not_applied` 可确认本次未生效，单凭未查到记录不能判断。Doris 管理写命令须使用新的尝试编号，不能跨目标或动作复用。异步作业按原对象、作业编号和版本观察，受理不代表完成。 |
| Stream Load、报表导出登记 | 按各自协议查 `doris_stream_load_get` 或 `report_export_evidence`。预留上传不表示导入，登记导出不表示文件已保存。 |
| 公告与投递 | 按[通知中心](../../notifications/SKILL.md)核对公告 ID、投递状态及原目标。重发可能重复，须重新预览并明确确认。 |

没有可用尝试编号或专用入口时，例如旧客户端未提交可选编号时，保留已有操作编号，按实际可见的审计及资源状态辅助核实。当前状态不能单独证明某次命令的结果。查无、歧义或证据不足保持未知。不能用新编号重发，也不能给不支持的工具补造字段。

先区分受理、终态、提交、可见和业务对账。部分成功要列出已完成步骤或批次，不能把失败推断为全部回滚。只读排查不改变运行状态，不重启脚本、重放消费、重发消息或补写历史数据。证据不足时说明缺少什么、对结论有何影响。

## 写入结果检查

工作台、Doris SQL、数据接口与面板写入收到 `effect=not_applied` 时，直接反馈当前命令失败及其 `code`、`message`，不需要再查证或重提。数据库授权不足应检查所用数据库账号，不能更换平台身份绕过。若已按原编号查询，`failed`、`denied` 可附带经过脱敏的具体失败原因，旧版回执和部分记录只有状态与操作编号。当前命令未生效不能用来推断之前的命令或批次已回滚。

SQL 写入返回 `effect=unknown`、响应丢失或超时断连而没有确定回执时，数据库可能已经执行。使用 `data_api_sql_attempt_get` 传原接口 `id` 和调用前保存的 `attemptId` 查询本人审计证据；Doris 直接 SQL 使用 `doris_sql_attempt_get` 传原 `connectionId` 和 `attemptId`。缺少记录或有多条匹配均保持未知，再根据授权检查目标数据库事实；不自动重试，不能依据编号推断有重放保障。取消等待不撤回已发送 SQL。

执行成功但后续刷新失败时，单独报告刷新错误，不要再次发送写入。可用的 `operationId` 用于查阅操作日志，但不能替代数据库结果检查。

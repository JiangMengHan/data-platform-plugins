---
name: data-platform-data-exports
description: 在数据开发平台将一条受控 SELECT 后台导出 CSV 或 XLSX，核对文件清理和短期链接。按报表展示口径交付时先核对 FINAL 与报表导出能力。
---

# 数据导出

查找工具、确认要求或必填参数时，按需查[本模块工具表](references/tools.md)。

`data_export_create` 接收最终 SQL，没有绑定参数数组。先在相同库验证最终投影、顺序和边界。用户需要带脚本、维表或合计的 FINAL 时，先确认能否等价表达为受控 SQL，不能直接改用源查询冒充。报表的 `report_export` 仅登记导出意图。带字典、脚本、合计或精确小数的结果应在相同发布版本与参数下逐列对账，核实文件是否真正生成。

多项关联业务操作或单项高风险操作（含线上删除）先按[任务方案与高风险操作确认](../task-planning/SKILL.md)核对影响并取得明确认可。已批准的同一方案无需逐步重复确认。

连接生产须有当前任务的明确授权。涉及业务含义时按[业务知识工作流](../knowledge/SKILL.md)检索。导出沿用本人管理员身份及已保存连接的数据库账号权限，不接受密码或密钥。

导出前明确库表、列、过滤范围、时间窗、预计规模和格式。区分提交导出、领取链接和转发给第三方。一次明确授权可覆盖多个写明的步骤，未包含的步骤不主动执行。仅为排障或备份不能擅自生成文件。转发前确认接收对象和持有者访问风险，避免在共享对话中披露未获准分享的链接。

1. 用 `connection_candidates` 或 `connection_list` 核对目标连接、类型和运行代次；必要时用相应连接元信息核对数据库、表和字段。支持 Doris、MySQL、MariaDB、SQL Server、ClickHouse，含账号可查询的视图和 ClickHouse 分布式表。SQL 必须通过平台只读查询校验，数据范围、查询与导出格式须得到用户授权；不要把业务数据、SQL 或链接写进普通日志。
2. 发现 `data_export_create` 并以实际 schema 为准：传 `name`、`connectionId`、最新 `expectedRuntimeGeneration`、`database`、完整 `sql`、`format`（`csv` / `xlsx`）、`confirmed:true`，可选 `csvSafe`；运行代次变化需重新核对。CSV 的公式安全模式会修改公式前缀文本；未明确要求时不启用。基础 CSV 使用 UTF-8 BOM，SQL NULL 写为 `\N`，空字符串写为空字段；原文本以反斜杠开头时额外转义首个反斜杠。读取方需按该约定还原，才能区分 NULL、空字符串和原始 `\N`。事先保存新的 32 位小写十六进制 `attemptId`。受理代表已排队，不代表导出完成。响应未知时用 `operation_attempt_get` 按 `data_export_create` 与原 `attemptId` 查询，证据不足时说明无法确认是否已受理，不自动重发。
3. 用 `data_export_get` 按任务 ID 或 `data_export_list` 分页读取状态、已写行数与失败原因。`queued` / `running` 表示尚未完成；`failed` 表示任务失败，不提供部分文件。`data_export_interrupted` 表示本次导出中断，不能重新提交原查询。远端读取可能仍在运行，按原生读取租约查证。
4. 成功文件在任务完成后保留七天。任务创建人可在管理端用本人会话直接下载有效文件，无需生成分享链接。文件内容不进入 MCP 工具响应。

## 分享和清理

- 只有明确授权交付时，才为 `succeeded` 任务调用 `data_export_link`。传任务 `id`、`confirmed:true` 和预先保存的 32 位小写十六进制 `attemptId`。响应不明用 `operation_attempt_get` 按原工具、尝试号和任务 ID 查证，不自动重新签发。
- 持有链接即可下载。分享前说明到期时间、转发风险和无法单独撤销的限制。测试服使用 HTTP，线上使用 HTTPS。新链接自签发起最长 15 分钟，且不晚于文件到期。以链接返回的 `expiresAt` 为准，任务的 `expiresAt` 仅表示文件期限。旧版已签发链接保留原期限。过期后的新请求和续传将失效，已开始的传输可能继续。文件仍在有效期内时，可按授权再次签发，无需重新导出。
- 失败或中断任务的残留文件和已到期文件，由原 Worker 分批清理。`fileDeleted:true` 表示已确认清理。失败后该字段仍为 false 只能说明清理未确认，不能推断一定有残留。持续未清理时核查任务 ID、Worker 与存储状态，不重跑业务 SQL。文件清理不能证明远端读取已停止。

## 导出上限

当前源读取上限为 1000 万行、原始结果 16 GiB、200 列、单值 1 MiB、单行 4 MiB 和 30 分钟；单文件默认 5 GiB，部署可配置。XLSX 单元格最多 32767 个 UTF-16 单元；超限会报告失败。Excel 大结果会拆分工作表，数值以文本保留精度。

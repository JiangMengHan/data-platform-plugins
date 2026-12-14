---
name: prod-data-platform-data-exports
description: 线上：通过数据开发平台提交 SQL 后台导出、查询导出状态并获取临时下载链接。
---

**当前环境：线上。** 只有用户对当前任务明确要求连接线上时才使用 `prod-data-platform` 对应的 MCP 工具，不混用测试服。环境不明确时先询问。只读授权不含写入。线上删除须先说明目标、影响和恢复限制，取得明确确认。

# 数据导出

多项关联业务操作或单项高风险操作（含线上删除）先按[任务方案与高风险操作确认](../task-planning/SKILL.md)核对影响并取得明确认可。已批准的同一方案无需逐步重复确认。

连接生产须有当前任务的明确授权。涉及业务含义时按[业务知识工作流](../knowledge/SKILL.md)检索。导出沿用本人管理员身份及已保存连接的数据库账号权限，不接受密码或密钥。

导出前明确库表、列、过滤范围、时间窗、预计规模和格式。区分提交导出、领取链接和转发给第三方。一次明确授权可覆盖多个写明的步骤，未包含的步骤不主动执行。仅为排障或备份不能擅自生成文件。转发前确认接收对象和持有者访问风险，避免在共享对话中披露未获准分享的链接。

1. 用 `connection_candidates` 或 `connection_list` 核对目标连接、类型和运行代次；必要时用相应连接元信息核对数据库、表和字段。支持 Doris、MySQL、MariaDB、SQL Server、ClickHouse，含账号可查询的视图和 ClickHouse 分布式表。SQL 必须通过平台只读查询校验，数据范围、查询与导出格式须得到用户授权；不要把业务数据、SQL 或链接写进普通日志。
2. 发现 `data_export_create` 并以实际 schema 为准：传 `name`、`connectionId`、最新 `expectedRuntimeGeneration`、`database`、完整 `sql`、`format`（`csv` / `xlsx`）、`confirmed:true`，可选 `csvSafe`；运行代次变化需重新核对。CSV 的公式安全模式会修改公式前缀文本；未明确要求时不启用。基础 CSV 使用 UTF-8 BOM，SQL NULL 写为 `\N`，空字符串写为空字段；原文本以反斜杠开头时额外转义首个反斜杠。读取方需按该约定还原，才能区分 NULL、空字符串和原始 `\N`。事先保存新的 32 位小写十六进制 `attemptId`。受理代表已排队，不代表导出完成。响应未知时用 `operation_attempt_get` 按 `data_export_create` 与原 `attemptId` 查询，查不到或结果不确定继续待核对，不自动重发。
3. 用 `data_export_get` 按任务 ID 或 `data_export_list` 分页读取状态、已写行数与失败原因。`queued` / `running` 表示尚未完成；`failed` 表示任务失败，不提供部分文件。失败后不要自动重跑。执行异常可能无法证明远端查询已经停止，按平台原租约证据处理。
4. 完成为 `succeeded` 后，获用户授权再调用 `data_export_link`（`id`、`confirmed:true`）取得链接及到期时间，测试服使用 HTTP，线上使用 HTTPS。任何持有链接的人均可下载，发给用户前告知其访问方式；文件与链接在成功后七天到期并自动清理。下载内容不进入 MCP 工具响应。当前源读取上限为 1000 万行、原始结果 16 GiB、200 列、单值 1 MiB、单行 4 MiB 和 30 分钟；单文件默认 5 GiB，部署可配置。XLSX 单元格最多 32767 个 UTF-16 单元；超限会报告失败。Excel 大结果会拆分工作表，数值以文本保留精度。

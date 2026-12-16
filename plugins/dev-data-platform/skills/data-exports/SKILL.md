---
name: dev-data-platform-data-exports
description: 测试服：通过数据开发平台提交 SQL 后台导出、查询导出状态并获取临时下载链接。
---

**当前环境：测试服。** 只使用 `dev-data-platform` 对应的 MCP 工具，不混用线上插件。日常任务未指定环境时默认测试服。删除、覆盖等操作的环境不明确时先澄清，不能默认执行。

# 数据导出

查找工具、确认要求或必填参数时，按需查[本模块工具表](references/tools.md)。

`data_export_create` 接收最终 SQL，没有绑定参数数组。先在相同库验证最终投影、顺序和边界。用户需要带脚本、维表或合计的 FINAL 时，先确认能否等价表达为受控 SQL，不能直接改用源查询冒充。

多项关联业务操作或单项高风险操作（含线上删除）先按[任务方案与高风险操作确认](../task-planning/SKILL.md)核对影响并取得明确认可。已批准的同一方案无需逐步重复确认。

连接生产须有当前任务的明确授权。涉及业务含义时按[业务知识工作流](../knowledge/SKILL.md)检索。导出沿用本人管理员身份及已保存连接的数据库账号权限，不接受密码或密钥。

导出前明确库表、列、过滤范围、时间窗、预计规模和格式。区分提交导出、领取链接和转发给第三方。一次明确授权可覆盖多个写明的步骤，未包含的步骤不主动执行。仅为排障或备份不能擅自生成文件。转发前确认接收对象和持有者访问风险，避免在共享对话中披露未获准分享的链接。

1. 用 `connection_candidates` 或 `connection_list` 核对目标连接、类型和运行代次；必要时用相应连接元信息核对数据库、表和字段。支持 Doris、MySQL、MariaDB、SQL Server、ClickHouse，含账号可查询的视图和 ClickHouse 分布式表。SQL 必须通过平台只读查询校验，数据范围、查询与导出格式须得到用户授权；不要把业务数据、SQL 或链接写进普通日志。
2. 发现 `data_export_create` 并以实际 schema 为准：传 `name`、`connectionId`、最新 `expectedRuntimeGeneration`、`database`、完整 `sql`、`format`（`csv` / `xlsx`）、`confirmed:true`，可选 `csvSafe`；运行代次变化需重新核对。CSV 的公式安全模式会修改公式前缀文本；未明确要求时不启用。基础 CSV 使用 UTF-8 BOM，SQL NULL 写为 `\N`，空字符串写为空字段；原文本以反斜杠开头时额外转义首个反斜杠。读取方需按该约定还原，才能区分 NULL、空字符串和原始 `\N`。事先保存新的 32 位小写十六进制 `attemptId`。受理代表已排队，不代表导出完成。响应未知时用 `operation_attempt_get` 按 `data_export_create` 与原 `attemptId` 查询，查不到或结果不确定继续待核对，不自动重发。
3. 用 `data_export_get` 按任务 ID 或 `data_export_list` 分页读取状态、已写行数与失败原因。`queued` / `running` 表示尚未完成；`failed` 表示任务失败，不提供部分文件。失败后不要自动重跑。执行异常可能无法证明远端查询已经停止，按平台原租约证据处理。
4. 完成为 `succeeded` 后，获用户授权再调用 `data_export_link`（`id`、`confirmed:true`）取得链接及到期时间，测试服使用 HTTP，线上使用 HTTPS。任何持有链接的人均可下载，发给用户前告知其访问方式；文件与链接在成功后七天到期并自动清理。下载内容不进入 MCP 工具响应。文件到期和下载失效不证明磁盘残留已清理。服务异常中断时由运维核实原任务文件和存储占用，不通过重跑业务查询处理残留。当前源读取上限为 1000 万行、原始结果 16 GiB、200 列、单值 1 MiB、单行 4 MiB 和 30 分钟；单文件默认 5 GiB，部署可配置。XLSX 单元格最多 32767 个 UTF-16 单元；超限会报告失败。Excel 大结果会拆分工作表，数值以文本保留精度。

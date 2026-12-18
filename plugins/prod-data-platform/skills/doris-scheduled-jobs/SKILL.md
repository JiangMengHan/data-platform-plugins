---
name: prod-data-platform-doris-scheduled-jobs
description: 线上：由主 Doris 按自身时区执行一次或周期性 INSERT SELECT 时管理原生 Job 与 Task。跨连接搬运原始行用平台定时任务。
---

**当前环境：线上。** 只有用户对当前任务明确要求连接线上时才使用 `prod-data-platform` 对应的 MCP 工具，不混用测试服。环境不明确时先询问。只读授权不含写入。线上删除须先说明目标、影响和恢复限制，取得明确确认。

# Doris 原生定时作业

先确认数据都能由主 Doris 的单条受支持 INSERT SELECT 处理，按[两表对照](../development-standards/references/table-mapping.md)核对列序、写入模型和重跑影响，再核对 Doris 时区。需要平台按多个独立连接读取时选[平台定时任务](../scheduled-tasks/SKILL.md)。

查找工具、确认要求或必填参数时，按需查[本模块工具表](references/tools.md)。

作业和 Task 列表每页最多 100 条，页号最多 1000。仅 RUNNING 可暂停，PAUSED 可恢复，RUNNING、PAUSED、FINISHED 可删除，只有运行中 Task 可取消。核实名称、原 ID 和状态，状态漂移后重读，分别检查 Job 和本次 Task。

多项关联业务操作或单项高风险操作（含线上删除）先按[任务方案与高风险操作确认](../task-planning/SKILL.md)核对影响并取得明确认可。已批准的同一方案无需逐步重复确认。

规划、新建或改造数据开发作业时，先读取[多项目数据开发规范](../development-standards/SKILL.md)。已有作业和库表不因规范不符而重建或改名。

涉及业务数据或资源用途时，按[业务知识工作流](../knowledge/SKILL.md)优先检索，并按该技能主动记录符合条件的长期业务逻辑。

本技能管理 Doris 自己调度的 INSERT Job，区别于 Routine Load、Streaming Job、物化视图刷新及平台轻量调度。创建或评估时间规则时先读[官方语法、参数与平台限制](references/scheduled-job-reference.md)。普通定时 Job 没有修改或删除重建接口；不要把两个独立操作说成原子修改。

`CREATE JOB` 和内部 `INSERT` 的字符串、反引号标识符均不能含反斜杠。遇到该限制时按 [Doris SQL 字段原因码](../doris-tables/references/sql-workflow.md)解释创建前的审查结果，不要误报为定时任务运行失败。

1. 用 `connection_primary_doris_get` 核对主连接 ID、运行代次、主设置修订，以及连接未限定数据库；定时 Job 是集群级资源，选择数据库不构成隔离。用 `doris_scheduled_job_context` 获取时区；会话时区为 `SYSTEM`、空值或不可安全引用时工具会拒绝，须报告无法可靠确认并由获授权管理员处理，不能猜测时区或拿 `system_time_zone` 冒充。按需借现有 Doris SQL Query 只读核实可访问的源、目标表和字段。
2. `doris_scheduled_job_list` 用连接上下文、筛选与分页查看现存作业；`doris_scheduled_job_get` 按 Job ID 和名称核对，`doris_scheduled_job_tasks` 查看 Doris 当前保留的任务。ID 使用字符串。作业状态、一次 Task 状态和数据可见性是不同事实；历史会清理，查询不到不等于从未执行。
3. 根据用户授权与业务口径编写完整 `CREATE JOB ... ON SCHEDULE ... DO INSERT INTO ... SELECT ...`，明确目标、时间及时区、数据范围、重复写入影响和跳过周期的可能性。`doris_scheduled_job_create` 传同一完整 SQL、默认数据库、上下文、`expectedTimeZone`、唯一 `attemptId` 和 `confirmed:true`；不传表单参数让后端拼 SQL。服务端只接受可证明安全的语法与范围，见参考文档。
4. `doris_scheduled_job_pause`、`doris_scheduled_job_resume`、`doris_scheduled_job_drop` 传当前 Job ID、名称、上下文、唯一 `attemptId` 和 `confirmed:true`；删除还要传完全相同的 `confirmationName`。`doris_scheduled_job_task_cancel` 另传运行中的 `taskId`。暂停会中断运行任务。删除停止并移除作业，不能恢复，已写数据不会因此回滚。取消 Task 不暂停后续周期。删除前说明上述差异并取得明确选择。核对 Job ID 和名称后，Doris 最终仍按名称执行，外部并发重建同名作业的风险无法完全消除。
5. 每次新写操作生成一个全新的 32 位小写十六进制随机 `attemptId` 并在调用前记住。不得复用本人其他 Doris SQL 或 Routine Load 命令的编号。成功响应的 `operationId` 可由 `doris_operation_get` 查询；响应丢失时用 `doris_scheduled_job_attempt_get` 按 `connectionId`、原 `attemptId` 和完整审计动作（`connection.doris_job.create`、`connection.doris_job.pause`、`connection.doris_job.resume`、`connection.doris_job.drop` 或 `connection.doris_job.cancel`）查询。结果未知、记录缺失或任务已清理时不能自动重发；作业存在或消失本身不能证明原请求的结果。

仅管理员可用，平台权限和 Doris 权限分别生效。不要在 SQL、备注、日志或聊天里放密码和密钥；`query()`/`CALL` 等透传及无法审查的对象与函数被拒。不要尝试绕过数据库、SQL 或操作边界。

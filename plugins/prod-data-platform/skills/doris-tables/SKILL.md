---
name: prod-data-platform-doris-tables
description: 线上：核对 Doris 表结构、模型、分区、分桶和 JDBC Catalog，建改表、补注释、核对 DDL 回执与异步作业。插件不支持改列类型、长度等变更时，生成完整 SQL 供用户手动执行。
---

**当前环境：线上。** 只有用户对当前任务明确要求连接线上时才使用 `prod-data-platform` 对应的 MCP 工具，不混用测试服。环境不明确时先询问。只读授权不含写入。线上删除须先说明目标、影响和恢复限制，取得明确确认。

# Doris 库表与 JDBC Catalog

涉及字段来源、加工规则、条件依赖或版本绑定时，将[数据血缘](../lineage/SKILL.md)纳入开发和验收。变更生效后主动查重、创建或更新并双向复查，无需用户另行提醒。

用于同步建表时，先按[来源与目标对照](../development-standards/references/table-mapping.md)得到完整字段、键、顺序及更新语义，建表后回读。已有表先说明不兼容处，不自动改表或删表重建。

拟写或排查 SQL 前读[逐类放行条件、拒绝示例和回执](references/allowlist.md)。查询函数按[方言及入口](../apis/references/sql-functions.md)核对，注释修改一次只传一个子句。

查找工具、确认要求或必填参数时，按需查[本模块工具表](references/tools.md)。

多项关联业务操作或单项高风险操作（含线上删除）先按[任务方案与高风险操作确认](../task-planning/SKILL.md)核对影响并取得明确认可。已批准的同一方案无需逐步重复确认。

规划、新建或改造 Doris 数据库、表或新增业务数据逻辑时，先读取[多项目数据开发规范](../development-standards/SKILL.md)。已有库表不因规范不符而改名或迁移。

涉及数据库、表或字段的业务含义时，按[业务知识工作流](../knowledge/SKILL.md)优先检索，并按该技能主动记录符合条件的长期业务逻辑。

先确定实际连接、数据库、现有结构和业务需求，由 AI 编写完整 Doris SQL。查询用 `doris_sql_query`。管理员权限和数据库权限分别生效，禁止自行切换身份绕过 403。

**插件无法提交的变更**（如修改字段类型、长度或精度、删除列）按[手动执行 SQL](../connections/references/sql-console.md#手动执行-sql)主动给出完整语句，说明限制、影响和验证方法，提示用户手动执行。参考[字段扩容示例](references/sql-workflow.md#字段扩容示例)。已知不支持时不要试发或改走工作台。已受理或结果未知时只核对原操作，不建议手动重跑。

**插件支持的变更**先展示完整 SQL，用户确认后才调用 `doris_sql_execute`。覆盖写入、UPDATE、MERGE、改名、分区或保留策略、ALTER VIEW / DATABASE / CATALOG / ROUTINE LOAD 等先说明目标、已有数据和下游影响。仅在本人明确确认该影响后同时传 `confirmed:true` 与 `impactConfirmed:true`。单独纯注释、普通加列及已获准的追加 INSERT 依当前工具确认要求执行。确认不能放行未支持的语法。

生成 SQL 前先检查实际文本。`doris_sql_query` 和 `doris_sql_execute` 拒绝字符串及反引号标识符中的任何反斜杠，包括字面量 `\n` 和双写的反斜杠。这是平台为避免 SQL 模式差异设置的限制。遇到拒绝时按[字段原因码与转义说明](references/sql-workflow.md)核对，不能仅凭审查失败判断平台故障或 Doris 不支持换行。

原样写入含换行、引号或反斜杠的业务文本时，优先评估 [JSON Stream Load](../doris-imports/SKILL.md)。保留原值，变更写入方式须确认目标、映射和影响。不要删改字符、改用 SQL 工作台绕过审查或自动重发。

## 先确定写入方式

建表前按[定时任务选型](../development-standards/SKILL.md#定时任务选型)核实下游如何写入。若由平台定时导入，先用[导入兼容性检查](../scheduled-tasks/references/import-checks.md)核对拟建表的模型、键、顺序列、字段范围和全部来源。获准建表后再检查实际目标。若由库内 SQL 或其他导入机制写入，按对应机制核对限制。

## 分区与分桶选择

先结合查询条件、数据量与增长、保留和回填需求、BE/磁盘及副本资源，说明下列选择及依据；不要机械套用固定日分区或桶数。

- **分区**：小表或无需按范围管理的数据可不显式分区；否则按常用查询和生命周期选择日期或业务枚举及合适粒度。自动分区按写入数据创建，动态分区按时间维护且可能清理历史数据。Unique Key 的分区列须属于唯一键，不能为分区方便擅自改变去重语义。
- **分桶方式**：HASH 选择分布均匀、常用于等值筛选的列；Unique/Aggregate 的桶列须属于 Key。RANDOM 无桶键裁剪，仅适用于 Duplicate Key，可用于缺少合适 HASH 列或数据倾斜的场景。
- **桶数**：以单分区、单副本的压缩数据量（不含索引）除以目标 Tablet 大小向上取整，再结合 BE/磁盘、并发及增长调整；冲突时优先考虑 Tablet 大小。官方经验值为每 Tablet 约 1–20 GB，Unique Key 不超过 10 GB；小表无需机械凑数。基础 Tablet 数为各分区桶数之和，副本另计。
- **自动分桶**：`BUCKETS AUTO` 的结果受版本和 FE 配置影响，不能假定固定桶数；官方 4.0.8 / 4.1.4 起默认最小桶数由 1 调为 3，测试环境 4.0.8-rc02 不等同正式版。已有分区不会因此自动重分桶；适用条件和估算示例见[分区与分桶参考](references/partition-and-buckets.md)。

## 工作顺序

1. 查询 `connection_primary_doris_get` 获取主连接的 `connection.id`、`connection.runtimeGeneration` 和主设置 `revision`；用户明确指定其他 Doris 时，使用 `connection_get({"id":"..."})` 核对类型、启用及可用状态。页面使用主连接；工具也能使用已授权的其他 Doris。不要通过名称猜测连接或重新定向旧操作。
2. 调用 `doris_sql_query`，带 `connectionId`、`expectedRuntimeGeneration`、`namespace` 和完整 `sql`；绑定主 Doris 时加 `primaryRevision`。先用 `SHOW CATALOGS`、`SHOW DATABASES FROM \`internal\``、`SHOW FULL TABLES FROM \`库\``、`DESCRIBE \`库\`.\`表\``、`SHOW PARTITIONS FROM \`库\`.\`表\``、`SHOW CREATE TABLE \`库\`.\`表\`` 了解现状。结果是有界完整结果，超限或失败不等于空。DDL 为保护敏感信息仅返回能证明安全的内部数据库、表或视图定义；不能读取时报告限制，不绕行读取 Catalog 密码。
3. 确认数据含义、字段、业务主键与更新顺序、数据量和查询、时间字段/时区、保留期、分区和分桶预期、写入方式及可用副本资源。信息不足时明确询问，不凭字段名臆造口径。选择字段、模型、分区、分桶和属性时分别读下列参考：
   - [字段类型、模型和聚合](references/models-and-types.md)
   - [分区、生命周期和分桶](references/partition-and-buckets.md)：先比较手工、自动和动态分区；明确历史回填、清理风险、分桶与版本/平台边界。
   - [JDBC Catalog 和受保护密码](references/jdbc-catalog.md)
   - [完整 SQL 示例与版本差异](references/examples-and-versions.md)
   - [工具、确认与结果恢复](references/sql-workflow.md)
4. 向用户展示**完整、未经截断的 SQL**、连接及 Catalog/库、关键业务假设和影响。仅当插件支持且用户确认由插件执行最终版本时，生成并保存新的 32 位小写十六进制 `attemptId`，用 `doris_sql_execute` 提交完全相同的文本、该编号和 `confirmed:true`。有密码时只展示受保护的占位文本并按 JDBC 参考申请单次 `inputRef`，不要让用户在聊天提供密码。变更 SQL、目标、主设置、连接代次或上下文须重新确认并重新申请敏感输入。
5. 结果为 `succeeded` 表示该同步命令获确认；`accepted` 仅表示提交已受理，异步进展按[原作业核实](references/sql-workflow.md#异步回执核对)。保留 `operationId`，用 `doris_operation_get` 核对原操作；丢失响应时用 `doris_sql_attempt_get` 传原连接和 `attemptId` 获取本人审计证据。无记录或证据不明确仍为未知。编号不提供自动重放许可，不要自动重发，也不能仅凭目标对象存在推断本次操作成功。

## 能力边界

新 Doris SQL 工具拒绝 `DROP`、`DELETE`、`TRUNCATE`，包括 `ALTER ... DROP` 和可识别的嵌套删除；删除库、表、Catalog、分区和清空表由用户在管理页面自行确认。**不要尝试通过 CALL、外部 JDBC 透传、改写语句或其他工具绕过。** 现有数据接口的合法 DELETE 是另一项既有能力，不代表本工具开放删除。

变更分区或保留策略前，对照已有分区和新规则，说明预计清理的时间范围、现有数据及未来分区所受影响。无法确定清理边界时暂停需要删除或覆盖数据的步骤。副本不能替代恢复方案。

动态分区、生命周期、`INSERT OVERWRITE` 或表替换可能清理历史数据或覆盖原数据；先解释具体影响并取得本次明确授权。业务上允许不等于工具已支持：当前 Doris SQL 守卫不接受表替换，不能通过其他工具绕过。对受支持的操作按实际能力执行，不把“过滤直接删除”描述为无数据丢失风险。

当前实现只开放能可靠识别目标和连接范围的Catalog 创建/修改、库创建/修改、表及视图创建、已识别为同步的表修改、Catalog/库/表刷新及部分 INSERT/UPDATE/MERGE。普通内部表加列、添加或构建索引可单独提交，返回 `phase=accepted` 后还要核对结构与作业。没有唯一原生作业证据时不得报告执行完成或自动重提。未识别语法、JDBC 透传和不确定 SQL 模式也会拒绝，不能据此认定其他 Doris 语法均不可用。外部 Catalog 类型除 JDBC 外没有专项适配承诺。数据库权限、连接范围和 Doris 自身能力仍决定最终结果。目标基线为 Doris 4.1；共享测试为 4.0.8-rc02，不能把后者通过等同于全部 4.1 功能验证。

单独的表注释和列注释修改按[同步命令回执](references/sql-workflow.md)处理，仍须核对完整 SQL、目标和确认范围。

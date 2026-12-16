# Doris 管理 SQL 的放行条件

适用于 `doris_sql_query` 和 `doris_sql_execute`。这里说明平台服务端的识别条件。Doris 自身能执行的 SQL 可能被平台拒绝，平台识别语句也不证明引擎、账号、版本、负载和回执都满足要求。遇到差异先按实际服务版本、工具签名和响应判断，禁止借用其他入口绕过限制。

## 1. 所有语句先过的检查

1. 核对连接启用状态和 `expectedRuntimeGeneration`。通过主 Doris 操作同时绑定 `primaryRevision`。明确实际 Catalog、数据库、对象。未指定 Catalog 默认 internal，未限定表要有数据库上下文。限定库连接仍限定该库，管理查询可对未固定库连接的每个合法对象分别检查。账号、系统库和平台元数据库限制仍生效。
2. 按 JSON 解码后的原文解析一条语句。UTF-8，禁止 NUL，最多 64 KiB、8192 个词法单元及 64 层括号或方括号，至多一个末尾分号。字符串和反引号标识符内不接受反斜杠。拒绝执行型或嵌套注释。输入中的真实换行与反斜杠加 n 不同。[两种字段错误](sql-workflow.md)有独立原因码。
3. 语法树按根语句、目标、来源、属性、子句判断。管理 SQL 不接受 DROP、DELETE、TRUNCATE 等删除操作，包括嵌套删除；不接受存储过程调用、ALTER TABLE EXECUTE、外部透传或表函数。函数 `TRUNCATE(数值, 位数)` 与删表数据的 TRUNCATE 语句分别判断。
4. 同一执行会话校验 SQL 模式。已识别的模式项为留空、`PIPES_AS_CONCAT`、`NO_BACKSLASH_ESCAPES`、`ONLY_FULL_GROUP_BY`，其他组合中的未知项会阻断。不要擅自调整会话配置。
5. 工具无任意 SQL 试运行参数。元数据查询也有权限、结果过滤和预算。需要变更时先给出完整 SQL、影响及恢复方案，获准后执行。写入结果未知时仅按原操作核对。

## 2. 查询入口

| 场景 | 识别的语句或形式 | 附加条件 |
|---|---|---|
| 数据 | `SELECT`、`EXPLAIN SELECT` | 还需通过受控查询解析，禁止未绑定占位符。每个实际来源按 Catalog、库、表核对为基础表。CTE 别名与真实表分别解析。 |
| 目录和对象 | `SHOW CATALOGS`、`SHOW DATABASES`、`SHOW [FULL] TABLES`、`SHOW COLUMNS`、`SHOW INDEX`、`DESC` / `DESCRIBE`、`SHOW PARTITIONS` | 目录、库和对象分别核对。能列出对象不代表有权读取内容。 |
| 安全定义 | `SHOW CREATE DATABASE`、`SHOW CREATE TABLE`、`SHOW CREATE VIEW` | 返回前再次解析定义。原生内部 OLAP 表需符合可展示属性范围，视图需来源可核对，不能把拒绝回显当作表不存在。 |
| 表和任务 | `SHOW TABLE STATUS`、`SHOW DYNAMIC PARTITION TABLES`、`SHOW DATA`、`SHOW TABLETS FROM 表`、`SHOW TABLE STATS 表`、`SHOW COLUMN STATS 表` | 仅内部 Catalog。TABLE STATUS 支持 LIKE，拒绝 WHERE。DATA 不接受 ALL 或属性。表统计需表名，不能只填数字 ID。 |
| 作业 | `SHOW LOAD`、`SHOW [ALL] ROUTINE LOAD`、`SHOW ROUTINE LOAD TASK`、`SHOW ALTER TABLE`、`SHOW BUILD INDEX` | 仅内部 Catalog，按库限定。SHOW LOAD 不含 SHOW STREAM LOAD。最新作业行不能作为当前命令的成功证据。 |
| 集群和连接 | `SHOW FRONTENDS`、`SHOW BACKENDS`、`SHOW [FULL] PROCESSLIST` | 不指定 FE 名称，服务端筛选返回列或行；完整原始错误和 SQL 不保证可见。 |
| 环境 | `SHOW DATA TYPES`、`SHOW CHARSET`、`SHOW COLLATION`、`SHOW ENGINES`、`SHOW VARIABLES LIKE 'query_timeout'` | 只支持[已登记的变量](../../apis/references/sql-functions.md)。全量变量、任意通配符和 `@@变量` 不开放。 |

未登记的 SHOW、`SHOW GRANTS`、`SHOW CREATE CATALOG`、`SHOW PROC`、`SHOW CONFIG`、`SHOW LOAD WARNINGS ON URL` 不走这个入口。元数据条件不能夹带子查询或变量。`doris_sql_query` 的 `maxRows`、`maxBytes` 可下调。默认及上限为 20000 行、8 MiB，另限 200 列、单字段 1 MiB、100 万单元格、30 秒及连接更短超时。不能用分页拼接冒充完整结果。其他场景见[入口选择](../../apis/references/sql-paths.md)。

### 先核对函数，再核对用法

- [函数清单](../../apis/references/sql-functions.md)依版本查看。v4 普通与管理查询支持 `DATE_TRUNC`、`JSON_EXTRACT`、简式 `GROUP_CONCAT` 和内联窗口 `QUALIFY` 等。旧版普通查询继续受原守卫约束。`VERSION()` 等会话内建仅管理查询可用。管理 SQL 仍须经过 Doris AST 和来源核对，不能照搬 MySQL 的时间精度语法。
- CAST 单独处理。可识别 DATE、DATEV2、DATETIME、DATETIMEV2、TINYINT、SMALLINT、INT、INTEGER、BIGINT、LARGEINT、FLOAT、DOUBLE、BOOLEAN、BOOL、STRING、CHAR、VARCHAR 和合法 DECIMAL(p,s)。DATETIME 系列精度 0 至 6，CHAR、VARCHAR 可选长度经语法检查为 1 至 65535。导入目标另有更窄类型和长度条件。
- 不能在这里用成功的 `SELECT` 证明写命令、API、定时导入或 Job 可接受同一表达式。跨库管理查询仍逐个验证对象；SQL_QUERY 的库范围另行限制。

## 3. 命令入口

| 模式 | 平台可识别范围 | 停止条件 |
|---|---|---|
| Catalog | CREATE、ALTER 属性、注释、改名、REFRESH | 不修改内置 Catalog；固定库连接不能管理全局 Catalog。秘密使用[受保护的 JDBC 输入](jdbc-catalog.md)。 |
| 数据库 | CREATE、ALTER 属性、配额、改名、REFRESH | 核对来源和更名后的目标，禁止超出连接范围。 |
| 表、视图 | CREATE TABLE、LIKE、可解析来源的 CTAS、CREATE / ALTER VIEW、REFRESH TABLE | 来源、目标及敏感属性须可验证。禁止依赖透传函数或不明目标。 |
| 同步表修改 | 表属性 SET，ADD / MODIFY PARTITION，表、列、Rollup、分区的 RENAME | 只识别已登记的子句。动态分区、保留期、重命名可能影响数据或下游，需要检查影响。 |
| 仅注释 | `ALTER TABLE db.t MODIFY COMMENT '说明'` 或 `ALTER TABLE db.t MODIFY COLUMN id COMMENT '说明'` | 支持该能力的服务每次一个独立子句。一次改两列注释、带类型、改列定义、混合其他 ALTER 都不能按纯注释放行。 |
| 异步受理 | 内部基础表普通 ADD COLUMN，可一次加多列。单独 ADD INDEX、CREATE INDEX、BUILD INDEX | 只确认提交。核对 `phase=accepted` 与 `verification.queries`。加列不带 KEY、聚合、生成列、自增、ROLLUP 或额外属性。禁止将不同种类的操作混写。 |
| 不可直接提交的变更 | 带定义的 MODIFY COLUMN、ADD ROLLUP、未明确范围的异步 ALTER 等 | 已知不支持时直接[生成手动执行的 SQL](sql-workflow.md#字段扩容示例)。若已调用，核对 `invalid_input` 下 `sql` 字段的 `doris_async_change_unsupported` 和 `effect=not_applied`。 |
| 数据写入 | 可审查目标和来源的 INSERT、UPDATE、MERGE 子集 | `INSERT OVERWRITE` 可能覆盖旧数据。先核实范围、备份和恢复。识别为 INSERT 不能证明只追加。 |
| Routine Load | 管理 SQL 创建或修改 Kafka 来源，暂停、恢复、停止用专用 checked 工具 | 核实准确作业 ID、状态、敏感槽位和动态表范围，详见[导入](../../doris-imports/SKILL.md)。 |
| 定时 Job | `doris_scheduled_job_create` 专用入口 | 通用执行工具不接受 CREATE JOB。只接受受限 SCHEDULE 与 INSERT INTO SELECT，见[Job](../../doris-scheduled-jobs/SKILL.md)。 |

检查内部表 `SHOW CREATE TABLE` 的属性名时，查[回显属性清单](../../apis/references/sql-functions.md)。不要据此判断能否提交含这些属性的 DDL。导入预检与执行单独提取原生表模型、键、顺序映射及指纹，检查 DESCRIBE 的键与前后结构。非关键未登记属性可不展示。未知顺序映射、隐藏序列、模型不明或前后不一致时停止，不猜测目标可写性。

## 4. 回执及排查

- `doris_sql_execute` 对覆盖、UPDATE、MERGE 及有影响的 ALTER 要求 `confirmed:true` 和 `impactConfirmed:true`。只有用户已核对实际影响才传，不能删除保护字段或改入口绕过。
- 对异步变更，`doris_sql_attempt_get` 的 `status=succeeded` 与 `phase=accepted` 同时出现表示提交已受理。调用 `doris_operation_get` 读取原操作，按[异步回执核对](sql-workflow.md)继续检查。

- `invalid_input` 配合 `effect=not_applied` 才表示本次明确未生效。语法审查与异步变更限制可能发生在命令建档前，拿到 `operationId` 仍可能在 `doris_operation_get` 查不到领域命令。保留原响应，必要时用 `operation_log_get` 查操作日志。不能用“查不到”反推未执行。
- 事先保存 `attemptId`。丢响应使用原连接及 `doris_sql_attempt_get`。历史 `accepted` 只说明受理。`doris_operation_inspect` 可能修复原审计，需要核对授权；不能把它当普通状态查询。Doris 的通用 1105 不能单靠编号判定权限、语法或未生效。
- 核对注释时先看本次同步回执，再读取安全 DDL 或字段元数据核实文本。创建成功而后续读取失败应分别报告。看到目标已存在不证明是本次创建。

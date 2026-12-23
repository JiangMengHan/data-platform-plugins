# 完整 SQL 的查询、确认和恢复

先用 `connection_primary_doris_get({})` 获取 `connection.id`、`connection.runtimeGeneration` 和 `revision`，或使用 `connection_get({"id":"..."})` 核对用户指定的非主 Doris。连接必须是启用、可用的 Doris；绑定主设置时每次提供当次观察到的 `primaryRevision`。

**判断反斜杠与换行时，以工具参数经 JSON 解码后的 `sql` 文本为准。** JSON 中的 `"\n"` 解码为一个实际换行（LF），`"\\n"` 解码为反斜杠和字母 n 两个字符。前者本身不会触发这条规则，后者放入 SQL 字符串会被拒绝。双写反斜杠仍会被拒绝，`WHERE 1=0` 也要审查整条 SQL。

当 `code=invalid_input` 时，查看 `fieldErrors` 中 `field=sql` 的 `code`。

- `doris_sql_string_backslash` 表示平台在 SQL 字符串中发现反斜杠。向用户解释不同 SQL 模式可能对转义有不同解释。若要原样导入数据，可提议使用 [JSON Stream Load](../../doris-imports/SKILL.md)，不得静默改动原文或切换写入方式。
- `doris_sql_identifier_backslash` 表示反引号标识符含反斜杠。核对实际库名、表名或字段名，不能通过改动数据内容解决。
- 旧服务或其他校验失败可能没有字段原因码。通用 `invalid_input` 无法单独确认原因。写入效果以 `effect` 和原操作证据为准，结果未知时先核对，不能改用导入补写。

查询示例：

```json
{"connectionId":"<connectionId>","expectedRuntimeGeneration":2,"primaryRevision":3,"namespace":{"catalog":"internal","database":"analytics"},"sql":"SHOW FULL TABLES FROM `analytics`"}
```

将对象浏览、`DESCRIBE`、`SHOW PARTITIONS`、受保护的 `SHOW CREATE TABLE` 和经审查的 SELECT 交给 `doris_sql_query`。Query 不产生平台操作审计；结果有行数、字节和类型上限，超过则明确失败。外部对象 DDL 或不能证明不含秘密的属性可能无法查看；SELECT 和 EXPLAIN 可引用连接范围内的视图，权限由数据库判定。查看视图定义、统计和写入命令仍按各自规则核对。精确整数和小数返回文本，不能转成 JavaScript Number 再输出。

支持的管理元数据还包括：`SHOW DYNAMIC PARTITION TABLES [FROM db]`、`SHOW DATA [FROM db.table]`、`SHOW TABLETS FROM db.table`、`SHOW INDEX FROM db.table`、`SHOW TABLE STATS db.table`、`SHOW COLUMN STATS db.table`、`SHOW CREATE VIEW db.view`、`SHOW LOAD FROM db`、`SHOW [ALL] ROUTINE LOAD`、`SHOW ROUTINE LOAD TASK`、`SHOW [FULL] PROCESSLIST`、`SHOW DATA TYPES`、`SHOW CHARSET`、`SHOW COLLATION` 和 `SHOW ENGINES`。具体 SQL 与结果字段以目标 Doris 版本为准，表级语句应提供准确库表；未显式给出数据库的 `SHOW DATA` 等库级语句须在 `namespace.database` 选择库。数据量、动态分区、Tablet、统计和导入作业查询目前限内部 Catalog；表/列统计包含数据分布，只允许经核验的基础表，不能借视图隐藏跨库来源。

结果会移除未经审查的列：如 Tablet 的本机路径/诊断 URL、动态分区调度错误、LOAD 的错误/详情/URL、Routine Load 的连接属性、进度 JSON 及原始错误、PROCESSLIST 的 SQL 原文。PROCESSLIST 还会排除没有可判定数据库、受保护数据库及连接限定范围之外的行，仅代表当前 FE 的受控结果。需要经过结构化过滤的 Routine Load 进度、计数或暂停原因时使用 `doris_routine_load_list` / `doris_routine_load_tasks`；未返回字段是不可用，不当作零。参考 Doris 官方 [动态分区](https://doris.apache.org/docs/4.x/sql-manual/sql-statements/table-and-view/table/SHOW-DYNAMIC-PARTITION-TABLES/)、[SHOW DATA](https://doris.apache.org/docs/4.x/sql-manual/sql-statements/table-and-view/data-and-status-management/SHOW-DATA/)、[SHOW TABLET](https://doris.apache.org/docs/4.x/sql-manual/sql-statements/table-and-view/data-and-status-management/SHOW-TABLET/) 和 [SHOW INDEX](https://doris.apache.org/docs/4.x/sql-manual/sql-statements/table-and-view/index/SHOW-INDEX/)。

`SHOW VARIABLES LIKE 'version_comment'` 和 `time_zone`、`system_time_zone`、`sql_mode`、字符集/排序规则及 `query_timeout` 等已审查的固定变量名可查询；通配符、未审查变量和不带限定的全量变量仍不开放。SQL LIKE 中 `_` 本身是通配符：平台会核对每个返回变量名，若出现其他匹配项则整个查询失败，不能将失败当作空值。`DATE_TRUNC`、常用 JSON 提取、`ARRAY_CONTAINS`、`ARRAY_SIZE` / `SIZE` / `CARDINALITY`、`APPROX_COUNT_DISTINCT` 及部分 Bitmap/HLL 内置函数已接入 Doris 管理 SELECT；v4 的普通查询也可使用已登记的纯数据内建，旧版发布语法保持原约束，函数类型和版本以目标引擎为准。共享 4.0.8-rc02 验证数组大小时 `ARRAY_LENGTH` 未得到成功结果，可按目标版本使用[官方 ARRAY_SIZE](https://doris.apache.org/docs/4.x/sql-manual/sql-functions/scalar-functions/array-functions/array-size/) 及其支持的别名。CTE 的实际来源按物理表检查，视图展开或外部表函数仍不能未经验证地绕过连接范围。

升级到支持此能力的服务端后，管理员可用 `SHOW FRONTENDS` 和 `SHOW BACKENDS` 查看节点的安全字段；返回列使用平台节点概览的白名单，错误文本、状态详情及未审查的新列不返回，缺少必需的节点标识列时明确失败。具体权限和字段由 Doris 版本决定，参见 Doris 官方 [SHOW FRONTENDS](https://doris.apache.org/docs/4.x/sql-manual/sql-statements/cluster-management/instance-management/SHOW-FRONTENDS/) 和 [SHOW BACKENDS](https://doris.apache.org/docs/4.x/sql-manual/sql-statements/cluster-management/instance-management/SHOW-BACKENDS/)。

该管理查询还支持 `VERSION()`、`DATABASE()` / `SCHEMA()`、`CURRENT_CATALOG()`、`CURRENT_USER()`、`USER()`、`SESSION_USER()` 和 `CONNECTION_ID()` 等无参会话函数；查询仍须通过语法、来源、权限和预算审查。注意 Doris 的 [VERSION() 官方说明](https://doris.apache.org/docs/4.x/sql-manual/sql-functions/scalar-functions/system-functions/version-function/)将该值定义为 MySQL 协议兼容版本，**不能据此判断实际 Doris 版本**；要确认节点实际版本，应查看 `SHOW FRONTENDS` 返回的 `Version` 字段。选定库和 Catalog 可分别通过 [DATABASE()](https://doris.apache.org/docs/4.x/sql-manual/sql-functions/scalar-functions/system-functions/database/) 和 [CURRENT_CATALOG()](https://doris.apache.org/docs/4.x/sql-manual/sql-functions/scalar-functions/system-functions/current-catalog/) 核对。

内部 Catalog 可通过 `SHOW TABLE STATUS FROM \`库\`` 查询表备注、创建时间及行数、大小统计；需要 Doris 相应权限，行数和大小为估算或统计值。返回字段经筛选，支持 `LIKE`，暂不支持 `WHERE`；外部 Catalog 暂不开放此语句。安全返回的内部 OLAP 建表 DDL 结果可附带 `tableModel`，其值为 `UNIQUE`、`DUPLICATE` 或 `AGGREGATE`；未提供时表示无法识别，不应推测。

建库、建表和非删除修改等先展示完整 SQL 和影响，得到用户对该最终文本及目标的确认，再执行：

```json
{"connectionId":"<connectionId>","attemptId":"<新生成并保存的32位小写十六进制编号>","expectedRuntimeGeneration":2,"primaryRevision":3,"namespace":{"catalog":"internal","database":"analytics"},"sql":"CREATE TABLE `analytics`.`events` (`id` BIGINT NOT NULL) DUPLICATE KEY (`id`) DISTRIBUTED BY HASH (`id`) BUCKETS AUTO","confirmed":true}
```

收到 `effect=not_applied` 时，按 `code` 和 `message` 直接说明失败原因。例如账号权限不足应核对数据库授权。已确认未生效的命令不自动重发。原响应丢失或 `effect=unknown` 时才按原编号核对。失败或拒绝的审计回执可能附带脱敏原因。Doris 通用错误码不能单独证明语句未生效。

SQL 每次一条；不能只凭首词判断安全。服务端审查实际执行文本及目标并核对授权；多语句、无法识别的目标、变动的 SQL 模式、`DROP`/`DELETE`/`TRUNCATE`、含删除子句和未能审查的 JDBC 透传会被拒绝。写入时引用的来源目前需要能核验为连接范围内的基础表，外部表函数及无法验证的视图来源会被拒绝。完整 SQL 入口按已验证语法开放，遇拒绝时报告服务限制；不要伪装删除或改用其他路径。

只读不等于结果一定安全：原始 `SHOW CREATE CATALOG`、`SHOW CREATE ROUTINE LOAD`、任意 `SHOW PROC`、`SHOW LOAD WARNINGS ON URL`、未知变量和未知自定义函数仍不可通过该入口直接读取。部分合法但尚未完成对象范围、结果敏感性或异步状态核验的语法也可能拒绝；说明具体限制，不将其全部归因于 Doris 不支持。查询正在运行的 Doris 查询或历史审计使用相应诊断工具，Routine Load 结构化信息使用导入工具。

## 字段扩容示例

插件不支持带列定义的 `MODIFY COLUMN`。先按[手动执行 SQL](../../connections/references/sql-console.md#手动执行-sql)核对原列的键、聚合方式、可空性、默认值和注释。假设示例环境的 Doris 连接为“订单分析”，`analytics.orders.note` 是可空的普通非键列，默认值为空字符串，注释为“备注”，仅需从 `VARCHAR(100)` 扩到 `VARCHAR(500)`。

> 插件无法提交这次扩容，尚未发送变更。请先核对下游是否能接收更长的备注。写入长值后，缩回原长度可能丢失数据。确认目标和恢复方案后，请在数据库客户端用已授权的账号连接示例环境的“订单分析”，选中 `internal`，手动执行以下 SQL。

```sql
ALTER TABLE `analytics`.`orders`
  MODIFY COLUMN `note` VARCHAR(500) NULL DEFAULT '' COMMENT '备注';
```

执行后另行核对。若产生异步作业，按本次作业编号跟踪，勿凭同名作业判断完成。确认 `note` 长度为 500，原有可空性、默认值和注释保留。

```sql
SHOW ALTER TABLE COLUMN FROM `analytics`;
SHOW CREATE TABLE `analytics`.`orders`;
```

## 异步回执核对

新版服务为 Doris SQL、Routine Load 管理和 Doris 定时 Job 写命令按本人和请求编号保留发送记录。`attemptId` 在这些命令间不能复用，改 SQL、目标或动作也必须为获批的新操作生成新编号。响应丢失时按原连接、原动作和原编号查证。旧记录、缺少预留证据或查不到回执均不能授权重放。

1. 改表前核对原结构、依赖和目标库。预先保存每条命令自己的 `attemptId`。普通加列、单独 ADD INDEX、CREATE INDEX 或 BUILD INDEX 仅支持内部基础表。修改列定义等其他未支持形态仍会提前拒绝。
2. `phase=succeeded` 表示同步命令已有完成回执。`phase=accepted` 表示已受理，可能是轻量变更，也可能还在排队。`SUBMIT_*` 的审计成功只确认提交动作。`verification.completion=unverified` 时分别核对结构和作业，不能称已完成。
3. 在同一连接、代次和库下，通过 `doris_sql_query` 逐条查询 `verification.queries` 的建议语句。加列需检查 `DESCRIBE` 的名称、类型及可空性。索引需检查 `SHOW INDEX` 和构建状态。没有能与原请求唯一关联的 Job ID 时，分别报告“已受理”“已观察到目标结构或尚不可见”“作业归属未确认”。不得自动重发，也不要自动推进依赖完成状态的后续步骤。
4. 使用 `doris_operation_get({"operationId":"..."})` 读取原操作记录。`phase=failed` 时一并检查 `effect`，`unknown` 说明无法确定数据库实际影响。响应丢失时用 `doris_sql_attempt_get` 按原连接和 `attemptId` 查询本人审计；记录缺失或匹配不唯一时说明证据缺口，不按编号重试。可通过 `doris_sql_query` 查询 `SHOW ALTER TABLE COLUMN FROM \`库\``、`SHOW ALTER TABLE ROLLUP FROM \`库\`` 或 `SHOW BUILD INDEX FROM \`库\`` 观察同库作业，但不能把最新作业、表已存在或定义相同推断为这次操作的最终证据。无论超时、断连、客户端退出或服务重启，禁止自动重发未知命令。后续操作先查当前对象及其活动作业，确认仍符合已批准的范围。用户若需要删除或清空，应由本人在管理页面核对目标后操作。

## 仅修改注释

单条 `ALTER TABLE … MODIFY COMMENT '…'` 或 `ALTER TABLE … MODIFY COLUMN col COMMENT '…'` 可按同步命令执行。一次只提交一个注释子句，不附加类型、默认值、重命名或其他变更。每条均须在已确认的完整方案内，使用独立 `attemptId`，核对 `succeeded`、`operationId` 及目标元数据。发送前拒绝由原 `not_applied` 判定，此时可能尚无命令记录。若回执丢失，按原连接及尝试号核对。缺少记录不能证明未执行。

# 先确定 SQL 的执行入口

同一段 SQL 在数据库客户端、Doris 管理、查询接口和导入中适用不同规则。先确定最终执行入口，再选验证方法。不能用权限更大的入口规避拒绝。普通受控查询不支持 `GROUP_CONCAT`、`QUALIFY`。窗口排名可在派生表中计算后在外层过滤。先看[函数与参数表](sql-functions.md)，Doris 专项见[管理语句规则](../../doris-tables/references/allowlist.md)。

| 需要什么 | 用哪个入口 | 容易出错的边界 |
|---|---|---|
| 验证裸 SQL、列名、驱动类型 | `data_api_workbench_query` | 单条受控 SELECT。值用 `?` 及有序 `argumentsJSON` 标量数组文本，最多 256 个值、1 MiB。不能填 XML 或 `#{…}`。`LIMIT 0` 不免除语法、库范围和元数据检查。 |
| 查看模板在某组参数下的 SQL | `data_api_saved_sql_debug` | 编译已保存版本并按本组参数渲染、检查 SQL。不能证明其他模板分支、历史发布版或数据库可执行。返回的绑定说明不等于工作台的参数数组。 |
| 验证业务结果 | `data_api_saved_query`，发布后 `data_api_query_checked` | 保存版本、当前发布版本分别核对。FINAL 包含处理链，不能拿 FINAL 字段证明原始行可写。 |
| 查看代价或实测 | `data_api_saved_sql_analysis`、`data_api_sql_analysis`、`data_api_workbench_analysis` | 分别绑定保存版、发布版、临时语句。先 `EXPLAIN_ONLY`。三者的 `PROFILE` 都会实际发起查询，须明确同意及 `confirmExecution: true`，引擎能力仍可能不支持。 |
| 快速浏览、可取消 | `sql_console_query_start/get/cancel` | 只读，原尝试号，默认 1000 行，最多 20000 行、15 秒，结果可能截断，内存最多保留 60 秒且可能提前淘汰。受理取消不代表已停。 |
| 处理已授权的独立管理命令 | 依引擎选专用工具。`sql_console_execute` 为独立、需确认、受审计的单次会话 | 最多 128 KiB，受数据库账号权限约束。不能依赖上次 USE、临时表、事务或变量，不能为绕过专用限制切换入口。 |
| Doris 元数据、DDL、导入 | `doris_sql_query` / `doris_sql_execute`、Stream Load、Routine Load、Doris Job 分别处理 | 管理函数与通用查询函数不同，表结构变更和后台作业有不同回执。 |
| 定时跨连接传行 | 已发布 SQL_QUERY 加 `DATA_IMPORT` | 走受控 SELECT 和逐库检查，流式读取原始行。拒绝仅靠脚本、字典、合计或缓存产生的导入列。 |
| 同库加工 | `SQL_EXECUTE` 加 `API_EXECUTE` | 单条受限 DML。优先同库 `INSERT INTO … SELECT …`；不接受任意 DDL。各步独立提交。 |
| 大文件 | `data_export_create` | 后台读一条受控 SELECT，不能替代报表渲染或接口 FINAL。另见[导出](../../data-exports/SKILL.md)。 |

## 通用受控查询

- 一条 SELECT，可带非递归 CTE、派生表、UNION / UNION ALL、GROUP BY、HAVING、最外层排序、受限窗口。JOIN 使用明确 ON，CROSS JOIN 不加 ON。MySQL/MariaDB 不放行 FULL JOIN。禁止 SELECT INTO、锁定读取、用户变量、表函数、未知或带对象限定的函数、命名窗口、递归、执行型注释及混入第二条语句。别把单一关键字匹配当作完整审查。
- 语句一般上限 64 KiB、8192 个词法单元、嵌套 64、对象 256、解析工作量 100000。模板本身和渲染后 SQL 分别计限。常规受控驱动还会检查参数数量不超过 256，展开大数组要先算总占位符。统计在单一入口成立，不能套用到工作空间自行建立的连接。
- MySQL、MariaDB、ClickHouse、Doris 普通查询的显式库限定必须等于选定库。同一连接有权访问多个库不能合并为一条跨库 SQL。MySQL 分库用[显式发布清单](import-source.md)。SQL Server 查询可用 `database.schema.table`，系统 Schema 和账号权限仍校验。不能据此推断写入接口也能跨库。
- 保存版调试使用当前语法。已发布查询按发布时固定的守卫版本运行。例如旧版 MySQL 微秒表达式须分别验证保存版和发布版。新模板能编译不保证渲染结果通过语法审查，先覆盖空数组、必填值、条件切换和最宽分支。
- 普通互动查询上限 20000 行、8 MiB、200 列、单值 1 MiB、100 万单元格，通常最多 30 秒，连接更短时按较短期限。接口调用图还累计计算中间结果和复制，默认共 20000 行、8 MiB、100 万单元格、1000 万工作量、128 次调用，任一预算先耗尽就可能失败。最终结果只有 100 行也可能超限。先在库内过滤、去重、聚合或物化，勿拆页伪装成一次完整结果。
- 来源对象还有引擎级检查。导入中 MySQL、MariaDB、Doris 要核实基础表；可在导出或其他入口访问的视图不当然可导入。无法证明权限或对象类型时停在设计阶段。

## 函数以外的语法条件

- `CAST(expr AS 类型)` 使用单独的目标类型检查。DECIMAL 需写合法的精度和小数位，不能把 SQL CAST 的上限当成目标表导入上限。MySQL 获取微秒可以用 `CAST(UNIX_TIMESTAMP(CURRENT_TIMESTAMP(6)) * 1000000 AS SIGNED)`。需要执行机时钟时，显式选[执行机生成顺序列](../../scheduled-tasks/references/import-checks.md)，不要在 SQL 中同名输出。
- `TIMESTAMPDIFF`、`TIMESTAMPADD` 等的单位使用未加引号的 YEAR、QUARTER、MONTH、WEEK、DAY、HOUR、MINUTE、SECOND 或 MICROSECOND。SQL Server 的对应日期函数还可使用 MILLISECOND、NANOSECOND、DAYOFYEAR、WEEKDAY。MySQL/MariaDB 的 DATE_ADD、DATE_SUB 用 `INTERVAL 数量 单位`。
- ROW_NUMBER、RANK、DENSE_RANK、LAG、LEAD、FIRST_VALUE、LAST_VALUE、NTILE、PERCENT_RANK、CUME_DIST 需显式 `OVER (ORDER BY …)`，可在内联窗口内写 PARTITION BY。聚合窗口仅 COUNT、SUM、AVG、MIN、MAX。窗口放在投影或排序中，不在 WHERE 内计算，不嵌套或加 DISTINCT。按窗口结果筛选可先投影再在外层过滤。
- ClickHouse 推荐按精确拼写使用 `toYear`、`toMonth`、`toDayOfMonth`、`toHour`、`toMinute`、`toSecond`、`toDate`、`toDateTime`、`toString`、`formatDateTime`、`trimBoth`、`trimLeft`、`trimRight`、`replaceOne`、`replaceAll`。普通函数优先用小写，不能随意改为混合大小写。通过语法检查仍要核实当前数据库实际支持。

## 判断失败在哪一步

1. `data_api_invalid_input` 可能来自定义、参数、模板、受控语法或绑定。记录入口、方言、版本和请求号，先分离编译、绑定、零行结构、真实样本。不要断言特定列或函数是原因。
2. `namespace_not_allowed` 先比对连接固定库、当次选择、每个表限定和 CTE 内部来源。不要靠字符串替换或扩大账号权限解决。
3. 超限、超时和停止未知分别判断。缩小范围前先确认原操作是否可能在运行。写入丢失回执按[原操作核对](../../recovery/references/commands.md)处理，不能为定位而重发。

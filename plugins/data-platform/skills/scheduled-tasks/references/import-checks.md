# 定时导入兼容性检查

用于 `DATA_IMPORT`。同库 SQL 写入接口按[写命令](../../apis/references/write-commands.md)核对，不套用定时导入的同名列要求。只在用户授权的环境和范围内读取，检查本身不创建、启用或运行任务。

## 建表前先检查设计

1. 明确写入语义。Doris Duplicate Key 追加，重复导入可能保留多行。Unique Key 按完整唯一键整行更新，需明确业务键及乱序处理。定时导入不自动同步源端删除。Aggregate Key 或依赖部分列更新的方案先单独评估。
2. 新目标尚不存在时，把各来源原始结果与拟建列逐项对照。设计好列名、类型、长度、精度、非空、默认值和键。核对是否需要保留顺序语义。不要把计划中的 DDL 当作实际检查结果。
3. 已有目标直接检查。新表仅按获准的方案创建，完成后核对实际结构再创建任务。已知不兼容时先说明差异与调整方案，不移除顺序列、不擅改表，也不切换到脚本强行写入。

## 逐个来源取得原始列

首个来源和 `additionalSources` 分别检查。前后接口按其自身写入或查询逻辑核对。先按[原始行导入条件](../../apis/references/import-source.md)检查授权、发布版和原始行能力。

- 用 `scheduled_task_source_contract` 固定发布 `versionId`。需查看发布定义时，给 `data_api_published_get` 传接口 `id`，核对返回的版本 `id` 与契约的 `versionId` 一致。不能用最新未发布草稿、接口展示字段、加工后的 FINAL 或扫描 SQL 文本推断原始列。
- 动态 SQL 可用 `data_api_saved_sql_debug`，传接口 `id`、相同 `versionId` 和本次精确 `paramsJSON`。它只编译 SQL 和绑定信息。对会改变列集合或类型的参数分支分别核对，不能把单一分支的结果推广到全部运行。
- 优先复用与当前版本、连接代次和参数分支一致的真实结果元数据。确需补查且已授权时，用 `data_api_workbench_query` 在同一连接、同一库做受控只读结构查询。保持字段表达式和绑定语义，方言允许且能保持结构时可用零行查询，例如简单查询的 `LIMIT 0`。不盲目拼接限制或展开动态模板。
- 工作台传 `connectionId`、`expectedRuntimeGeneration`、`database`、`sql` 和按占位符顺序排列的标量数组文本 `argumentsJSON`。调试返回的 `argumentsText` 含位置和类型，不能直接作为标量数组发送。保留数字精度，无法等价绑定时注明未验证。不要输出原始 SQL、参数或业务行。
- 从 `resultText` 读取 `columns[].name` 和 `columns[].databaseType`。必要时结合字段元数据核对精度、长度和可空性。基础表字段不能单独证明表达式、别名、聚合或多分支查询的实际结果类型。零行查询只能证明该次返回结构。

## 核对已有目标

用 `connection_candidates` 或 `connection_list` 查找目标连接，再给 `connection_get` 传连接 `id` 核实启用状态和运行代次。按引擎用 `sql_console_metadata`、`connection_columns` 或 `connection_table_ddl` 读取结构。SQL Server 分开传原始 Schema 与表名，不能拆分带点的对象名。元数据有下一页时继续读取，截断结果不能当作完整结构。

调用 `scheduled_task_import_target_check`，传 `connectionId`、`database`、`table`，SQL Server 另传 `schema`。核实返回的目标、`runtimeGeneration`、`model`、`columnCount`。该工具只读目标结构，不执行来源 SQL，也不测试写权限。

若工具声明了 `sourceColumnNames`，取得原始列名后在同一次检查里传入一个来源的完整数组，按原始顺序保留大小写及重复项，每次允许提交 1 至 4096 个列名。实际流式读取最多 200 列，Doris 目标结构读取也最多 200 行字段、1 MiB。多来源不能拼成一份。下面是一个有意漏列的示例，假设实际目标为 Unique Key 表，列为 `id`、`status` 和 `modified`。

```json
{
  "connectionId": "<已核实的目标连接ID>",
  "database": "dp_example",
  "table": "dwd_order",
  "sourceColumnNames": ["id", "status"]
}
```

该例返回的相关字段如下，省略其他目标元数据。

```json
{
  "keyColumns": ["id"],
  "sequenceColumn": "modified",
  "sequenceType": "datetime",
  "sourceColumnCheck": {"matches": false, "missing": ["modified"]}
}
```

`sourceColumnCheck.matches=false` 时先定位差异。本例缺少 `modified`，应核对是否有能表示业务顺序的来源字段，不能自行补当前时间。

| 字段 | 处理 |
| --- | --- |
| `missing` | 缺失的目标列名。核对键、顺序列、不可空且无默认值的可写列。Unique Key 须提供全部同名列，显式配置的执行机微秒列由 Worker 提供。 |
| `unexpectedIndexes` | 相应来源列找不到精确同名目标列。核对大小写及 SQL 输出别名，禁止按位置写入。 |
| `duplicateIndexes` | 来源列重名或存在大小写冲突。保留原次序定位，避免先去重掩盖问题。 |
| `unwritableIndexes` | 来源试图写入生成列等不可写列。核对来源投影。 |

索引从 0 开始。`matches=true` 只表示传入的列名通过检查。没有 `sourceColumnCheck` 时未取得列名比对结果。旧服务不支持该参数或工具时，依据实际工具签名使用可用的只读元数据逐项比对，并说明检查范围。遇到服务明确拒绝时保留原错误，不能用人工比对覆盖拒绝。

## 类型、精度和数据保护

| 项目 | 核对要点 |
| --- | --- |
| 整数和小数 | 根据结果元数据比较符号、位宽及整数位和小数位容量。`BIGINT` 不能仅凭样本小就写入 `INT`。`DECIMAL(18,4)` 写入 `DECIMAL(18,2)` 会损失精度。 |
| 文本与空值 | 核对长度单位和非空约束。未知长度或可空性不能按样本推断。运行时逐行校验，后续批次失败不会撤销先前提交。 |
| 日期时间 | 核对类型、时区语义及时间精度。毫秒级来源不能直接写入秒级目标。缺少精度信息时标明未验证，不自行截断。 |
| Doris 顺序列 | 核对 `keyColumns`、`sequenceColumn` 和 `sequenceType`。`function_column.sequence_col` 映射普通非键整数、日期或日期时间列时，默认每行提供非空原值，沿用原生导入，无需额外映射参数。仅配置隐藏顺序列 `function_column.sequence_type` 的目标暂不支持。 |
| 其他引擎 | MySQL、MariaDB、SQL Server 追加，主键或唯一键冲突时报错。ClickHouse 仅支持适配的本地表引擎，不假设按主键去重。核对 SQL Server 和 ClickHouse 来源中不受支持的隐藏列与外部表。 |

同键较旧的顺序值被接收后可能不改变目标行，顺序值相等时可能覆盖。若同一秒可发生多次变更，核实业务能否接受相同顺序值下的结果。无法确定时说明风险，不能保证一定按业务先后保留。

## 给出结论再继续

- 已确认冲突时指出具体来源、字段、原因和处理办法，修正后再检查。例如“来源 2 缺少顺序列 modified，请核对实际版本字段和输出别名。”
- 仅有部分证据时列出尚未验证的类型、精度或参数分支。目标不明、版本变化或写入语义未确定时先核实。不能以试跑代替验证，也不要求仅为验证而开启或发布接口。
- 结构匹配时说明已检查的范围，实际值、写权限、批次提交及可见性仍以运行回执为准。保存前复核来源发布版本与目标连接代次。创建、启用、回填、改表及运行各按已批准范围执行。

`data_import_target_check_failed` 查连接、表名和权限，`data_import_target_unsupported` 查模型和列类型。`data_import_sequence_unsupported` 查隐藏顺序列、无效映射或旧版服务限制。`data_import_sequence_schema` 查同名列、类型和精度，`data_import_sequence_value` 查空值、范围和已提交批次。按[定时任务](../SKILL.md)核对原运行，明确失败不要求人工解除阻塞。

## 长文本、执行机取时和分库

- `sourceColumnCheck.matches` 只代表本次名字及必需列检查。例如同名 BIGINT 到 INT 可以匹配，流式核对仍会拒绝窄化。执行时再核对每一列的实际结果元数据、精度、空值、时区、长度单位及目标可写性。不能用少量样本作无损承诺。
- Doris 原生目标当前可映射有符号整数、受限 DECIMAL、CHAR / VARCHAR、STRING、日期和日期时间。`BOOLEAN`、`FLOAT`、`DOUBLE` 可能被识别为元数据类型，当前无损写入映射仍拒绝这些目标类型。不能自动转文本、跳列、舍入或缩短字段。目标预检依赖可安全回显的 `SHOW CREATE TABLE` 及 `DESCRIBE`，还需核对[表属性回显清单](../../apis/references/sql-functions.md)。
- 每个来源按流式读取预算核对，最多 1000 万行、16 GiB、单字段 1 MiB、单行 4 MiB。写入分批还受 5000 行、8 MiB 和批次数上限约束，不能按源行数推断仅一批。
- Doris `TEXT` 与 `STRING` 同型。预检和导入均支持普通文本列。来源须为有效 UTF-8，单字段上限 1 MiB、单行 4 MiB，仍受编码、批次和数据库配置限制。不得截断、删列或将长文本缩为 VARCHAR。`query_schema_unsupported` 时核对 `fieldErrors` 的 `targetTable`、列位置（从 1 开始）、安全列名、类型和原因。不可展示的元数据按位置核实。禁止回显原始值、默认表达式或 SQL。
- 业务明确要求按执行机开始查询时刻排序时，在预检输入和任务 `definition` 均设置 `observedMicrosColumn` 为已映射的 BIGINT 顺序列，所有来源的 `sourceColumnNames` 只传真实输出列。Worker 每个来源发出查询前取一次 Unix 微秒，每批使用同一值。同值或时钟回拨可能影响覆盖，不能保证全局递增。不是计划时间、来源库时钟或事件时间。未明确要求时保留原有顺序列含义。
- `data_import_observation_target` 核对唯一键表与顺序列名、类型，`data_import_observation_conflict` 核对来源有无同名列或大小写冲突，`data_import_observation_unavailable` 核对 Worker 版本及读取状态。检查已生效批次，不重放未知操作。
- [分库授权](../../apis/references/import-source.md)按每步的发布版本及 `sourceDatabase` 检查。逐库取得真实原始列，不能用一个分库的检查代替所有分库。旧版工具未提供字段时明确报告，不能自动省略配置。

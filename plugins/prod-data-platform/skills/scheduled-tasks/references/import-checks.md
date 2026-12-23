# 定时导入兼容性检查

开发来源接口前先[核对两端与实际写入列](../../development-standards/references/table-mapping.md)。这里说明如何用现有工具验证 DATA_IMPORT，已有相同证据可复用。

用于 `DATA_IMPORT`。同库 SQL 写入接口按[写命令](../../apis/references/write-commands.md)核对，不套用定时导入的同名列要求。只在用户授权的环境和范围内读取，检查本身不创建、启用或运行任务。

## 建表前先检查设计

1. 明确写入语义。Doris Duplicate Key 追加，重复导入可能保留多行。Unique Key 默认按完整唯一键整行更新，需明确业务键及乱序处理。定时导入不自动同步源端删除。Aggregate Key 不支持定时导入。按列写入时遵循下方部分列更新规则。
2. 新目标尚不存在时，把各来源原始结果与拟建列逐项对照。设计好列名、类型、长度、精度、非空、默认值和键。核对是否需要保留顺序语义。不要把计划中的 DDL 当作实际检查结果。
3. 已有目标直接检查。新表仅按获准的方案创建，完成后核对实际结构再创建任务。已知不兼容时先说明差异与调整方案，不移除顺序列、不擅改表，也不切换到脚本强行写入。

## 部分列更新

适用范围为平台定时导入 `DATA_IMPORT` 写 Doris 4.0.8。例子中目标用户表含 `user_id, status, phone, email`，无顺序列。主表来源返回 `user_id, status`，EXT 返回 `user_id, phone`。两个任务都要开启部分列更新，才能让已有用户的状态和手机号分别更新，保留原邮箱。

1. 先用 `scheduled_task_import_target_check` 核对目标。若要部分更新，按每个来源传顶层 `dorisPartialUpdate:true` 和 `sourceColumnNames`，核对结果中的 `dorisPartialUpdateSupported`、`dorisPartialUpdate`、`keyColumns`、`sequenceColumn` 和 `sourceColumnCheck.matches`。模式未确认或比对不通过时先核对差异。只查目标不能证明来源类型、键已存在、行值及写权限。
2. 仅支持开启写时合并（MoW）的 Unique Key 表。不能使用同步物化视图、聚簇键或正在进行结构变更的表。平台也排除轻量删除、自动更新、自增和生成列。至少要有两个键和顺序列以外的业务列。新建默认关闭，`scheduled_task_create` 和 `scheduled_task_update_safe` 在 `definition` 内设置 `dorisPartialUpdate`，更新省略保留，显式 `false` 关闭。运行按原任务版本，`scheduled_task_import_evidence` 可核对 `target.dorisPartialUpdate`。
3. 开关适用于该任务全部导入来源。每个来源分别返回所有键列、所需的顺序列、至少一个且非全部普通业务列。按实际 SQL 列名精确匹配，可用别名，避免 `SELECT *`。同一来源每批写相同字段，不同来源可以写不同字段。动态 SQL 每个分支都要核对。写入列名限 1～64 个 ASCII 字母、数字、下划线，首位不能是数字，不能以 `__DORIS_` 开头。加引号及分隔符后清单最多 4096 字节。
4. 对已有行，省略普通列会保留旧值，显式 `NULL` 会尝试清空可空字段，禁止为补列传 NULL。新键按 `APPEND` 尝试建行，未传列须有默认值或允许 NULL。若 EXT 先到且省略了无默认值的必填列，该批可能失败。需核对两路先后和已提交批次，不能假定整次回滚或自动重发。
5. 顺序列规则不变。映射顺序列须同名非空，已配 `observedMicrosColumn` 时仅由 Worker 提供。仅隐藏顺序列不支持。顺序值按同一键比较，两路各自的时间戳可能让有效的旧时间更新被忽略。两路若写同一字段，仍有覆盖风险。
6. 名称检查失败查看 `missing` 和对应索引。若有 `sourceColumnCheck.partialUpdateIssue` 或步骤 `columnIssue.reason`，`partial_no_value` 需提供待更新业务列，`partial_all_columns` 应核对是否误选全部列，`partial_invalid_columns` 检查标识符和清单长度。不能静默改用整行更新。

## 同一接口读取 32 个 MySQL 分库

1. 先核对项目、连接和获准的 32 个真实库名。按库用 `connection_columns` 读取同一张表的字段，检查 `truncated`。同一库内有多张表时可用 `connection_columns_batch`。复用已核实的同版元数据，不要求每次定时运行再额外读取一遍。
2. 在建表或改任务之前按来源列出差异。把库名、版本和参数分支与最终投影对应，核对键、符号位、精度、空值、长度单位和时区。计算列或 CAST 的类型无法从原表确定时，在授权内按下节补查零行结构。缺少任一库的证据时写明缺口。
3. 例如前 31 库 `order_id` 都是有符号 INT，最后一库返回有符号 BIGINT。即使所有库的别名都匹配，新表也应选 BIGINT。已有 INT 目标先报告窄化风险和受影响分库，取得改表授权后再处理。若有无符号 BIGINT，Doris 应评估 LARGEINT。小数取各库最大整数位与最大小数位之和，超出支持精度时停止并说明。跨库 ID 可重复时先确定分片标识及完整业务键。
4. 按[分库授权](../../apis/references/import-source.md)复用一个已发布版本，首个来源和 31 个附加来源逐项指定 `sourceDatabase`。对照授权清单核对漏库、同库同参数重复和有意的分段查询。目标检查只能比较列名。实际执行按各来源逐一核对类型和行值，后续来源失败不会回滚先前批次。
5. 运行后按分库和窗口核对源行数、唯一键去重数、金额、目标合并结果和可见状态。遇到数据漂移，先查原运行的步骤和批次，再划分可安全处理的范围，不自动重跑整条任务。

## 逐个来源取得原始列

首个来源和 `additionalSources` 分别检查。前后接口按其自身写入或查询逻辑核对。先按[原始行导入条件](../../apis/references/import-source.md)检查授权、发布版和原始行能力。

- 用 `scheduled_task_source_contract` 固定发布 `versionId`。需查看发布定义时，给 `data_api_published_get` 传接口 `id`，核对返回的版本 `id` 与契约的 `versionId` 一致。不能用最新未发布草稿、接口展示字段、加工后的 FINAL 或扫描 SQL 文本推断原始列。
- [带前置的主查询](../../apis/references/pre-query.md) 用对外参数验证完整 FINAL。对目标另核对主 SQL 的原始投影和真实元数据，不能将报表字典值或合计当成原始列。无匹配时区分前置跳过读取和主查询完成读取 0 行。
- 无前置的动态查询可用 `data_api_saved_sql_debug`，传接口 `id`、相同 `versionId` 和本次精确 `paramsJSON`。它只编译 SQL 和绑定信息。对会改变列集合或类型的参数分支分别核对，不能把单一分支的结果推广到全部运行。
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
| `missing` | 缺失的目标列名。核对键、顺序列、不可空且无默认值的可写列。Unique Key 整行模式须提供全部同名列，部分列模式检查全部键和顺序列。显式配置的执行机微秒列由 Worker 提供。 |
| `unexpectedIndexes` | 相应来源列找不到精确同名目标列。核对大小写及 SQL 输出别名，禁止按位置写入。 |
| `duplicateIndexes` | 来源列重名或存在大小写冲突。保留原次序定位，避免先去重掩盖问题。 |
| `unwritableIndexes` | 来源试图写入生成列等不可写列。核对来源投影。 |

索引从 0 开始。`matches=true` 只表示传入的列名通过检查。没有 `sourceColumnCheck` 时未取得列名比对结果。旧服务不支持该参数或工具时，依据实际工具签名使用可用的只读元数据逐项比对，并说明检查范围。遇到服务明确拒绝时保留原错误，不能用人工比对覆盖拒绝。

## 类型、精度和数据保护

由 AI 在设计时对照实际源表、SQL 输出与目标。新建目标优先选能覆盖完整业务范围的类型。已有目标较窄时，说明哪一列可能越界，结合业务约束、查询条件或获准的聚合核对判断实际范围。无需为通过检查而强制 CAST、扩表或逐次预扫数据。空结果与少量样本都不能证明以后不会越界。

新版定时导入在读源时检查列名、可写性、必填列和能否安全传输，再按每个实际值核对目标范围。不能自动改变业务语义。旧服务可能仍按声明宽度拒绝，先核对部署版本。

| 项目 | 核对要点 |
| --- | --- |
| 整数和小数 | 精确数之间按实际值核对。BIGINT 中的 42 可直接写入 INT，2147483648 不可写入有符号 INT。DECIMAL(18,4) 到 DECIMAL(18,2) 时 12.3400 可写，12.3401 必须停止。小数写整数要求没有非零小数位，同时核对符号及范围。 |
| 布尔 | Doris BOOLEAN 可接收原生布尔和明确映射的 8 位整数 0、1，其他整数值拒绝。MySQL BOOLEAN 别名可能返回 TINYINT。先确认业务含义，目标为整数时不自动变为布尔。 |
| 浮点 | DOUBLE 写入 Doris FLOAT 只接受可精确表示的值，如 1.5。拒绝非有限值和精确小数到浮点的隐式转换。金额用 DECIMAL。Doris 作为来源时，文本协议可能在读取 FLOAT 或 DOUBLE 时舍入。`source_precision_unverified` 表示无法保证无损，改用精度可验证的原始来源。 |
| 文本与空值 | 核对长度单位和非空约束。未知长度或可空性不能按样本推断。运行时逐行校验，后续批次失败不会撤销先前提交。 |
| 日期时间 | MySQL、MariaDB 原始 TIMESTAMP(0～6) 可直接写入兼容的 DATETIME。采用来源连接会话显示的时间，保留小数秒。较低精度只允许移除尾零，不能丢失有效位。SQL Server 的 TIMESTAMP 是行版本，不按时间处理。 |
| Doris 顺序列 | 核对 `keyColumns`、`sequenceColumn` 和 `sequenceType`。`function_column.sequence_col` 映射普通非键整数、日期或日期时间列时，默认每行提供非空原值，沿用原生导入，无需额外映射参数。仅配置隐藏顺序列 `function_column.sequence_type` 的目标暂不支持。 |
| 其他引擎 | MySQL、MariaDB、SQL Server 追加，主键或唯一键冲突时报错。ClickHouse 仅支持适配的本地表引擎，不假设按主键去重。导入来源可读取数据库账号可查的视图。直接引用 SQL Server 和 ClickHouse 基础表时仍核对隐藏列与外部表限制。 |

同键较旧的顺序值被接收后可能不改变目标行，顺序值相等时可能覆盖。若同一秒可发生多次变更，核实业务能否接受相同顺序值下的结果。无法确定时说明风险，不能保证一定按业务先后保留。

## MySQL 时间字段示例

- 先核实来源连接的 `time_zone`、目标时间口径、业务日期边界和实际小数位。调度时区不会替你设置数据库会话时区。只要求保留来源显示时间时直接投影，例如 `SELECT id, sent_at FROM sms_events`，核实目标 DATETIME(6) 和别名。不能自动修改已有共享连接参数。
- 不为绕过类型检查改成 `CAST(sent_at AS DATETIME)`。省略精度可能把 `23:59:59.987654` 舍入到次日。手动转换已在数据库端造成的损失，平台无法恢复。确需改变业务时区或精度时先约定规则并在来源 SQL 明确处理。目标要保留绝对时刻时需统一时区含义。
- TIMESTAMP(6) 的 `12:00:00.123000` 可写入 DATETIME(3)，`12:00:00.123001` 会在本批发送前停止。按 `columnIssue` 查看两端类型和位置。普通值不合适查 `data_import_value_out_of_range`，顺序列异常查 `data_import_sequence_value`。较早批次可能已提交，保留原运行号，先核实后再决定补写范围。

## 给出结论再继续

- 已确认冲突时指出具体来源、字段、原因和处理办法，修正后再检查。例如“来源 2 缺少顺序列 modified，请核对实际版本字段和输出别名。”
- 仅有部分证据时列出尚未验证的类型、精度或参数分支。目标不明、版本变化或写入语义未确定时先核实。不能以试跑代替验证，也不要求仅为验证而开启或发布接口。
- 结构匹配时说明已检查的范围，实际值、写权限、批次提交及可见性仍以运行回执为准。保存前复核来源发布版本与目标连接代次。创建、启用、回填、改表及运行各按已批准范围执行。

`data_import_target_check_failed` 查连接、表名和权限，`data_import_target_unsupported` 查模型和列类型。`data_import_sequence_unsupported` 查隐藏顺序列、无效映射或旧版服务限制。`data_import_sequence_schema` 查同名列、类型和精度，`data_import_sequence_value` 查空值、范围和已提交批次。遇到失败，按[排障与补数流程](../../recovery/references/import-failures.md)先查实际缺口，不直接重跑。

## 长文本、执行机取时和分库

- `sourceColumnCheck.matches` 只代表列名与必需列检查通过。实际执行按来源的原始结果和目标类型逐值判断。数值越界、精度损失、文本超长或非空冲突会停止本次导入。为源 SQL 选择合适的投影，不能用 CAST 先截断来掩盖问题。
- 新版 Doris 原生目标可映射有符号整数、受限 DECIMAL、BOOLEAN、FLOAT、DOUBLE、CHAR / VARCHAR、STRING、日期和日期时间。实际以所连服务的检查结果为准。以上布尔和浮点能力限 Doris 原生导入，不推广至其他目标的 SQL 追加。导入可独立读取受控结构，仍须验证表模型、键及顺序列。完整 DDL 回显另有[属性限制](../../apis/references/sql-functions.md)。
- 异步失败时，按原运行 ID 查 `scheduled_task_import_evidence`。核对 `steps[].sourceDatabase`、`apiId`、`versionId` 及目标。新版步骤可附 `columnIssue`，`sourcePosition`、`targetPosition` 从 1 开始，`sourceType`、`targetType` 表示当次元数据类型，`targetColumn` 只展示可公开的目标列名。按 `reason` 和 `errorMessage` 检查映射并核对已写批次。历史记录或无法定位列时字段可能缺失，不要猜测列名或暴露原始值。
- 每个来源按流式读取预算核对，最多 1000 万行、16 GiB、单字段 1 MiB、单行 4 MiB。写入分批还受 5000 行、8 MiB 和批次数上限约束，不能按源行数推断仅一批。
- Doris `TEXT` 与 `STRING` 同型。预检和导入均支持普通文本列。来源须为有效 UTF-8，单字段上限 1 MiB、单行 4 MiB，仍受编码、批次和数据库配置限制。不得截断、删列或将长文本缩为 VARCHAR。`query_schema_unsupported` 时核对 `fieldErrors` 的 `targetTable`、列位置（从 1 开始）、安全列名、类型和原因。不可展示的元数据按位置核实。禁止回显原始值、默认表达式或 SQL。
- 业务明确要求按执行机开始查询时刻排序时，在预检输入和任务 `definition` 均设置 `observedMicrosColumn` 为已映射的 BIGINT 顺序列，所有来源的 `sourceColumnNames` 只传真实输出列。Worker 每个来源发出查询前取一次 Unix 微秒，每批使用同一值。同值或时钟回拨可能影响覆盖，不能保证全局递增。不是计划时间、来源库时钟或事件时间。未明确要求时保留原有顺序列含义。
- `data_import_observation_target` 核对唯一键表与顺序列名、类型，`data_import_observation_conflict` 核对来源有无同名列或大小写冲突，`data_import_observation_unavailable` 核对 Worker 版本及读取状态。检查已生效批次，不重放未知操作。
- [分库授权](../../apis/references/import-source.md)按每步的发布版本及 `sourceDatabase` 检查。逐库取得真实原始列，不能用一个分库的检查代替所有分库。旧版工具未提供字段时明确报告，不能自动省略配置。

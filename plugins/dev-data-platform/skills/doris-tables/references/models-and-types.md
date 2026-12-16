# 字段、数据模型与聚合

## 选择模型

| 模型 | 适用 | 语义和前提 |
| --- | --- | --- |
| DUPLICATE KEY | 明细、日志、事件 | 相同 Key 可保留多行；Key 用于排序与过滤，不去重；Value 不写聚合函数。 |
| UNIQUE KEY | 用户、订单等同一业务键的当前状态 | 同 Key 查询语义保留一条；先确认完整、稳定的业务唯一键。通常优先考虑 Merge-on-Write；到达顺序不是业务时间顺序，乱序写入需明确 Sequence 方案。 |
| AGGREGATE KEY | 确定按固定维度预聚合的指标 | 每个 Value 明确聚合函数；同 Key 值合并，原始明细无法从聚合结果还原，重复导入 SUM 可能重复累加。 |

Key 列须是字段列表前面连续的前缀；模型创建后不能直接切换。分区和分桶列必须是已定义的兼容字段。UNIQUE 与 AGGREGATE 的 HASH 分桶列需属于 Key。不能根据列名自动推测唯一性或计算口径。

若下游使用[平台定时导入](../../scheduled-tasks/references/import-checks.md)，Unique Key 表支持用 `function_column.sequence_col` 映射已有的非键整数、日期或日期时间列。默认来源须提供完整同名列、非空顺序值和兼容精度。仅当显式指定执行机微秒取时时，Worker 负责生成对应 BIGINT 顺序列。仅设 `function_column.sequence_type` 的隐藏顺序列暂不支持，不要为通过检查移除顺序语义。建表后用 `scheduled_task_import_target_check` 核对实际键列、顺序列及类型。相同顺序值仍可能覆盖。参考 [Doris 并发更新控制](https://doris.apache.org/docs/4.x/data-operate/update/unique-update-concurrent-control/)。

UNIQUE 的 Merge-on-Write / Merge-on-Read 在建表时选择，不能承诺后续原地切换。普通整行 UPSERT 中未提供的列可能被 NULL 或默认值填充；部分列更新需要相应模型、导入模式和版本支持，不能把列未出现等同于保持原值。乱序到达时可评估 `function_column.sequence_col`（映射已有列）或 `function_column.sequence_type`（指定隐藏序列列类型）；确认上游提供的序列、同序列并发、部分更新与导入方式，不自动把事件时间当作可靠版本。参考 [Unique Key 模型](https://doris.apache.org/docs/4.x/table-design/data-model/unique/) 和 [CREATE TABLE 属性](https://doris.apache.org/docs/4.x/sql-manual/sql-statements/table-and-view/table/CREATE-TABLE/)。

Aggregate 常用 `SUM` 用于适配的数值列，`MIN`/`MAX` 用于可比较类型，`REPLACE` 和 `REPLACE_IF_NOT_NULL` 有不同空值语义；`BITMAP_UNION`、`HLL_UNION`、`QUANTILE_UNION` 分别匹配 BITMAP、HLL、QUANTILE_STATE。类型与聚合方式的具体组合以目标 Doris 版本为准，不虚构完整兼容矩阵。

## 常用字段类型

| 类型 | 范围与用途 | 选择要点 |
| --- | --- | --- |
| BOOLEAN | 布尔 | 弄清上游 true/false/null 含义。 |
| TINYINT | -128..127 | 按确知范围选整数；不要把有意义的前导零去掉。 |
| SMALLINT | -32768..32767 | 同上。 |
| INT | -2147483648..2147483647 | 同上。 |
| BIGINT | -9223372036854775808..9223372036854775807 | 跨语言和 JSON 返回时保留精确文本。 |
| LARGEINT | 128 位有符号整数 | 只在确认实际范围与目标引擎支持时使用，避免 JavaScript Number 精度损失。 |
| FLOAT / DOUBLE | 近似数 | 适合测量、统计；金额不使用浮点近似。是否可用于 Key/分区/分桶以版本为准。 |
| DECIMAL(P,S) | 精确小数，P 总精度，S 小数位 | 常用 1≤P≤38、0≤S≤P；更高精度依赖部署配置，不擅自假定。金额需确认精度、舍入和单位。 |
| CHAR(M) | 定长短文本 | M 约束为 1–255 字节，按目标版本确认；不是 Unicode 字符数。 |
| VARCHAR(M) | 变长短文本 | 常用 M 为 1–65533 字节；按 UTF-8 实际字节数估算中文内容并确认目标版本约束。 |
| STRING | 长文本 | 一般为 Value，不能作 Key、分区或分桶列；长度还受服务端配置影响。 |
| DATE / DATETIME(P) | 日期和时间，P 为 0..6 | 先确定时区约定、业务日边界、精度和上游语义，不为无时区值猜测时区。 |
| JSON | 半结构化 | 一般为 Value；默认值和索引能力以目标版本为准。 |
| BITMAP / HLL / QUANTILE_STATE | 去重和分位状态 | 非 Key；聚合模型使用对应 UNION，具体模型和导入函数按版本验证。 |
| IPv4 / IPv6 | IP | Key、分区、分桶及默认值组合按目标版本确认。 |
| ARRAY / MAP / STRUCT / VARIANT / AGG_STATE | 复杂类型与聚合状态 | 可以手写完整 SQL；兼容性和读写限制以目标版本为准。 |

字段的 NOT NULL、NULL、未指定默认值、空字符串含义不同；`NOT NULL` 不设置 `DEFAULT NULL`。常量、`CURRENT_DATE`、`CURRENT_TIMESTAMP` 的默认值能力按具体类型和版本确认。字段名、注释、默认值正确引用，不能把用户文本拼成未转义 SQL；大整数、精确小数使用文本保真。自增列、生成列、序列列、索引及其他 Doris 能力依需求直接编写 SQL，但不要声称所有类型、模型与默认值可任意组合。

官方 [数据类型总览](https://doris.apache.org/docs/4.x/sql-manual/basic-element/sql-data-types/data-type-overview/) 与 [建表语法和属性](https://doris.apache.org/docs/4.x/sql-manual/sql-statements/table-and-view/table/CREATE-TABLE/) 随版本更新；较新的类型、默认长度和属性先确认实际补丁版本，不把在线 4.x 列表自动视为 4.0.8-rc02 已支持。

Doris 的 `STRING` 在 `DESCRIBE` 和建表定义中可显示为 `text`，无需为定时导入缩短文本或重建表。核对[长文本限制](../../scheduled-tasks/references/import-checks.md)。

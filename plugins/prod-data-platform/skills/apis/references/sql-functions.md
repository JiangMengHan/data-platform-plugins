# 受控 SELECT 函数表

按名称定位，表中数字为函数注册表的基础参数个数。以下方言特例优先。名称命中仍须通过语法、对象、授权、预算和数据库版本检查。管理查询须额外通过 Doris 语法树审查。函数列表不适用于任意 DDL、写入语句或脚本。

- `CAST` 为单独语法。`COUNT(*)` 可用，MySQL、MariaDB、Doris 的 `COUNT(DISTINCT …)` 可有 1 至 64 个参数；`ROUND` 允许 1 或 2 个，SQL Server 为 2 或 3 个。`SUBSTRING` 在 MySQL、MariaDB、Doris、ClickHouse 为 2 或 3 个。
- MySQL 新版只读语法允许 `NOW(6)`、`CURRENT_TIMESTAMP(6)`，精度为单个 0 至 6 数字，旧发布版沿用旧规则。SQL Server 的 `DATEDIFF` 使用单位及两个值。日期单位、窗口、类型与受控语法见[入口选择](sql-paths.md)。
- ClickHouse `COUNT()`、`COUNT(x)` 均可，`FLOOR`、`CEIL`、`CEILING`、`TRUNCATE` 可用 1 或 2 个参数。下表大写为检索键，ClickHouse 需按[入口选择](sql-paths.md)中的大小写形式调用。

| 基础函数 | 参数数 | 适用方言 |
|---|---|---|
| `ABS` | 1 | 五种 |
| `ADDDATE` | 2 | Doris、MariaDB、MySQL |
| `AVG` | 1 | 五种 |
| `CEIL` | 1 | ClickHouse、Doris、MariaDB、MySQL |
| `CEILING` | 1 | 五种 |
| `CHARACTER_LENGTH` | 1 | Doris、MariaDB、MySQL |
| `CHAR_LENGTH` | 1 | Doris、MariaDB、MySQL |
| `COALESCE` | 2–64 | 五种 |
| `CONCAT` | 2–64 | 五种 |
| `CONCAT_WS` | 2–64 | Doris、MariaDB、MySQL、SQL Server |
| `COUNT` | 1 | 五种 |
| `CUME_DIST` | 0 | 五种 |
| `CURRENT_DATE` | 0 | Doris、MariaDB、MySQL |
| `CURRENT_TIMESTAMP` | 0 | Doris、MariaDB、MySQL |
| `DATE` | 1 | Doris、MariaDB、MySQL |
| `DATEADD` | 3 | SQL Server |
| `DATEDIFF` | 2 | Doris、MariaDB、MySQL、SQL Server |
| `DATENAME` | 2 | SQL Server |
| `DATEPART` | 2 | SQL Server |
| `DATE_ADD` | 2 | Doris、MariaDB、MySQL |
| `DATE_FORMAT` | 2 | Doris、MariaDB、MySQL |
| `DATE_SUB` | 2 | Doris、MariaDB、MySQL |
| `DAY` | 1 | Doris、MariaDB、MySQL、SQL Server |
| `DAYOFMONTH` | 1 | Doris、MariaDB、MySQL |
| `DAYOFWEEK` | 1 | Doris、MariaDB、MySQL |
| `DAYOFYEAR` | 1 | Doris、MariaDB、MySQL |
| `DENSE_RANK` | 0 | 五种 |
| `EXP` | 1 | 五种 |
| `FIRST_VALUE` | 1 | 五种 |
| `FLOOR` | 1 | 五种 |
| `FORMATDATETIME` | 2–3 | ClickHouse |
| `FROM_UNIXTIME` | 1–2 | Doris、MariaDB、MySQL |
| `GETDATE` | 0 | SQL Server |
| `GETUTCDATE` | 0 | SQL Server |
| `GREATEST` | 2–64 | ClickHouse、Doris、MariaDB、MySQL |
| `HOUR` | 1 | Doris、MariaDB、MySQL |
| `IF` | 3 | ClickHouse、Doris、MariaDB、MySQL |
| `IFNULL` | 2 | Doris、MariaDB、MySQL |
| `LAG` | 1–3 | 五种 |
| `LAST_VALUE` | 1 | 五种 |
| `LEAD` | 1–3 | 五种 |
| `LEAST` | 2–64 | ClickHouse、Doris、MariaDB、MySQL |
| `LEFT` | 2 | Doris、MariaDB、MySQL、SQL Server |
| `LEN` | 1 | SQL Server |
| `LENGTH` | 1 | ClickHouse、Doris、MariaDB、MySQL |
| `LN` | 1 | Doris、MariaDB、MySQL |
| `LOG10` | 1 | 五种 |
| `LOWER` | 1 | 五种 |
| `LTRIM` | 1 | Doris、MariaDB、MySQL、SQL Server |
| `MAX` | 1 | 五种 |
| `MIN` | 1 | 五种 |
| `MINUTE` | 1 | Doris、MariaDB、MySQL |
| `MOD` | 2 | Doris、MariaDB、MySQL |
| `MONTH` | 1 | Doris、MariaDB、MySQL、SQL Server |
| `NOW` | 0 | ClickHouse、Doris、MariaDB、MySQL |
| `NTILE` | 1 | 五种 |
| `NULLIF` | 2 | 五种 |
| `PERCENT_RANK` | 0 | 五种 |
| `POW` | 2 | ClickHouse、Doris、MariaDB、MySQL |
| `POWER` | 2 | Doris、MariaDB、MySQL、SQL Server |
| `RANK` | 0 | 五种 |
| `REPLACE` | 3 | Doris、MariaDB、MySQL、SQL Server |
| `REPLACEALL` | 3 | ClickHouse |
| `REPLACEONE` | 3 | ClickHouse |
| `RIGHT` | 2 | Doris、MariaDB、MySQL、SQL Server |
| `ROUND` | 2 | 五种 |
| `ROW_NUMBER` | 0 | 五种 |
| `RTRIM` | 1 | Doris、MariaDB、MySQL、SQL Server |
| `SECOND` | 1 | Doris、MariaDB、MySQL |
| `SIGN` | 1 | 五种 |
| `SQRT` | 1 | 五种 |
| `STR_TO_DATE` | 2 | Doris、MariaDB、MySQL |
| `SUBDATE` | 2 | Doris、MariaDB、MySQL |
| `SUBSTR` | 2 | Doris、MariaDB、MySQL |
| `SUBSTRING` | 3 | 五种 |
| `SUM` | 1 | 五种 |
| `SYSDATETIME` | 0 | SQL Server |
| `TIMESTAMPADD` | 3 | Doris、MariaDB、MySQL |
| `TIMESTAMPDIFF` | 3 | Doris、MariaDB、MySQL |
| `TODATE` | 1 | ClickHouse |
| `TODATETIME` | 1 | ClickHouse |
| `TODAYOFMONTH` | 1 | ClickHouse |
| `TOHOUR` | 1 | ClickHouse |
| `TOMINUTE` | 1 | ClickHouse |
| `TOMONTH` | 1 | ClickHouse |
| `TOSECOND` | 1 | ClickHouse |
| `TOSTRING` | 1 | ClickHouse |
| `TOYEAR` | 1 | ClickHouse |
| `TO_DATE` | 1 | Doris |
| `TRIM` | 1 | Doris、MariaDB、MySQL、SQL Server |
| `TRIMBOTH` | 1 | ClickHouse |
| `TRIMLEFT` | 1 | ClickHouse |
| `TRIMRIGHT` | 1 | ClickHouse |
| `TRUNCATE` | 2 | ClickHouse、Doris、MariaDB、MySQL |
| `UNIX_TIMESTAMP` | 0–1 | Doris、MariaDB、MySQL |
| `UPPER` | 1 | 五种 |
| `WEEKDAY` | 1 | Doris、MariaDB、MySQL |
| `YEAR` | 1 | Doris、MariaDB、MySQL、SQL Server |

## Doris 管理查询的专用规则

管理 SELECT 需经过管理语句审查。部分数据分析函数在新版普通只读查询中也可用，见下文分方言扩展。不要把管理会话函数用于普通发布接口。

| 管理函数 | 参数数 | 适用方言 |
|---|---|---|
| `APPROX_COUNT_DISTINCT` | 1 | Doris 管理 |
| `ARRAY_CONTAINS` | 2 | Doris 管理 |
| `ARRAY_SIZE` | 1 | Doris 管理 |
| `BITMAP_COUNT` | 1 | Doris 管理 |
| `BITMAP_HASH` | 1 | Doris 管理 |
| `BITMAP_HASH64` | 1 | Doris 管理 |
| `BITMAP_UNION_COUNT` | 1 | Doris 管理 |
| `CARDINALITY` | 1 | Doris 管理 |
| `CONNECTION_ID` | 0 | Doris 管理 |
| `CURRENT_CATALOG` | 0 | Doris 管理 |
| `CURRENT_USER` | 0 | Doris 管理 |
| `DATABASE` | 0 | Doris 管理 |
| `DATE_TRUNC` | 2 | Doris 管理 |
| `GET_JSON_DOUBLE` | 2 | Doris 管理 |
| `GET_JSON_INT` | 2 | Doris 管理 |
| `GET_JSON_STRING` | 2 | Doris 管理 |
| `HLL_CARDINALITY` | 1 | Doris 管理 |
| `HLL_HASH` | 1 | Doris 管理 |
| `HLL_UNION_AGG` | 1 | Doris 管理 |
| `JSON_EXTRACT` | 2–64 | Doris 管理 |
| `JSON_EXTRACT_BIGINT` | 2 | Doris 管理 |
| `JSON_EXTRACT_DOUBLE` | 2 | Doris 管理 |
| `JSON_EXTRACT_INT` | 2 | Doris 管理 |
| `JSON_EXTRACT_STRING` | 2 | Doris 管理 |
| `SCHEMA` | 0 | Doris 管理 |
| `SESSION_USER` | 0 | Doris 管理 |
| `SIZE` | 1 | Doris 管理 |
| `TO_BITMAP` | 1 | Doris 管理 |
| `USER` | 0 | Doris 管理 |
| `VERSION` | 0 | Doris 管理 |

## 普通只读扩展（restricted-sql-v4）

以下名称由当前只读守卫识别，扩展函数参数由数据库结合实际方言校验。危险函数、未知 UDF 和不支持的调用形态仍会被阻止。不能据此推定 DML、旧发布或外部数据库一定支持。

### MySQL

标量　`ACOS`、`ASCII`、`ASIN`、`ATAN`、`ATAN2`、`BIN`、`BIT_LENGTH`、`CONVERT_TZ`、`COS`、`CRC32`、`CURDATE`、`CURTIME`、`DAYNAME`、`DEGREES`、`ELT`、`FIELD`、`FIND_IN_SET`、`FORMAT`、`FROM_BASE64`、`FROM_DAYS`、`HEX`、`INSTR`、`JSON_ARRAY`、`JSON_ARRAY_APPEND`、`JSON_ARRAY_INSERT`、`JSON_CONTAINS`、`JSON_CONTAINS_PATH`、`JSON_DEPTH`、`JSON_EXTRACT`、`JSON_INSERT`、`JSON_KEYS`、`JSON_LENGTH`、`JSON_MERGE_PATCH`、`JSON_OBJECT`、`JSON_OVERLAPS`、`JSON_QUOTE`、`JSON_REMOVE`、`JSON_REPLACE`、`JSON_SEARCH`、`JSON_SET`、`JSON_TYPE`、`JSON_UNQUOTE`、`JSON_VALID`、`JSON_VALUE`、`LAST_DAY`、`LOCATE`、`LOG`、`LOG2`、`LPAD`、`MAKEDATE`、`MAKETIME`、`MD5`、`MONTHNAME`、`OCTET_LENGTH`、`PI`、`QUARTER`、`RADIANS`、`REGEXP_INSTR`、`REGEXP_LIKE`、`REGEXP_REPLACE`、`REGEXP_SUBSTR`、`REPEAT`、`REVERSE`、`RPAD`、`SEC_TO_TIME`、`SHA`、`SHA1`、`SHA2`、`SIN`、`SPACE`、`STRCMP`、`SUBSTRING_INDEX`、`TAN`、`TIME`、`TIMESTAMP`、`TIME_FORMAT`、`TIME_TO_SEC`、`TO_BASE64`、`TO_DAYS`、`UNHEX`、`WEEK`、`WEEKOFYEAR`、`YEARWEEK`

聚合　`ANY_VALUE`、`BIT_AND`、`BIT_OR`、`BIT_XOR`、`GROUP_CONCAT`、`JSON_ARRAYAGG`、`JSON_OBJECTAGG`、`STDDEV`、`STDDEV_POP`、`STDDEV_SAMP`、`VARIANCE`、`VAR_POP`、`VAR_SAMP`

### MariaDB

标量　`ACOS`、`ASCII`、`ASIN`、`ATAN`、`ATAN2`、`BIN`、`BIT_LENGTH`、`CONVERT_TZ`、`COS`、`CRC32`、`CURDATE`、`CURTIME`、`DAYNAME`、`DEGREES`、`ELT`、`FIELD`、`FIND_IN_SET`、`FORMAT`、`FROM_BASE64`、`FROM_DAYS`、`HEX`、`INSTR`、`JSON_ARRAY`、`JSON_ARRAY_APPEND`、`JSON_ARRAY_INSERT`、`JSON_CONTAINS`、`JSON_CONTAINS_PATH`、`JSON_DEPTH`、`JSON_EXTRACT`、`JSON_INSERT`、`JSON_KEYS`、`JSON_LENGTH`、`JSON_MERGE_PATCH`、`JSON_OBJECT`、`JSON_QUOTE`、`JSON_REMOVE`、`JSON_REPLACE`、`JSON_SEARCH`、`JSON_SET`、`JSON_TYPE`、`JSON_UNQUOTE`、`JSON_VALID`、`LAST_DAY`、`LOCATE`、`LOG`、`LOG2`、`LPAD`、`MAKEDATE`、`MAKETIME`、`MD5`、`MONTHNAME`、`OCTET_LENGTH`、`PI`、`QUARTER`、`RADIANS`、`REPEAT`、`REVERSE`、`RPAD`、`SEC_TO_TIME`、`SHA`、`SHA1`、`SHA2`、`SIN`、`SPACE`、`STRCMP`、`SUBSTRING_INDEX`、`TAN`、`TIME`、`TIMESTAMP`、`TIME_FORMAT`、`TIME_TO_SEC`、`TO_BASE64`、`TO_DAYS`、`UNHEX`、`WEEK`、`WEEKOFYEAR`、`YEARWEEK`

聚合　`BIT_AND`、`BIT_OR`、`BIT_XOR`、`GROUP_CONCAT`、`JSON_ARRAYAGG`、`JSON_OBJECTAGG`、`STDDEV`、`STDDEV_POP`、`STDDEV_SAMP`、`VARIANCE`、`VAR_POP`、`VAR_SAMP`

### SQL Server

标量　`ACOS`、`ASCII`、`ASIN`、`ATAN`、`CHARINDEX`、`COS`、`DATEFROMPARTS`、`DEGREES`、`EOMONTH`、`FORMAT`、`IIF`、`ISJSON`、`JSON_QUERY`、`JSON_VALUE`、`NCHAR`、`PATINDEX`、`PI`、`RADIANS`、`REVERSE`、`SIN`、`STUFF`、`TAN`、`UNICODE`

聚合　`COUNT_BIG`、`STDEV`、`STDEVP`、`STRING_AGG`、`VAR`、`VARP`

### ClickHouse

标量　`JSONExtractBool`、`JSONExtractFloat`、`JSONExtractInt`、`JSONExtractRaw`、`JSONExtractString`、`JSONExtractUInt`、`JSONHas`、`arrayElement`、`arrayStringConcat`、`dateDiff`、`dateTrunc`、`hex`、`isValidJSON`、`lengthUTF8`、`lowerUTF8`、`reverse`、`splitByChar`、`toDayOfWeek`、`toFloat32`、`toFloat32OrNull`、`toFloat32OrZero`、`toFloat64`、`toFloat64OrNull`、`toFloat64OrZero`、`toInt16`、`toInt16OrNull`、`toInt16OrZero`、`toInt32`、`toInt32OrNull`、`toInt32OrZero`、`toInt64`、`toInt64OrNull`、`toInt64OrZero`、`toInt8`、`toInt8OrNull`、`toInt8OrZero`、`toQuarter`、`toStartOfDay`、`toStartOfMonth`、`toStartOfQuarter`、`toStartOfWeek`、`toStartOfYear`、`toUInt16`、`toUInt16OrNull`、`toUInt16OrZero`、`toUInt32`、`toUInt32OrNull`、`toUInt32OrZero`、`toUInt64`、`toUInt64OrNull`、`toUInt64OrZero`、`toUInt8`、`toUInt8OrNull`、`toUInt8OrZero`、`toUnixTimestamp`、`unhex`、`upperUTF8`

聚合　`argMax`、`argMin`、`avgIf`、`countIf`、`groupArray`、`groupUniqArray`、`sumIf`、`uniq`、`uniqExact`

### Doris

标量　`ACOS`、`ARRAY_CONTAINS`、`ARRAY_DISTINCT`、`ARRAY_JOIN`、`ARRAY_POSITION`、`ARRAY_SIZE`、`ARRAY_SLICE`、`ARRAY_SORT`、`ASCII`、`ASIN`、`ATAN`、`ATAN2`、`BITMAP_COUNT`、`BITMAP_HASH`、`BITMAP_HASH64`、`CARDINALITY`、`CONVERT_TZ`、`COS`、`CRC32`、`CURDATE`、`CURTIME`、`DATE_TRUNC`、`DAYNAME`、`DAYS_ADD`、`DAYS_DIFF`、`DAYS_SUB`、`DEGREES`、`FIND_IN_SET`、`FROM_DAYS`、`GET_JSON_DOUBLE`、`GET_JSON_INT`、`GET_JSON_STRING`、`HEX`、`HLL_CARDINALITY`、`HLL_HASH`、`HOURS_ADD`、`HOURS_DIFF`、`HOURS_SUB`、`INSTR`、`JSON_ARRAY`、`JSON_EXTRACT`、`JSON_EXTRACT_BIGINT`、`JSON_EXTRACT_BOOL`、`JSON_EXTRACT_DOUBLE`、`JSON_EXTRACT_INT`、`JSON_EXTRACT_STRING`、`JSON_IS_NULL`、`JSON_KEYS`、`JSON_LENGTH`、`JSON_OBJECT`、`JSON_TYPE`、`JSON_UNQUOTE`、`JSON_VALID`、`LAST_DAY`、`LOCATE`、`LOG`、`LOG2`、`LPAD`、`MD5`、`MINUTES_ADD`、`MINUTES_DIFF`、`MINUTES_SUB`、`MONTHNAME`、`MONTHS_ADD`、`MONTHS_DIFF`、`MONTHS_SUB`、`PI`、`QUARTER`、`RADIANS`、`REGEXP_EXTRACT`、`REGEXP_REPLACE`、`REPEAT`、`REVERSE`、`RPAD`、`SECONDS_ADD`、`SECONDS_DIFF`、`SECONDS_SUB`、`SEC_TO_TIME`、`SIN`、`SIZE`、`SPACE`、`SPLIT_BY_STRING`、`SPLIT_PART`、`STRCMP`、`SUBSTRING_INDEX`、`TAN`、`TIMESTAMP`、`TIME_TO_SEC`、`TO_BITMAP`、`TO_DAYS`、`UNHEX`、`WEEK`、`WEEKOFYEAR`、`WEEKS_ADD`、`WEEKS_DIFF`、`WEEKS_SUB`、`YEARS_ADD`、`YEARS_DIFF`、`YEARS_SUB`、`YEARWEEK`

聚合　`ANY_VALUE`、`APPROX_COUNT_DISTINCT`、`BITMAP_UNION_COUNT`、`COUNT_IF`、`GROUP_CONCAT`、`HLL_UNION_AGG`、`MAX_BY`、`MIN_BY`、`PERCENTILE`、`PERCENTILE_APPROX`、`STDDEV`、`STDDEV_POP`、`STDDEV_SAMP`、`SUM_IF`、`VARIANCE`、`VAR_POP`、`VAR_SAMP`


## Doris 管理查询可核对的变量

使用 `SHOW VARIABLES LIKE '变量名'` 精确指定，返回名仍由服务核验。

`autocommit`、`character_set_client`、`character_set_connection`、`character_set_results`、`character_set_server`、`collation_connection`、`collation_server`、`query_timeout`、`sql_mode`、`system_time_zone`、`time_zone`、`version`、`version_comment`

## 内部表建表语句回显的属性名

仅用于审查 SHOW CREATE TABLE 返回的属性名。此表不能证明写入该属性会获准。建表语法、属性值、表模型和敏感信息另行核验。`partition.retention_count` 的值仅允许可选负号及十进制整数。未登记属性可能阻止完整 DDL 回显。导入只使用受控的必要结构信息，关键语义无法确认时仍会拒绝。

`bloom_filter_columns`、`bloom_filter_fpp`、`colocate_with`、`compaction_policy`、`compression`、`disable_auto_compaction`、`dynamic_partition.buckets`、`dynamic_partition.create_history_partition`、`dynamic_partition.enable`、`dynamic_partition.end`、`dynamic_partition.history_partition_num`、`dynamic_partition.hot_partition_num`、`dynamic_partition.prefix`、`dynamic_partition.replication_allocation`、`dynamic_partition.replication_num`、`dynamic_partition.reserved_history_periods`、`dynamic_partition.start`、`dynamic_partition.start_day_of_month`、`dynamic_partition.start_day_of_week`、`dynamic_partition.storage_medium`、`dynamic_partition.storage_policy`、`dynamic_partition.time_unit`、`dynamic_partition.time_zone`、`enable_mow_light_delete`、`enable_single_replica_compaction`、`enable_unique_key_merge_on_write`、`enable_unique_key_skip_bitmap_column`、`estimate_partition_size`、`file_cache_ttl_seconds`、`function_column.sequence_col`、`function_column.sequence_type`、`group_commit_data_bytes`、`group_commit_interval_ms`、`in_memory`、`inverted_index_storage_format`、`is_being_synced`、`light_schema_change`、`min_load_replica_num`、`partition.retention_count`、`replication_allocation`、`replication_num`、`storage_format`、`storage_medium`、`storage_policy`、`time_series_compaction_empty_rowsets_threshold`、`time_series_compaction_file_count_threshold`、`time_series_compaction_goal_size_mbytes`、`time_series_compaction_level_threshold`、`time_series_compaction_time_threshold_seconds`

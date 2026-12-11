# Doris 分区、生命周期与分桶

本文依据 Doris 4.x 官方文档整理，在线文档可能覆盖多个小版本。目标集群的实际版本、部署模式、配置及平台 SQL 审查共同决定可用性；共享测试为 4.0.8-rc02，不能当作 4.1 各补丁版本的验证。建表前先与业务确认事件时间的时区和业务日、迟到/重放数据、历史回填范围、保留要求、按日或按月数据量、查询条件、写入方式、集群资源及容灾副本；不要仅凭字段名或测试集群推测。

## 原理和选择

一张表先根据分区列将行划分到一个分区，再由分桶规则将该分区的数据分散到多个 Tablet，Tablet 副本由 Doris 放到符合策略的 BE。查询条件能够约束分区键时可能裁剪无关分区；HASH 分桶键上的适合条件还可能裁剪桶。是否实际裁剪取决于表达式、完整条件及执行计划，不是添加分区或桶之后所有查询都会加速。[官方：分区与分桶原理](https://doris.apache.org/docs/4.x/table-design/data-partitioning/basic-concepts/)。

| 方式 | 谁创建分区 | 适用情况 | 清理与关键边界 |
| --- | --- | --- | --- |
| 不显式分区 | Doris 为表使用一个默认分区 | 小表或无需按分区管理生命周期 | 仍需分桶；官方 CREATE 文档称创建后不能直接改成分区表，选型需提前确认。 |
| 手工 RANGE / LIST | 建表或后续授权添加分区 | 范围、枚举、归档节奏已知，需要精确控制 | 手动维护；缺少对应分区时写入可能失败或被过滤，取决于导入方式及质量配置。 |
| AUTO RANGE / LIST | 数据写入时按分区值创建 | 历史回填、离散日期或预先无法枚举的值 | 创建不代表默认按时间删除；写入失败时已创建的空分区也可能保留。 |
| 动态 RANGE | FE 周期性依据当前时间及规则预建、删除 | 固定时间窗口、未来预建和滚动清理 | 不由历史数据自动触发创建；`start` 可导致分区及其数据删除。 |

先确认分区列在目标表模型中的约束：UNIQUE/AGGREGATE 的分区及 HASH 桶列需要兼容 Key 语义，UNIQUE 的分区列须属于完整唯一键，日期变化可能让同一业务实体落入不同 Key；不为分区方便擅自改变业务唯一性。官方[手工分区](https://doris.apache.org/docs/4.x/table-design/data-partitioning/manual-partitioning/)页面称分区列须为 Key，但 [CREATE TABLE 示例](https://doris.apache.org/docs/4.x/sql-manual/sql-statements/table-and-view/table/CREATE-TABLE/)包含 DUPLICATE 表用非 Key 列分区的例子，两处表述不一致；不要无条件推广，按目标版本验证。Key 的其他要求见[字段与模型](models-and-types.md)。

Doris 的[CREATE TABLE 使用说明](https://doris.apache.org/docs/4.x/sql-manual/sql-statements/table-and-view/table/CREATE-TABLE/)称分区列和桶列不能直接改变，[分桶说明](https://doris.apache.org/docs/4.x/table-design/data-partitioning/data-bucketing/)称已有分区的桶数及分桶方式不能直接改变；但 [ALTER TABLE PROPERTY](https://doris.apache.org/docs/4.x/sql-manual/sql-statements/table-and-view/table/ALTER-TABLE-PROPERTY/) 又列有 HASH 转 RANDOM 的示例，两篇文档存在差异。遇到未来要改变分区方式、分区键、桶键或已有分区桶数，应先核对目标版本、表模型和平台实际支持，并准备重建、数据迁移与切换方案，而不是承诺简单 ALTER 即可。

## 手工分区：范围、枚举和空值

来源：[手工分区](https://doris.apache.org/docs/4.x/table-design/data-partitioning/manual-partitioning/)。

- RANGE 的显式区间为左闭右开，例如 `[2026-01-01, 2026-02-01)`；边界不能重叠，也要识别缺口。`VALUES LESS THAN` 以下界衔接前一分区上界，`MAXVALUE` 覆盖剩余范围。多列边界按 Doris 规则组合，不能假定每列独立形成矩形区间。
- LIST 按值或多列值组合分配；同一值组合不能同时属于多个分区。选低基数且便于管理的业务枚举；用户 ID 之类高基数字段通常不适合一值一分区。
- Doris 支持批量范围与固定分区等多种语法；实际类型、日期精度、分区数限制及平台解析范围按目标版本确认。超出范围的数据可能导致导入过滤或失败，应结合上游重试、错误行和导入阈值核对。
- 官方对可空分区列要求特定会话设置：LIST 可设置 NULL 分区；RANGE 在 `LESS THAN` 模式与固定范围模式下处理 NULL 不同。AUTO RANGE 不支持可空分区列；AUTO LIST 的 NULL 支持也取决于会话配置。平台单条 SQL 工具不承诺跨请求保持会话变量，不应要求先发 `SET` 再假定下一次请求沿用；默认选明确 `NOT NULL`，有空值需求先确认可用入口和实际版本。

## 自动分区 AUTO：按到达的数据建分区

来源：[自动分区、限制和生命周期](https://doris.apache.org/docs/4.x/table-design/data-partitioning/auto-partitioning/)。

- AUTO RANGE 在当前 4.x 文档中以 `date_trunc(日期列, 'day'/'month'/...)` 等划分时间区间，单个 DATE/DATETIME 分区列应为 `NOT NULL`；支持粒度和类型以目标版本为准。表刚创建时可无任何分区，导入不同历史日期时再按值创建，因此适合补数和非实时到达。
- AUTO LIST 按一个或多个分区列的值组合创建分区，官方 4.x 列出 BOOLEAN、整型、DATE、DATETIME、CHAR、VARCHAR，不支持分区函数；具体类型以目标版本为准。未知或恶意高基数值可能造成分区/Tablet 暴增，分区名称由分区值生成且有长度限制。须估算基数并约束上游值，核对 FE 的 `max_auto_partition_num` 等限制，不静默更改集群配置。
- 自动建分区不是自动留存。导入失败或取消后已经创建的分区不保证自动删除；并发 Schema Change 等元数据变更也可能使建分区导入失败。检查导入结果与实际分区，不能仅凭分区存在认定数据已提交。
- 官方说明 AUTO RANGE 可结合自动分桶，但推算假设按时间顺序增量导入且每次导入涉及一个分区；跨月集中回填、乱序或多分区同批写入可能得到不合适的新分区桶数。AUTO LIST 与 AUTO 分桶的组合限制按当前 4.x 文档处理，不直接假定支持。

AUTO RANGE 的完整示例仅演示语法：假设事件日期不可空、查询和生命周期确实按日，`4` 桶只是示例；不含自动删除策略，不意味着保留期已实现。

```sql
CREATE TABLE `analytics`.`event_auto` (
  `event_date` DATE NOT NULL,
  `event_id` BIGINT NOT NULL,
  `message` STRING
)
DUPLICATE KEY (`event_date`, `event_id`)
AUTO PARTITION BY RANGE (date_trunc(`event_date`, 'day')) ()
DISTRIBUTED BY HASH (`event_id`) BUCKETS 4;
```

### AUTO RANGE 的历史分区数量策略

官方 4.x 文档说明 `partition.retention_count=N` 保留分区值最大的 N 个**历史分区**，当前和未来分区保留；这不是 N 天或 N 小时，数据稀疏、日期缺口或补数时尤其不能等同时间 TTL。它会删除超额历史分区及数据，须明确授权和备份/回填要求。官方说明仅 AUTO RANGE 可用；从 4.1.4 起与启用的动态分区互斥，存算分离模式的 ALTER 支持也有 4.1.4 的版本界限。更早版本与目标环境须单独验证，不将 4.x 文档默认解释为 4.0.8-rc02 已验证。

`partition.retention_count` 的数值属性已纳入内部表 DDL 安全审查；本次在共享 4.0.8-rc02 上通过 MCP 创建 AUTO RANGE 表并成功读取包含该属性的 `SHOW CREATE TABLE`。这不代表已验证实际周期性清理、ALTER 或 Doris 4.1；其他未知或敏感属性仍可能使完整 DDL 被拒绝，不能绕过审查。

## 动态分区：按当前时间滚动维护

来源：[动态分区及参数](https://doris.apache.org/docs/4.x/table-design/data-partitioning/dynamic-partitioning/)、[CREATE TABLE](https://doris.apache.org/docs/4.x/sql-manual/sql-statements/table-and-view/table/CREATE-TABLE/)。

动态分区由 FE 调度器按时区和当前时间周期性维护，不是由每一行数据到达时触发。官方 4.x 文档的适用范围是**单列 DATE/DATETIME 的 RANGE 分区**；粒度、类型组合及集群配置须以目标版本为准。新建或 ALTER 受理不代表日后分区已按预期创建/回收，尤其不能保证调度器停顿、恢复和时间边界时立即完成。

| 属性 | 作用、默认或重要边界 |
| --- | --- |
| `dynamic_partition.enable` | 启停该表动态规则；官方称其他必填规则齐全时可默认启用，实际显式写明更容易审查。另有 FE 全局开关，表级 true 不证明调度器正在工作。 |
| `dynamic_partition.time_unit` | 时间粒度，官方列出 `HOUR`、`DAY`、`WEEK`、`MONTH`、`YEAR`；确认字段类型及具体版本兼容性。 |
| `dynamic_partition.time_zone` | 计算当前分区窗口的时区，默认依服务器时区；明确业务日、夏令时及 FE 环境。它不负责把上游事件时间转换成业务时区。 |
| `dynamic_partition.start` | 相对当前时间单位的历史起点；默认极小值 `-2147483648` 表示不按该规则删除历史分区。显式负值将使更早分区在调度时被删除；缩短窗口会影响已有数据，不是纯元数据修改。 |
| `dynamic_partition.end` | 相对当前时间单位向未来预建范围；缺少有效未来分区时提前到达的数据可能写入失败或被过滤。 |
| `dynamic_partition.prefix` | 自动生成分区名的前缀；避免与已有手工分区冲突。分区名不代替实际时间边界。 |
| `dynamic_partition.create_history_partition` | 官方默认 `false`：建表时通常只预建当前及未来分区，不会因为 `start` 为负就自动补齐历史。`true` 时按历史规则创建；受 FE 上限影响，历史创建与保留是两个决定。 |
| `dynamic_partition.history_partition_num` | 在启用历史创建时控制历史分区数量，官方默认 `-1` 表示未指定。它与 `start` 存在交互，官方建议避免同时依赖两者指定历史数量；不要把“创建几个历史分区”等同于“只保留几个”，具体优先级按目标版本验证。 |
| `dynamic_partition.buckets` | 为动态创建的分区指定桶数，覆盖表 `DISTRIBUTED` 指定的桶数；调整一般影响新建分区，不重分桶既有分区。 |
| `dynamic_partition.replication_num` / `dynamic_partition.replication_allocation` | 动态分区的副本数量或位置策略；未指定时按目标版本的表/集群策略，核对 BE 数、标签及容灾需求。不要在不确定兼容性的情况下同时指定互相冲突的副本设置。 |
| `dynamic_partition.start_day_of_week` | 周分区起始日，官方范围 1–7、默认 1 为周一。 |
| `dynamic_partition.start_day_of_month` | 月分区起始日，官方范围 1–28、默认 1；29–31 不支持作为起始日。 |
| `dynamic_partition.reserved_history_periods` | 指定需要例外保留的历史时间范围；DAY/WEEK/MONTH/YEAR 使用日期，HOUR 使用日期时间。应核对格式与版本，不能把它当成备份或对所有清理手段的保护。 |
| `dynamic_partition.storage_medium` / `dynamic_partition.hot_partition_num` | 本地 SSD/HDD 分层：前者指定最终介质，后者配置热分区。官方要求热分区搭配 HDD 目标且 BE 具有 SSD 路径；设为 SSD 时热分区数量不生效。实际迁移、配置和版本须单独验证；这不是数据备份。参考[本地磁盘分层存储](https://doris.apache.org/docs/4.x/table-design/tiered-storage/tiered-ssd-hdd/)。 |

FE 的 `dynamic_partition_enable`、`dynamic_partition_check_interval_seconds`、`max_dynamic_partition_num` 影响调度与一次性历史建分区量。官方页面列有参考默认值，但部署和版本可能不同；需要有权限的管理员确认实际值，不自动修改共享集群设置。官方同时说明 AUTO 与动态分区可以组合但已不推荐；新设计应优先按需求选一种，并确认生命周期策略及版本限制。

### 日期窗口示例：历史创建和清理不是同一件事

假设上海业务日需要保留**过去 30 个自然日加当天**，预建未来 3 天，且需从建表时起创建这 30 个历史分区；`4` 桶只是演示。只有业务确认了数据过期可被删除后才能提交：

```sql
CREATE TABLE `analytics`.`event_log` (
  `event_date` DATE NOT NULL,
  `event_id` BIGINT NOT NULL,
  `message` STRING
)
DUPLICATE KEY (`event_date`, `event_id`)
PARTITION BY RANGE (`event_date`) ()
DISTRIBUTED BY HASH (`event_id`) BUCKETS 4
PROPERTIES (
  "dynamic_partition.enable" = "true",
  "dynamic_partition.time_unit" = "DAY",
  "dynamic_partition.start" = "-30",
  "dynamic_partition.end" = "3",
  "dynamic_partition.prefix" = "p",
  "dynamic_partition.time_zone" = "Asia/Shanghai",
  "dynamic_partition.create_history_partition" = "true"
);
```

按上述假设，完整窗口为 30 个历史日 + 当天 + 3 个未来日，共 34 个日分区；实际创建与清理由调度和版本决定。如果业务说“总共保留 30 个自然日，包含当天”，应先确认口径，通常需重新计算边界，例如过去 29 天加当天，而不是机械照抄 `-30`。自然日窗口并不等于任意时点精确的 30×24 小时，90 天也不总等于 3 个自然月；按月时 `start=-2` 的窗口是本月加前两个分区月，且分区月起点仍受设置影响。历史分区创建不等于历史数据已经导入。回填早于起点的数据时要先设计保留或临时隔离方案，不能一边回填一边让调度器删除其分区。

## 分桶、Tablet 和容量估算

来源：[分桶方法、桶数和维护](https://doris.apache.org/docs/4.x/table-design/data-partitioning/data-bucketing/)。

- `DISTRIBUTED BY HASH(k)` 按桶键哈希；适合键分布较均匀且查询经常按桶键等值过滤的场景。复合桶键通常需要匹配足够的键条件才可能有效裁剪；高基数不自动等于均匀，高热点、NULL、单个大租户仍可能倾斜。DUPLICATE 可按兼容的 Key 或 Value 分桶，UNIQUE/AGGREGATE 的 HASH 桶列须属于 Key。
- `DISTRIBUTED BY RANDOM` 不依赖桶键、不能按桶键裁剪，当前官方文档仅支持 DUPLICATE；适合无稳定点查键或 HASH 严重倾斜的明细。随机分布不保证任何短时间、小批次的数据完全均匀。
- 若每个分区桶数不同，基础表逻辑 Tablet 数按 **各分区桶数求和**；均为 B 桶的 P 个分区才是 `P × B`。副本数量再按各分区的副本数相乘求和。比如 34 个分区各 4 桶、每个 Tablet 3 副本，约为 136 个基础 Tablet、408 个副本；索引、物化视图及其他资源开销须另计。单 BE 测试的 1 副本设置不代表生产容灾策略。
- 固定桶数可先用 `单分区单副本压缩数据量（不含索引） ÷ 目标 Tablet 大小` 向上取整，再结合 BE/磁盘数、热点、并发、增长和恢复成本调整。官方建议每 Tablet 约 1–20 GB、Unique Key 不超过 10 GB，单分区通常不超过 128 桶；数据大小与桶数需求冲突时优先考虑大小。桶数可参考 BE 数量的整数倍以改善分布，但不是硬限制，小表不应机械凑数。MoW Unique 还须关注物理行数和 Compaction 内存，不能只看压缩体积。
- `BUCKETS AUTO` 根据初始估计、历史分区与集群情况推算**新分区**的桶数，不会把已有分区自动重分桶；`estimate_partition_size` 仅影响初始估计，官方文档默认 10 GB，后续推算依据及默认值按版本确认。显式 `dynamic_partition.buckets` 会覆盖相应动态分区桶数。
- 官方文档称 `autobucket_min_buckets` 默认值自正式 4.0.8 / 4.1.4 由 1 改为 3，`autobucket_max_buckets` 文档默认 128；这不等于 4.0.8-rc02 一定采用正式版值，也不覆盖管理员自定义配置。不要承诺 AUTO 一定产生特定桶数。

例如，预计每个分区的单副本压缩数据约 30 GB，按每 Tablet 约 5 GB 初估为 6 桶；若保留 30 个此类分区，则基础表约有 180 个逻辑 Tablet，3 副本约为 540 个副本。此例只说明算法，实际桶数和副本数仍须按集群资源及业务需求确定。

表注释应记录业务含义；副本按实际表/集群策略和 BE 标签配置，`replication_num` 与 `replication_allocation` 的选择不能脱离部署条件。`compression` 需权衡 CPU 与存储；Bloom Filter、Colocate、索引与存储策略应根据实际查询、资源和目标版本选择，不因测试环境便默认启用或降低副本。

## 平台工作流和排障边界

- 使用 `doris_sql_query` 的 `SHOW FRONTENDS` 核对节点实际版本，`SHOW PARTITIONS FROM db.table` 查看可返回的分区边界、桶数、大小与副本等；内部表 `SHOW CREATE TABLE` 仅在整个 DDL 通过安全属性审查时可返回。统计值、权限和结果字段以平台及 Doris 实际返回为准，失败或缺失不等于没有分区。
- `doris_sql_query` 支持数据库内 `SHOW DYNAMIC PARTITION TABLES`、`SHOW DATA` 和 `SHOW TABLETS FROM db.table`；返回受控字段，不包含动态调度错误文本、Tablet 本机路径或诊断 URL。按需指定数据库和表并核对结果预算；FE 配置、官方表函数和其他语句不能假定已被平台允许。需要的字段不可读时明确说明，不绕过连接和敏感信息保护。
- `ALTER TABLE ... SET ("dynamic_partition..."=...)` 或添加分区经平台识别后仍须经过连接、权限、语法及目标版本检查。执行成功只确认命令结果，不证明未来调度、删除、回填和数据可见均已完成。删除分区的显式 SQL 在 MCP 被拒；动态清理及生命周期配置仍可能间接删除数据。
- 计划变更前核对分区时间范围、现有历史数据、可能被删除的分区、迟到数据及重放窗口；变更后按预期时间检查分区和数据，监控导入失败、分区数量、Tablet 数、存储及倾斜。结果未知时按操作 ID 核对，不自动重发建表或变更。

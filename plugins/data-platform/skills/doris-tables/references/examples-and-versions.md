# 示例与版本假设

示例用于讨论选型，库名、表名、字段、粒度、桶数、业务语义和保留窗口均为假设，不应直接创建。下列 SQL 尚需结合目标 Doris 版本、集群资源和业务要求验证；Doris 4.1 基线与共享 4.0.8-rc02 测试环境不等价。

`CREATE TABLE ... LIKE` 在 Doris 内部表复制列定义而不复制数据；哪些分区、表属性、生命周期和 Rollup 最终被复制必须以目标版本及新表实际定义核对。`CREATE TABLE ... AS SELECT` 会读取来源并写入数据，需同时确认来源权限、范围及写入影响；平台只允许能审查和核验的来源。`IF NOT EXISTS` 不保证既有表定义满足需求，也不能凭表存在证明本次建表成功。参考 [CREATE TABLE 官方语法](https://doris.apache.org/docs/4.x/sql-manual/sql-statements/table-and-view/table/CREATE-TABLE/)。

## 事件明细

假设每个事件都要保留，不以用户和时间去重，按月管理事件日期。时间戳时区和事件 ID 是否唯一仍须确认：

```sql
CREATE TABLE `analytics`.`event_detail` (
  `event_date` DATE NOT NULL,
  `event_time` DATETIME(3) NOT NULL,
  `user_id` BIGINT,
  `payload` JSON
)
DUPLICATE KEY (`event_date`, `event_time`)
PARTITION BY RANGE (`event_date`) (
  PARTITION p202601 VALUES [('2026-01-01'), ('2026-02-01'))
)
DISTRIBUTED BY HASH (`user_id`) BUCKETS AUTO;
```

仅有一个分区意味着其他月份可能写入失败；需要在真正使用前设计其他分区或自动分区方案。`RANDOM` 是明细表的另一种选择，但不提供桶裁剪。

## 订单当前状态

仅当订单日期稳定且 `(order_date, order_id)` 是真实业务唯一键时，才采用下面组合；如果日期会变，同一订单可能形成两条 Key。乱序写入需要单独确认 Sequence 方案：

```sql
CREATE TABLE `analytics`.`order_current` (
  `order_date` DATE NOT NULL,
  `order_id` BIGINT NOT NULL,
  `amount` DECIMAL(18,2),
  `status` VARCHAR(32)
)
UNIQUE KEY (`order_date`, `order_id`)
PARTITION BY RANGE (`order_date`) (
  PARTITION p202601 VALUES [('2026-01-01'), ('2026-02-01'))
)
DISTRIBUTED BY HASH (`order_id`) BUCKETS AUTO
PROPERTIES ("enable_unique_key_merge_on_write" = "true");
```

## 每日指标预聚合

假设 `pv` 可加、`max_amount` 要求最大值；重复导入会使 `pv` 重复累加，先确认上游幂等和指标口径：

```sql
CREATE TABLE `analytics`.`daily_metrics` (
  `metric_date` DATE NOT NULL,
  `account_id` BIGINT NOT NULL,
  `pv` BIGINT SUM DEFAULT '0',
  `max_amount` DECIMAL(18,2) MAX
)
AGGREGATE KEY (`metric_date`, `account_id`)
PARTITION BY RANGE (`metric_date`) (
  PARTITION p202601 VALUES [('2026-01-01'), ('2026-02-01'))
)
DISTRIBUTED BY HASH (`account_id`) BUCKETS AUTO;
```

字段与聚合函数组合、AUTO 分桶和日期分区在具体版本中需验证；日期区间和未来分区不能照抄。保留期、动态清理和副本数必须从需求及真实集群配置确定。

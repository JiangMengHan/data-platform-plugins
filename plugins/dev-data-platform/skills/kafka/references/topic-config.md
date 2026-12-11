# Kafka 3.4 Topic 参数

官方原文：[Topic 配置](https://kafka.apache.org/34/generated/topic_config.html)、[Admin API](https://kafka.apache.org/34/javadoc/org/apache/kafka/clients/admin/Admin.html)、[消费者配置](https://kafka.apache.org/34/generated/consumer_config.html)、[生产者配置](https://kafka.apache.org/34/generated/producer_config.html)。本表按 Kafka 3.4 整理；实际生效值、默认值和支持范围以目标 Broker 为准。`configs` 的值为字符串；未传入的配置继承 Broker，平台不自行补默认值。

| 参数 | 原理与作用 |
| --- | --- |
| `name` | Topic 名称，Kafka 3.4 允许 ASCII 字母、数字、点、下划线和连字符，最多 249 字符，不能是空、`.` 或 `..`。[名称源码](https://raw.githubusercontent.com/apache/kafka/3.4.0/clients/src/main/java/org/apache/kafka/common/internals/Topic.java) |
| `partitions` | 分区数，决定并发消费的分区上限；Kafka 只保证单分区内顺序。 |
| `replicationFactor` | 每个分区副本数，必须匹配实际可用 Broker 和集群配置；单副本不提供副本容错。 |
| `cleanup.policy` | `delete` 按时间/大小清理旧段；`compact` 按 Key 压缩；可组合。压缩 Topic 不是完整历史归档。 |
| `retention.ms` | `delete` 策略下日志段时间保留上限，毫秒；`-1` 不按时间限制。Kafka 文档默认 7 天，实际可能由 Broker 或 Topic 覆盖。 |
| `retention.bytes` | `delete` 策略下每个分区的大小保留上限，字节；`-1` 不按大小限制。估算总量还需考虑分区和副本。 |
| `segment.bytes`、`segment.ms` | 日志段按大小或时间滚动；保留和清理以段为单位，因而不是在阈值时立即逐条删除。 |
| `segment.jitter.ms`、`segment.index.bytes` | 为段滚动引入时间抖动，或设置段索引的大小上限。 |
| `compression.type` | `producer` 沿用生产者压缩，亦可选择 `uncompressed`、`gzip`、`snappy`、`lz4`、`zstd`。 |
| `max.message.bytes` | Topic 可接受的最大消息批次大小，压缩时按压缩后的批次计算；还受生产者和 Broker 限制。 |
| `min.insync.replicas` | 与 `acks=all` 一起决定写入时需要的最小同步副本数；副本数和当前 ISR 不是同一概念。 |
| `delete.retention.ms` | 压缩日志中 tombstone 的保留时间，影响消费者建立完整最终状态的窗口。 |
| `min.compaction.lag.ms`、`max.compaction.lag.ms` | 记录至少保持未压缩的时间，以及最长保持不具备压缩资格的时间；实际清理仍受后台调度影响。 |
| `min.cleanable.dirty.ratio` | 未压缩数据比例达到阈值时可触发日志清理；取值和清理频率相关。 |
| `message.timestamp.type` | `CreateTime` 使用生产者时间；`LogAppendTime` 使用 Broker 追加时间。 |
| `message.timestamp.difference.max.ms` | 使用 `CreateTime` 时，消息时间与 Broker 接收时间允许的最大差值；超限会拒绝。 |
| `message.format.version` | 已弃用的消息格式兼容配置；Broker 协议版本达到 3.0 后其行为受版本约束，避免随意修改。 |
| `message.downconversion.enable` | 控制向旧版消费者发送时是否允许消息格式向下转换。 |
| `flush.messages`、`flush.ms` | 按消息数或时间强制刷盘的阈值；会影响性能，Kafka 官方通常建议依赖复制及操作系统刷盘。 |
| `index.interval.bytes` | offset 索引项的字节间隔；更密集的索引增加索引空间。 |
| `file.delete.delay.ms` | 删除日志文件前的等待时间，毫秒。 |
| `preallocate` | 是否在创建日志段时预分配文件。 |
| `leader.replication.throttled.replicas`、`follower.replication.throttled.replicas` | 指定在 Leader 或 Follower 侧参与复制限流的分区/副本列表。 |
| `unclean.leader.election.enable` | 是否允许非 ISR 副本作为最后手段成为 Leader；可能造成数据丢失。 |

创建示例：`{"name":"game_events_test","partitions":3,"replicationFactor":1,"configs":{"retention.ms":"86400000","cleanup.policy":"delete"}}`。副本数 1 仅适合单 Broker 测试示例，不表示生产推荐配置。`retention.ms`、`retention.bytes`、压缩与实际磁盘条件都可能影响可重放范围；三个月业务时间不代表 Kafka 保留了三个月消息。

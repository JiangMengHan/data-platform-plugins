# 工作空间托管 Kafka

适用于需要在工作空间发布 Python 转换代码、持续按批收发 Kafka 消息的任务。通用脚本不需要 SDK。不要为压测、排障或比较代码启动既有消费者、接入真实下游或回退位点。

## 配置与起点

先用[Kafka 工具](../../kafka/SKILL.md)核实集群、输入输出 Topic 的实际身份、保留范围、每分区起止位点及下游。新任务使用独立消费组，无法继承其他任务 的已提交位点。`EARLIEST` 从可读的最早位置开始，历史可能已被消费或已过期。`LATEST` 从末尾开始，会跳过此前积压。`SPECIFIC_OFFSETS` 仅按核对过的各分区绝对位置初始化。三种策略都须按原业务确认。禁止通过同名重建、改组或删建任务推断可安全接续。

按[常驻任务](../SKILL.md)准备完整 `config`。使用已发布的 Python 入口、`connectionScope: []`、`networkMode: "none"`。用 `kafka_topic_get` 核对输入 Topic 分区数。外层 `config.instances` 为正整数，不能超过输入分区数，流协议最多支持 4096 个分区。所有起点策略在保存和启动时都核对输入分区数。

例如，输入有 10 个分区时可设 `instances: 6`，不要求均分。实际并行度需结合分区流量、积压、脚本开销及[执行负载](../../overview/SKILL.md#执行负载)评估。提高实例数不会改变已核实的消费位置，也不能保证按比例提升吞吐。以下仅为虚构的 `config.kafka` 片段。

```json
{
  "inputTopic": "example.events.raw",
  "outputTopic": "example.events.items",
  "startPosition": "EARLIEST",
  "maxBatchMessages": 1000,
  "maxBatchBytes": 2097152,
  "batchWaitMs": 100
}
```

输入输出 Topic 不同，创建后两者与首次起点固定。输入扩分区时，最早和末尾策略仍按原规则确定起点，指定分区位点模式须补齐缺失分区。输出分区按输入分区号对输出分区数取余。输出分区数变化可能影响同一来源的顺序，需核对变更前后边界。每批 1–5000 条输入，字节上限 1024–4194304，最长凑批时间 1–5000 毫秒。限制同时生效，满批并不保证每秒能处理同样多的消息。脚本不接收 Kafka 认证信息，不另建客户端或提交位点。

## 按分区指定首次起点

新建时在 `resident_task_create` 的 `config.kafka` 填入完整配置。下面使用虚构的双分区示例。

```json
{
  "inputTopic": "example.events.raw",
  "outputTopic": "example.events.items",
  "startPosition": "SPECIFIC_OFFSETS",
  "clusterId": "example-cluster",
  "inputTopicId": "example-source-id",
  "outputTopicId": "example-target-id",
  "specificOffsets": [
    {"partition": 0, "offset": "0"},
    {"partition": 1, "offset": "9007199254740993"}
  ],
  "maxBatchMessages": 1000,
  "maxBatchBytes": 2097152,
  "batchWaitMs": 100
}
```

1. 用 `kafka_cluster_get` 取得 `clusterId`，用 `kafka_topic_get` 核对两个 Topic 的 `topic.id`，选择 offsets 并取全输入分区。须与快照身份一致，无法核实时停止。另两种策略省略三个身份字段和 `specificOffsets`。
2. 每个输入分区必须且仅能出现一次。分区号用整数。offset 是**下一条待读的位置，含该位置**，用无符号、无前导零的十进制字符串表示，范围 0 至 9223372036854775807。不得经浮点数转换。起点须在最早保留位置与当前末尾之间，允许等于末尾并等待新消息。
3. 迁移前按授权确认原消费者已停、最终事务与输出可信，再核对最新断点。已提交的下一条位置无需加一。旧快照不证明当前可安全接续，禁止重置位点或复用旧组。保存后用 `resident_task_get` 和 `resident_task_versions` 逐分区回读，再按独立授权启动。用 `resident_task_status` 的 `includePartitions` 查看首次起点和运行进度。
4. 重启、换版和重新分配均按已核实的提交进度继续。尚无提交的分区仍用已持久化的首次位置。缺失检查点或事务证据冲突时停止核对，不能回退到起点。扩分区须确认任务停止、实例全部退出，使用 `resident_task_update_checked` 按当前修订提交完整配置，仅追加新增分区位置。旧版若缺分区不可启用。操作结果不明按原请求核对，禁止重放。

## 编写批处理函数

执行器向托管入口提供 `platform_stream`。入口调用 `serve(transform_batch)`。每批收到按顺序排列的 `Record`，返回一个等长列表。每条输入对应一组 `bytes` 输出。空列表明确过滤，多条按组内顺序拆分。`None` 是空值记录，与 `b""` 分开处理。消息无效时按业务规则报错，不捕获异常后默默过滤。

- `value`、`key` 为字节串或 `None`。`headers` 为有序键值对，键为字节串，值可为 `None`，注意同名键。`meta` 包含 `topic`、`topic_id`、`partition`、`offset`、`timestamp_ms`。
- 执行器保留原业务键和普通 Header。来源头使用 `platform.source.` 前缀，后缀为 `topic`、`id`、`partition`、`offset`、`index`。原同名来源头被替换，序号从 0 开始。用来源 Topic 身份、分区、位点和输出序号逐条对账。
- 每批输出最多 40000 条、4 MiB。计算实际大小时还要考虑 Topic、键和 Header。每条输入和每条追加来源头后的输出均最多 128 个 Header。业务函数应保持纯计算，不写数据库、发通知、打印消息正文或记录凭据。Kafka 事务只覆盖平台托管的输出和消费位点，不回滚脚本的其他副作用。

[可独立运行的示例](../scripts/batch_example.py)将 UTF-8 JSON 中的字符串数组拆分为多条文本，显式过滤空值或 `skip=true` 的事件。用 `python3 batch_example.py --self-test` 在副本目录对合成输入做本地自测，不访问 Kafka。真实托管入口不要传这个自测参数。按业务契约重写过滤、异常与拆分逻辑，不能原样套用示例规则。

已有匹配版本 SDK 时，还可在隔离环境执行以下离线检查。只调用可信纯函数。`preview` 自身不连接 Kafka，会检查输出形状、条数和内容大小。它不会隔离用户函数的外部操作，也不能验证追加头之后的总大小、事务或真实下游。

```python
from batch_example import transform_batch
from platform_stream import Record, preview

rows = [Record(None), Record(b'{"items":["one","two"]}', key=b"demo")]
assert preview(transform_batch, rows) == [[], [b"one", b"two"]]
```

## 核对进度与吞吐

1. 用 `resident_task_get` 固定运行、活动配置、发布入口、实例数与 Topic。用 `resident_task_status` 传 `taskIds` 和 `includePartitions:true` 获取 `metrics.checkpoints`。保留 `observedAt`、`lastCommitAt`、`ready`。无观测、过期、缺分区或指标未就绪时注明未知。
2. 单实例的 `inputRate`、`outputRate` 与 `inputRate5m`、`outputRate5m` 分别统计最近至多 1 分钟和 5 分钟已提交的每秒条数。核对其他时间窗时，对比同一批实例尝试的两次观测。输入条数增量除以时间差是消息吞吐。各分区已提交位点增量之和除以时间差是位点推进速度。输出条数会受过滤和拆分影响。实例替换、计数重置、分区变化或采样间断时分段计算，避免将位点差直接当成消息条数。
3. 用 `kafka_topic_offsets` 查同一输入每分区末尾。消费组名为 `workspace.resident.<任务ID>`，核实组身份后用 `kafka_group_get` 对照提交和积压。净追赶速度等于已提交位点的推进速度减去末尾位点的增长速度。只有同一范围的观测有效且净值持续为正时，才按积压位点除以净值估算追平时间。没有新数据与有积压却没有提交分开报告。
4. 压测只在获准的隔离 Topic 和独立消费组上做。固定数据、分区、事务和资源口径，先验合成业务键、过滤、拆分、已提交输出及每分区顺序。目标消费端用 `read_committed` 核实。`kafka_message_sample_checked` 的样本可能含中止或未提交记录，不能作为提交证明。再比较单实例与多实例，说明热点分区、重平衡、资源占用和延迟。
5. Topic 身份变化、位点超出保留范围、提交回执丢失或退出未确认时，按原运行、实例和分区核实最后可靠进度。不能从失败、停机或空样本推断未写入。证据不足时保留缺口，不启动替代消费者。写入 Doris 的可见性另查[下游消费和导入](../../doris-imports/SKILL.md)。

积压与最近提交分开采样。查看 `lagObservedAt` 和分区的 `lagBase`、`end`，同一轮的末尾位点减去起算位点得到 `lag`。有提交时起算位点取采样时的已提交值，首次提交前使用已确定的起点。更新更快的 `committed` 可能已超过采样末尾，不将两者直接相减。多实例汇总给出最早的有效积压采样时间。采样失败、过期、归属变化或位点不全时不能按积压为零报告。

## 定位慢在哪一段

任务指标只加总每个槽位当前在运行且未失联的最新尝试。实例更换后计数可能下降。`observedAt` 取参与统计的最早观察时间，`lastCommitAt` 取最近一次提交时间。任务 `lag` 要求所有实例运行、就绪、观测新鲜、均有积压数据且分区不重叠。一个实例有提交不能证明其余分区都在推进。

- 用 `resident_run_get` 查实例的 `metrics.latency`，核实 `samples`。各阶段按最近最多 256 个已确认批次给出 P50、P95、P99 毫秒值。不能将多个实例或多个阶段的分位数直接相加或平均。
- `poll` 含等待首条消息的时间，低流量时要结合输入末尾增速判断。`transform` 含 Python 转换和进程间通信，`produce` 是写输出阶段，`commit` 含事务提交和进度落盘，`total` 看整批耗时。对比慢批、批量大小与热点分区，再决定调整方向。
- `inputBytes`、`outputBytes` 按压缩前的键、值和 Header 名称及值累计，输出含来源头，不含 Topic 和传输协议。不要据此推断网络带宽。`rebalances` 统计本实例首次加入之后再次收到分配的次数，同一轮可影响多个实例。

例如，合成测试中 60 秒收到 48000 条已提交输入，每秒处理 800 条。若同窗已提交位点推进 48000、末尾推进 12000，则净追赶速度为每秒 600 个位点。剩余 360000 个位点在该速度维持时约需 10 分钟。仅凭每秒不足 1000 条不能判断是否遇到限速，应同时报告分区积压趋势和各阶段耗时。

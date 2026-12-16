---
name: prod-data-platform-data-etl
description: 线上：在数据开发平台将 Kafka 消息映射、过滤或拆分后写入 Kafka，配置和预览 Bloblang、核对位点及重放风险。写入 Doris 需另外配置消费端。
---

**当前环境：线上。** 只有用户对当前任务明确要求连接线上时才使用 `prod-data-platform` 对应的 MCP 工具，不混用测试服。环境不明确时先询问。只读授权不含写入。线上删除须先说明目标、影响和恢复限制，取得明确确认。

# 数据 ETL

本模块从 Kafka 读、向 Kafka 写。先核实输入样本代表哪些事件、消费起点、过滤与多输出规则、目标 Topic 和下游契约。要入 Doris 时，另查[消费作业](../doris-imports/SKILL.md)并[按每个路由核对目标结构](../development-standards/references/table-mapping.md)。

查找工具、确认要求或必填参数时，按需查[本模块工具表](references/tools.md)。已收到发送回执但下游缺行时，见[逐段核对](#从-kafka-核对到-doris)。

`data_etl_task_list` 仅列状态，读配置用 `data_etl_task_get`。仅 UTF8，输入和输出 Topic 必须不同。每批 1 至 5000 条输入，等待 0 至 30000 毫秒。用已保存修订预览 1 至 128 条消息，预览输入与输出各限 1 MiB。首次启动后输入 Topic 和 EARLIEST / LATEST 起点固定。`data_etl_run_replay` 从核实的位点创建新运行，可能重复，不能当成任意时间回拨。

多项关联业务操作或单项高风险操作（含线上删除）先按[任务方案与高风险操作确认](../task-planning/SKILL.md)核对影响并取得明确认可。已批准的同一方案无需逐步重复确认。

规划、新建或改造 ETL 任务及其数据链路时，先读取[多项目数据开发规范](../development-standards/SKILL.md)。原有 Topic 保留真实名称及配置。

涉及业务数据或资源用途时，按[业务知识工作流](../knowledge/SKILL.md)优先检索，并按该技能主动记录符合条件的长期业务逻辑。

先通过宿主发现本次操作对应的 `data_etl_*` 工具，并以工具实际 schema 为准。若工具未发现，按连接排查流程核对服务端及插件版本，不改用自建 Kafka 客户端绕过平台业务规则。Bloblang 版本的 `transformConfig` 描述应明确写有 Bloblang；旧版自定义规则也使用同名字段，仅看到字段名不能证明服务已升级。若 schema 不明确，先核对服务发布状态；更新后开启新会话。插件更新不代表平台服务已经升级。

任务读取部署配置的同一 Kafka 集群中的一个输入 Topic，在隔离子进程中用内嵌 Bloblang 解析和转换，输出到另一个 Topic。先核对 `deliveryMode`：`AT_LEAST_ONCE` 为吞吐优先、故障恢复可能重复；`KAFKA_TRANSACTIONAL` 在同一 Kafka 集群内原子提交输出消息和输入消费位点。两种模式都只消费 `read_committed` 可见的输入记录；`LATEST` 在首次启动和确认的新增分区上固定当时的 high watermark，固定时尚未提交、之后才提交且位点低于起点的输入记录会被跳过；需要这些历史记录时改用 `EARLIEST` 或其他任务。先用 Kafka 管理技能核对集群、Topic、首次消费位置、事务能力和保留范围；输入与输出 Topic 不得相同。用户不配置消费组或 Kafka 凭据。

`transformConfig` 是 Bloblang 映射的 UTF-8 **文本字符串**，最多 512 KiB。创建或更新时也可用 `transformConfigFile` 传**当前工作区内的相对路径**，并与 `transformConfig` 二选一。已安装并信任的插件 `PreToolUse` 钩子会在操作带 `confirmed:true` 时读取普通 UTF-8 文件，拒绝绝对路径、工作区越界、符号链接、空文件、超限文件和无效 UTF-8；随后先把正文写入 `transformConfig`、删除文件字段，再发送远端 MCP。大映射优先使用该方式，不把整段文件复制进聊天；正文不会成为模型生成的工具参数，但仍会经过本地传输和网络发送，不得把秘密文件用于此方式。钩子未执行时平台会返回 `local_file_input_unresolved`，应提示用户启用并信任插件钩子后开启新会话，不能改用临时 HTTP 客户端。输入 Kafka Value 在 `this.raw`，可信 Kafka 位置在 `this.meta.topic`、`this.meta.partition`、`this.meta.offset`，Offset 始终为十进制字符串。`root` 返回字符串或 UTF-8 字节时产生一条输出，返回字符串数组时按顺序产生最多 64 条输出，返回空数组或 `deleted()` 时过滤。每批最多 40,000 条输出。平台将每个结果原样发送，不拼接、解析或验证 `表名|JSON`；使用多输出时应由映射通过 `enumerated()` 自行生成从 0 开始的 `source_output_index`。Doris 目标表、字段类型和 Routine Load 作业须另行核对；动态表不支持列映射。平台不创建表、不验证消息是否为 Doris 格式，也不保证 Doris 入库成功。新增事件时修改 Bloblang 中的事件判断、目标表与映射；历史自定义 JSON 规则及 ETL JavaScript 不能执行，需要另存为 Bloblang 配置。

转换语法参考 [Bloblang 官方教程](https://warpstreamlabs.github.io/bento/docs/guides/bloblang/walkthrough/)、[方法](https://warpstreamlabs.github.io/bento/docs/guides/bloblang/methods/)和[函数](https://warpstreamlabs.github.io/bento/docs/guides/bloblang/functions/)。平台内嵌 Bento v1.18.0，只开放受限函数和方法，官方文档的其他能力不一定可用。Doris 消息格式及作业参数参考 [CREATE ROUTINE LOAD 手册](https://doris.apache.org/zh-CN/docs/4.x/sql-manual/sql-statements/data-modification/load-and-export/CREATE-ROUTINE-LOAD/)，并核对实际 Doris 版本。

创建、解释、修改或排查转换配置时，先读取随插件提供的[Bloblang 使用方法与示例](references/configuration.md)：包含三种输入的完整映射及输入输出、新增事件、MCP 保存与预览、限制和官方资料。该资料无需访问平台源码或互联网。

`root` 的每个数组元素必须是字符串或 UTF-8 字节；任一元素非法、超过 64 条或累计超限时整个批次失败，不发送部分输出。Bloblang 可读取可信 Topic、分区和 Offset，但不能读取或改写 Kafka Key、Headers；`PRESERVE` 由平台把原 Key 和 Headers 复制到每条输出，`DROP` 不保留。未知事件不会自动报错，应在映射中明确使用 `throw()`。时间转换只开放带显式布局和 IANA 时区的纯 `ts_format`；迁移统一使用 `2006-01-02 15:04:05` 和 `Asia/Shanghai`，不得使用 `now()`、当前时间戳或依赖运行进程时区。单条输入或输出最多 256 KiB，整批输出最多 4 MiB；消息和映射还受输入帧、内存及超时限制。

保存前与用户核对输入样本、各事件目标表、字段映射、Topic、消费起点、交付模式、批次及重复影响。`data_etl_task_create` 传 32 位小写十六进制随机 `requestId`、`config:{name,inputTopic,outputTopic,encoding:"UTF8",startPosition:"EARLIEST"|"LATEST",metadataMode:"PRESERVE"|"DROP",deliveryMode:"AT_LEAST_ONCE"|"KAFKA_TRANSACTIONAL",maxBatchMessages,batchWaitMs,transformConfig|transformConfigFile}` 和 `confirmed:true`；两个映射字段必须二选一。`maxBatchMessages` 为 1–5000，`batchWaitMs` 为 0–30000 毫秒，从收到首条消息起计时，0 表示不等待。`DROP` 会丢弃输入 Key 和 Header，只有用户明确选择时才使用。更新可用 `data_etl_task_patch` 传 `id`、最新 `revision`、新 `requestId`、`confirmed:true` 和仅包含待改字段的 `patch`；`patch.transformConfigFile` 与 `patch.transformConfig` 同样互斥。省略字段保留原值，显式零值照常保存。保存形成新配置版本，运行继续使用原版本。`data_etl_preview` 传已保存任务 `id`、`revision` 和用户授权的 `messages` 数组，每项显式提供 `value`（字符串或 null），可选 `topic`、`partition` 和字符串 `offset`；Bloblang 转换不接受 null 作为输入。预览不写输出 Topic、不推进正式位点。不要把直接向生产 Topic 发送样本当成预览。

`data_etl_start_checked` 传任务 `id`、已核对的 `expectedRevision`、新 `requestId` 和 `confirmed:true`；`data_etl_stop_checked` 同样传任务 `id`，并用 `expectedRunId` 固定已核对的当前运行。配置或运行变化时重新读取核对。受理不等于已开始消费或已经停止，轮询优先用不含转换配置的 `data_etl_task_status`，并用 `data_etl_run_list` / `data_etl_run_get` 按运行事实及观察时间核对。需要查看位点或积压时，可用任务 `id` 作为 `kafka_group_list` 的 `keyword`，再用实际返回的消费组 `id` 调用 `kafka_group_get` 并结合输入 Topic 核对；不要按任务名称猜消费组名称，列表为空也不能证明任务已停止。应用新版本前先停止并确认旧执行结束；首次启动后不能更改输入 Topic 或首次消费位置。`AT_LEAST_ONCE` 在整批输出确认后提交输入位点，故障恢复可能重复；`KAFKA_TRANSACTIONAL` 在 Kafka 内以事务同成同败提交输出和位点，事务结果不明时保留待核对。异常消息、消费位点丢失、Topic 重建或旧执行者状态不明时不自动跳过或重置起点。正常成功批次不写 MySQL 批次账本，运行详情通过低频心跳和处理计数观察；MySQL 保存首次固定起点、确认干净退出时的各分区已提交位点快照和未知运行事实。干净停止后再次启动会先核对 Topic、专用消费组和各分区快照；位点缺失、变化或与快照不一致时拒绝自动续跑并保留核对入口。运行中重平衡先结束在途批次，再使用进程内最近确认的位点与 broker 核对，不因启动快照陈旧而否定已确认进度。Kafka 已提交位点是权威；首次固定起点后没有可消费消息而干净停止时，保存“无已提交位点 + 已固定起点”，再次确认仍无位点即可从固定起点继续。

删除前先用 `data_etl_task_status` 核对任务 ID、修订、期望和观测状态及当前运行。仅为取得修订或轮询时不要用会返回完整映射的 `data_etl_task_get`。需要确认输入输出 Topic 时可查任务列表，只有需要检查映射且获授权时再读完整配置。说明停止供数的影响，停止与删除分别列入方案。若仍在运行，不得未经批准先停。曾经启动时核对最新运行已结束、`workerStopped` 和待核对批次，检查分页。无法确认时停止删除。

取得删除确认且任务已停止、无当前运行或待核对批次后，传 `id`、已核对的 `revision`、新 `requestId` 和 `confirmed:true` 调用 `data_etl_task_delete`。任务从列表移除，运行和审计历史保留，Kafka Topic、消息及消费组不删除。不要承诺恢复原任务。结果未知用 `data_etl_request_get` 查原 `requestId`，不重复删除。

后台执行需要预先绑定启用的 SERVICE 主体；如未配置，请管理员在管理端“数据开发 → 定时任务 → 后台执行设置”中创建或绑定，插件不管理该主体。启动不可用也可能是 Kafka 或转换运行环境未就绪，应根据实际状态排查。支持此设置的服务可用 `PLATFORM_DATA_ETL_MAX_RUNNING` 设置同时执行上限（默认 4，范围 1–32）；以各环境实际版本和配置为准。达到上限时已受理的任务可能等待执行，须观察运行状态和处理进度；转换子进程执行并发及队列与数据接口等能力共享，应同时评估资源和影响。

每次新命令预先记录稳定请求身份。响应丢失时以 `data_etl_request_get` 按原 `requestId` 查询同一操作者的原事实，核对返回的动作并查看关联运行；查询不到或证据不足不等于未执行，不得换身份重发。仅要求查看时止于读取原请求、运行及批次。向用户说明核对后可能恢复消费的影响，获得授权后才使用 `data_etl_run_reconcile`，传原运行 `id`、新 `requestId` 和确认；受理核对不等于已经确认 Kafka 结果，也不会自动重发旧输出。若任务期望状态仍为 `RUNNING` 且核对确认完成，原运行会重新排队并继续消费、产生新输出；仅希望核对并保持停止时，应先经用户授权对原运行提交停止意图，再核对。仅在授权范围内读取转换配置和样本，不在普通日志、审计或错误中复制配置、消息或凭据。需要 Kafka 到 Doris 的 Routine Load 时转交 `prod-data-platform-doris-imports`，该能力独立于 ETL 转换。

结果未知时，先在 `data_etl_run_get` 核对原运行的 `workerStopped` 和 `pendingBatches`；`pendingHasMore:true` 时通过 `data_etl_run_batches` 分页并核对 `runId`。批次 offset 是十进制字符串，`UNKNOWN_OUTPUT` 表示输出结果待核对，`UNKNOWN_OFFSET` 表示位点提交待核对，`UNKNOWN_TRANSACTION` 表示 Kafka 事务提交或中止待核对。如已获上述核对授权，使用 `data_etl_run_reconcile` 核对原 Kafka 位点；核对使用稳定 OffsetFetch 语义，原运行使用事务时先按原 transactional ID 执行 producer fencing。无法确认、协议不支持稳定位点或超时都保持待核对，不把调用成功当成本地提交事实。不能确认完成时，先确认任务期望状态为 `STOPPED`、旧执行者已停止且 `reconcileRequested=false`。新关联运行使用任务当前修订的转换配置、输出 Topic 和交付模式，不一定与原运行相同；读取并展示新旧版本差异，向用户说明可能重复及输出变化。用户明确接受后，`data_etl_run_replay` 传原运行 `id`、新 `requestId`、任务当前 `revision`、`acknowledgeDuplicates:true` 与 `confirmed:true`。平台核验旧执行者、Topic 身份和消费起点，新消费者加入后还会复核位点；不满足条件则保留待核对。原运行没有批次行时，只要旧执行者已确认停止且位点仍有效，也可在明确接受重复后创建关联的新运行；位点缺位、过期或 Topic 重建可能丢数，不能仅凭接受重复放行。旧运行和异常恢复事实保留原记录，不直接重发旧输出缓冲。新命令响应丢失时仍按其原 `requestId` 查询。

映射校验、转换、资源限制等明确失败按原错误码处理。`data_etl_session_stop_unknown` 表示原 Kafka 客户端停止未确认，先查原运行和进程。输出、位点或事务未确认时分别检查对应范围。已有事务或位点风险未排除前不得重发消息或推进消费位置。

## 从 Kafka 核对到 Doris

只核对授权范围内的原事实。每步记录环境、对象标识、观测时间和证据。遇到缺口就说明最后能确认的环节及下一步所需证据。直连 Routine Load 时跳过 ETL。

1. **Broker 接收**。从发送回执取 Topic、分区和 offset。回执丢失时按 [Kafka 原尝试](../kafka/SKILL.md) 核对。`kafka_topic_offsets` 分别查该分区 EARLIEST 和 LATEST，后者是末尾的下一位置。已超出保留范围或无法确认 Topic 身份时，不能从当前消息推断原事件。
2. **输入与 ETL**。核实配置的输入、输出 Topic、任务修订和运行 ID。`kafka_group_get` 读取实际输入消费组的 `partitions`，按同一 Topic 和分区核对 `committed`。这是下次读取位置。`data_etl_run_get` 检查消息、过滤和输出计数、异常及心跳。`data_etl_run_batches` 按页核对原运行尚未完成的分区范围，区分输出、位点与事务待确认。没有异常批次不能证明某条消息已写出。新旧修订不同时不得拿当前配置替代原配置。
3. **输出与下游消费**。一条输入可过滤、生成一条或多条输出。只有业务键或映射保留的来源坐标等证据才能关联输入与输出，禁止跨 Topic 直接比较 offset。核对实际输出 Topic、分区及下游进度。样本可能含未提交记录，不能据此证明事务已提交。`doris_routine_load_list` 按库确认作业 ID、Topic、状态、进度和错误行数，`doris_routine_load_tasks` 核对原作业的任务与事务。进度口径不清时不要套用消费组规则。
4. **目标可见**。确认多表路由、过滤条件、目标库表、时间窗及唯一键合并规则。用 `doris_sql_query` 按业务键或已保留的来源标识核对最少必要结果。累计写入数量、任务处于 RUNNING、事务已提交均不足以证明某条记录当前可见。
5. **决定是否恢复**。若只是下游落后，先追踪原位点和任务。若需重放，核实旧执行者、起点、配置变化、重复输出与目标去重能力，取得明确授权后再按原运行的核对与重新消费流程处理。不能自动重发、改位点、停作业或重建。

例如发送回执为分区 2、offset `"105"`，已核实的输入组下一位置仍为 `"102"`。可确认 Broker 已接收，当前组的已提交进度尚未覆盖该消息。不能推断 ETL 尚未读取或目标已入仓。若下一位置变为 `"106"` 但没有输出关联证据，继续核实过滤与输出，仍不能认定 Doris 写入成功。

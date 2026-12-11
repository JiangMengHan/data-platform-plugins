---
name: prod-data-platform-data-etl
description: 线上：通过数据开发平台配置、预览和管理 Kafka 输入输出之间的持续消息处理任务。
---

**当前环境：线上。** 只有用户对当前任务明确要求连接线上时才使用 `prod-data-platform` 对应的 MCP 工具；不混用测试服，未明确时先询问。

# 数据 ETL

需要多项关联业务操作共同完成当前任务时，先遵循[多操作任务的方案与确认](../task-planning/SKILL.md)，澄清需求、统一展示详细方案并取得用户明确认可后再执行；制定方案所需的只读核对按该技能处理。

规划或新建 ETL 任务及其数据链路时，先读取[多项目数据开发规范](../development-standards/SKILL.md)；原有 Topic 保留真实名称及配置。

涉及业务数据或资源用途时，按[业务知识工作流](../knowledge/SKILL.md)优先检索，并按该技能主动记录符合条件的长期业务逻辑。

先通过宿主发现本次操作对应的 `data_etl_*` 工具，并以工具实际 schema 为准。若工具未发现，按连接排查流程核对服务端及插件版本，不改用自建 Kafka 客户端绕过平台业务规则。

任务读取部署配置的同一 Kafka 集群中的一个输入 Topic，执行平台保存的 JavaScript 脚本，输出到另一个 Topic。创建任务时核对 `deliveryMode`：`AT_LEAST_ONCE` 为吞吐优先、故障恢复可能重复；`KAFKA_TRANSACTIONAL` 在同一 Kafka 集群内原子提交输出消息和输入消费位点。两种模式都只消费 `read_committed` 可见的输入记录，已中止事务的消息不会进入脚本。`LATEST` 在首次启动和确认的新增分区上固定当时的 high watermark；固定时尚未提交、之后才提交且位点低于起点的输入记录会被跳过，需要这些历史事务记录时改用 `EARLIEST` 或其他任务。先用 Kafka 管理技能核对集群、Topic、首次消费位置、事务能力和保留范围；输入与输出 Topic 不得相同。脚本不能访问 Kafka、数据库、网络、文件系统或凭据，用户不配置消费组或 Kafka 凭据。

每条输入消息都会新建 JavaScript 运行时并重新执行脚本，全局变量不会跨消息保留，不能用于跨消息计数、去重或聚合。脚本使用同步 `process(message)`，`message.value` 是完整 UTF-8 文本或 Kafka null，返回 `[{ value: "..." }]` 或 `[{ value: null }]`；空数组表示明确过滤，可返回多条，null 与空字符串不同。脚本可读取可用的 `topic`、`partition` 和字符串 `offset`，不能访问或修改 Key 和 Headers。`PRESERVE` 由平台将输入 Key 和 Headers 原样带给每条输出，保留重复 Header 和二进制值。输出 Value 完全由脚本生成，平台不添加表名前缀、不改写 JSON，也不理解 Doris 下游格式。非法 UTF-8、脚本错误和无效返回必须阻断，不能用替换字符或空结果伪装成功。JavaScript 的 `JSON.parse` 和 Number 不保证大整数或高精度小数无损，有精度要求时设计为文本并验证。

保存前与用户核对脚本、Topic、消费起点、交付模式、批次及重复影响。`data_etl_task_create` 传 32 位小写十六进制随机 `requestId`、`config:{name,inputTopic,outputTopic,encoding:"UTF8",startPosition:"EARLIEST"|"LATEST",metadataMode:"PRESERVE"|"DROP",deliveryMode:"AT_LEAST_ONCE"|"KAFKA_TRANSACTIONAL",maxBatchMessages,batchWaitMs,script}` 和 `confirmed:true`；`maxBatchMessages` 为 1–5000，`batchWaitMs` 为 0–30000 毫秒，从收到首条消息起计时，0 表示不等待，数量或时间任一达到即处理。消息字节上限及分区可能使实际处理批次更小。单条 Value 最多 256 KiB、单条输入最多 64 条输出、最多 128 个 Header，并受批次 4 MiB 等预算约束；单条或输出超限会阻断处理，不只是缩小批次。预览每次 1–128 条、输入合计最多 1 MiB。`DROP` 会丢弃输入 Key 和 Header，只有用户明确选择时才使用。更新可用 `data_etl_task_patch` 传 `id`、最新 `revision`、新 `requestId`、`confirmed:true` 和仅包含待改字段的 `patch`；省略字段保留原值，显式零值照常保存。保存形成新配置版本，运行继续使用原版本。`data_etl_preview` 传已保存任务 `id`、`revision` 和用户授权的 `messages` 数组，每项显式提供 `value`（字符串或 null），可选 `topic`、`partition` 和字符串 `offset`；预览不写输出 Topic、不推进正式位点。不要把直接向生产 Topic 发送样本当成预览。

`data_etl_start_checked` 传任务 `id`、已核对的 `expectedRevision`、新 `requestId` 和 `confirmed:true`；`data_etl_stop_checked` 同样传任务 `id`，并用 `expectedRunId` 固定已核对的当前运行。配置或运行变化时重新读取核对。受理不等于已开始消费或已经停止，轮询优先用不含脚本的 `data_etl_task_status`，并用 `data_etl_run_list` / `data_etl_run_get` 按运行事实及观察时间核对。需要查看位点或积压时，可用任务 `id` 作为 `kafka_group_list` 的 `keyword`，再用实际返回的消费组 `id` 调用 `kafka_group_get` 并结合输入 Topic 核对；不要按任务名称猜消费组名称，列表为空也不能证明任务已停止。应用新版本前先停止并确认旧执行结束；首次启动后不能更改输入 Topic 或首次消费位置。`AT_LEAST_ONCE` 在整批输出确认后提交输入位点，故障恢复可能重复；`KAFKA_TRANSACTIONAL` 在 Kafka 内以事务同成同败提交输出和位点，事务结果不明时保留待核对。异常消息、消费位点丢失、Topic 重建或旧执行者状态不明时不自动跳过或重置起点。正常成功批次不写 MySQL 批次账本，运行详情通过低频心跳和处理计数观察；MySQL 保存首次固定起点、确认干净退出时的各分区已提交位点快照和未知运行事实。干净停止后再次启动会先核对 Topic、专用消费组和各分区快照；位点缺失、变化或与快照不一致时拒绝自动续跑并保留核对入口。运行中重平衡先结束在途批次，再使用进程内最近确认的位点与 broker 核对，不因启动快照陈旧而否定已确认进度。Kafka 已提交位点是权威；首次固定起点后没有可消费消息而干净停止时，保存“无已提交位点 + 已固定起点”，再次确认仍无位点即可从固定起点继续。

删除任务前先确认已停止、执行者已结束且没有待核对的批次；使用 `data_etl_task_get` 获取最新 `revision`，经用户确认后调用 `data_etl_task_delete`，传 `id`、`revision`、新 `requestId` 和 `confirmed:true`。任务从列表移除，运行和审计历史保留，Kafka Topic、消息及消费组不删除。结果未知时用原 `requestId` 查询，不重复发起删除。

后台执行需要预先绑定启用的 SERVICE 主体；如未配置，请管理员在管理端“数据开发 → 定时任务 → 后台执行设置”中创建或绑定，插件不管理该主体。启动不可用也可能是 Kafka 或脚本运行环境未就绪，应根据实际状态排查。支持此设置的服务可用 `PLATFORM_DATA_ETL_MAX_RUNNING` 设置同时执行上限（默认 4，范围 1–32）；以各环境实际版本和配置为准。达到上限时已受理的任务可能等待执行，须观察运行状态和处理进度；脚本执行并发及队列与数据接口等能力共享，应同时评估资源和影响。

每次新命令预先记录稳定请求身份。响应丢失时以 `data_etl_request_get` 按原 `requestId` 查询同一操作者的原事实，核对返回的动作并查看关联运行；查询不到或证据不足不等于未执行，不得换身份重发。需要核对时使用 `data_etl_run_reconcile`，传原运行 `id`、新 `requestId` 和确认；受理核对不等于已经确认 Kafka 结果，也不会自动重发旧输出。若任务期望状态仍为 `RUNNING` 且核对确认完成，原运行会重新排队并继续消费、产生新的输出；仅希望核对并保持停止时，应先经用户授权对原运行提交停止意图，再核对。仅在授权范围内读取脚本和样本，不在普通日志、审计或错误中复制脚本、消息或凭据。需要 Kafka 到 Doris 的 Routine Load 时转交 `prod-data-platform-doris-imports`，该能力独立于 ETL 脚本。

结果未知时，先在 `data_etl_run_get` 核对原运行的 `workerStopped` 和 `pendingBatches`；`pendingHasMore:true` 时通过 `data_etl_run_batches` 分页并核对 `runId`。批次 offset 是十进制字符串，`UNKNOWN_OUTPUT` 表示输出结果待核对，`UNKNOWN_OFFSET` 表示位点提交待核对，`UNKNOWN_TRANSACTION` 表示 Kafka 事务提交或中止待核对。先用 `data_etl_run_reconcile` 核对原 Kafka 位点；核对使用稳定 OffsetFetch 语义，原运行使用事务时先按原 transactional ID 执行 producer fencing。无法确认、协议不支持稳定位点或超时都保持待核对，不把调用成功当成本地提交事实。不能确认完成时，先确认任务期望状态为 `STOPPED`、旧执行者已停止且 `reconcileRequested=false`。新关联运行使用任务当前修订的脚本、输出 Topic 和交付模式，不一定与原运行相同；读取并展示新旧版本差异，向用户说明可能重复及输出变化。用户明确接受后，`data_etl_run_replay` 传原运行 `id`、新 `requestId`、任务当前 `revision`、`acknowledgeDuplicates:true` 与 `confirmed:true`。平台核验旧执行者、Topic 身份和消费起点，新消费者加入后还会复核位点；不满足条件则保留待核对。原运行没有批次行时，只要旧执行者已确认停止且位点仍有效，也可在明确接受重复后创建关联的新运行；位点缺位、过期或 Topic 重建可能丢数，不能仅凭接受重复放行。旧运行和异常恢复事实保留原记录，不直接重发旧输出缓冲。新命令响应丢失时仍按其原 `requestId` 查询。

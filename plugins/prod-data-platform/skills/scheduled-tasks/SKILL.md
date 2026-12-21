---
name: prod-data-platform-scheduled-tasks
description: 线上：在数据开发平台配置数据通知、跨库对账、日报和异常告警，安排普通数据同步、同库搬数或汇总、复杂脚本任务。选择任务类型，区分前置查询取参和导入前后步骤，核对来源列、Doris 顺序列和写入影响，管理任务分组、批量移组，创建、启停、改版或删除任务，查明任务失败原因、只读对账、按获批方案补齐缺失数据。
---

**当前环境：线上。** 只有用户对当前任务明确要求连接线上时才使用 `prod-data-platform` 对应的 MCP 工具，不混用测试服。环境不明确时先询问。只读授权不含写入。线上删除须先说明目标、影响和恢复限制，取得明确确认。

# 平台定时任务

涉及字段来源、加工规则、条件依赖或版本绑定时，将[数据血缘](../lineage/SKILL.md)纳入开发和验收。变更生效后主动查重、创建或更新并双向复查，无需用户另行提醒。

带前置查询的任务使用接口契约返回的对外参数。前置在步骤执行时取值，未命中时不发起目标写入。详见[前置查询取参](../apis/references/pre-query.md)。

查询结果触发消息用 `DATA_NOTIFICATION`，详见[数据通知](references/data-notice.md)。

先判断谁在搬数据。平台逐行搬到目标表用 `DATA_IMPORT`，让数据库执行已发布写语句用 `API_EXECUTE`，运行脚本用工作空间任务。涉及表间写入时先[比对两端结构与实际投影](../development-standards/references/table-mapping.md)，再设来源、窗口、重跑和对账方式。

查找工具、确认要求或必填参数时，按需查[本模块工具表](references/tools.md)。

`scheduled_task_source_candidates` 找已开放的原始行接口，`data_api_import_candidates_snapshot` 可按快照续查。快照有效期 2 分钟，翻页复核当页，过期后重查。候选不读取业务行。每个来源在实际读取时再次检查结构。后续来源失败时，先前批次可能已提交。导入静态值合计、各步参数对象合计和单个规范化参数对象各限 1 MiB。新版运行快照只保存一份字节完全相同的参数，应用默认值后内容不同的分别保留。加密前的实际封装上限为 8 MiB，旧服务可能仍限 1 MiB。正常传入精确参数。若受理时报大小超限，核对所指阶段、实际字节和上限，再按业务范围拆分，不删字段或改变精度。

多项关联业务操作或单项高风险操作（含线上删除）先按[任务方案与高风险操作确认](../task-planning/SKILL.md)核对影响并取得明确认可。已批准的同一方案无需逐步重复确认。

规划、新建或改造定时任务及其数据链路时，先读取[多项目数据开发规范](../development-standards/SKILL.md)。已有资源不因规范不符而改名或迁移。

涉及业务数据或资源用途时，按[业务知识工作流](../knowledge/SKILL.md)优先检索，并按该技能主动记录符合条件的长期业务逻辑。

## 选择执行方式

新建时按[定时任务选型](../development-standards/SKILL.md#定时任务选型)选择。普通同步优先定时导入，同库搬数和汇总优先 SQL 接口执行，原生能力无法处理的复杂业务或跨系统交互再用工作空间脚本。不要为处理一次失败自动切换执行方式。

使用 `scheduled_task_list` 时，`taskType` 可选 `DATA_IMPORT`（数据导入）、`API_EXECUTE`（接口执行）、`DATA_NOTIFICATION`（数据通知）或 `WORKSPACE_SCRIPT`（工作空间脚本）。可与 `keyword`、`enabled` 组合，服务端先筛选再分页。不限类型时省略该字段。

先通过宿主发现 `scheduled_task_types` 和本次操作对应的 `scheduled_task_*` 工具，并以实际工具 schema 为准。数据通知、接口执行、工作空间脚本与数据导入使用不同的创建、更新和运行工具，共享任务启停及运行记录。若缺少相应工具，按连接排查流程核对服务端及插件版本。

`scheduled_task_worker_status({})` 由管理员只读查询 Worker 的心跳、状态、各能力就绪情况和已登记活动运行数。`starting` / `draining` / `stopped` 可能暂时不受理新运行；结合 `online`、`heartbeatAt` 和对应运行记录判断，旧心跳不证明旧进程已停止，也不证明任务完成。按[执行负载](../overview/SKILL.md#执行负载)核对等待与压力。导入批次的并发随 Worker 负载和目标连接的提交耗时、失败情况调整。提交前可能处于 `waiting_commit`，等待会受本次运行取消和超时约束。已发送或结果未知的批次不自动重发。请求结果未知先按原请求 ID 核对，不盲目重发。

数据通知任务单独配置渠道。其他任务的运行通知默认关闭。只有用户在创建或更新时明确要求，才传 `notifyMode`（`SUCCESS` / `FAILURE` / `ALWAYS`）和 `notifyChannelIds`；`FAILURE` 仅按运行失败通知，主动取消不通知。投递结果单独查看。渠道先用 `notification_channel_list` 读取并确认启用；更新时使用 `scheduled_task_api_update_safe`、`scheduled_task_update_safe` 或 `scheduled_task_workspace_update_safe`：同时省略通知模式和渠道时保留当前配置，明确传 `notifyMode: NONE` 才关闭。通知渠道与投递核对见 `prod-data-platform-notifications`。

### 分组与批量整理

四类任务共用一级分组。分组只用于组织和检索，不改变权限、调度或运行。五个分组工具默认关闭，未发现时请超级管理员核对本环境的开放策略。

- 用 `scheduled_task_group_list` 按名称分页查询分组 ID、修订和当前任务数。用 `scheduled_task_list` 的 `groupId` 筛选该组，或用 `ungrouped=true` 只查未分组，两者互斥。均省略时不限分组。可叠加名称、类型及启停状态。定位后核对任务 ID、`revision` 和 `membershipRevision`。
- 用 `scheduled_task_group_create` 创建唯一名称（1 至 100 字符，保留“全部分组”和“未分组”）。用 `scheduled_task_group_rename` 或 `scheduled_task_group_delete` 时指定分组 `id` 和最新 `revision`。只可删除没有当前任务的组，已删除任务在原组消失后恢复到未分组。
- 新建任务可传 `groupId`。修改任务时省略会保留原分组，显式更换或清空时同时传该任务的 `membershipRevision`，清空用空字符串。只整理分组时用 `scheduled_task_group_move_checked`，无需重存任务配置。先收集并核对全部目标再变更，以免翻页时漏选。每批 1 至 100 个不同任务，`tasks` 逐项提供 `taskId`、`revision` 和 `membershipRevision`。指定目标 `groupId` 和 `groupRevision`，移回未分组只传 `ungrouped=true`。任一冲突整批不生效，跨批独立。移组后重新读取归属修订。
- 所有分组命令需明确确认并传 `confirmed=true` 和新的 32 位小写十六进制 `requestId`。提交结果未知用 `scheduled_task_request_get` 按本人原编号和动作 `scheduled_task.group_create`、`scheduled_task.group_rename`、`scheduled_task.group_delete` 或 `scheduled_task.group_move` 核对。维护回执含 `groupId`，移组回执含 `batchId`。查无回执保持未知，禁止重放。
- `scheduled_task_group_not_found` 刷新重选，`scheduled_task_group_name_exists` 更换名称，`scheduled_task_group_not_empty` 核对剩余任务，`scheduled_task_group_conflict` 重新读取分组及任务并核对变更范围。

### 任务名称

数据导入、接口执行、数据通知和工作空间脚本四类任务的 `name` 均使用简洁易识别的中文，尽量控制在 10 个字以内。用业务对象加动作，如“游戏订单导入”“每日充值汇总”“短信账号同步”。不要直接复制英文表名、接口编码或脚本文件名。多项目重名时用中文简称区分。编辑已有任务时，用户未要求改名就保留原名。

## 先报告运行结论

遇到失败、超时、停在某一步或数据缺失，直接按[失败定位、只读对账与补数流程](../recovery/references/import-failures.md)处理。先查证据，数据已齐就报告无需补数。有缺口先列补数方案，获用户明确授权后只补仍缺失的记录。只查看问题时不触发新运行。

失败表示本轮未完成交付或未能确认全部必要效果。历史失败不阻止下一轮正常调度。每轮使用自己的时间窗，不自动重跑失败的那一轮。追加表、固定范围和滚动窗口仍有重复风险。已停用、依赖变化、实际占用或权限不足仍可导致本轮未执行。

- 首先报告实际运行状态。`succeeded` 报告成功，`failed` 说明失败步骤、可公开的 `errorMessage` 或 `errorCode`、已生效范围与处理办法。`canceled` 表示已取消，之前的提交仍可能生效。`pending`、`running` 分别报告排队中、运行中。触发受理只说明进入队列。
- 有运行 ID 就查 `scheduled_task_run_get`。查导入详情时，`scheduled_task_import_evidence` 的 `runPhase` 也可提供本次观察的状态。缺失或观测不一致时查原运行。刷新失败单独说明，不覆盖已确认的结论。明确失败无需人工确认。
- 中断后查看 `scheduled_task_api_steps` 或 `scheduled_task_import_evidence` 的 `interruption` 提示。它按第 1 步起算，步骤 `index` 从 0 开始。以实际回执分别列出已成功、明确失败、未发送和缺少回执的范围。若第 20 步失败，前 19 步可能已写入。先核对第 20 步的批次，再只为确认安全的缺口制定补数方案。Worker 失联、缺少记录、缺少影响行数均不能证明未生效。
- 若 `steps[].errorCode=data_import_pre_query_empty`，该步前置无匹配，未打开主来源，无读取回执是预期结果。按步骤查看其他来源和后续操作，不把本步当成主 SQL 已读 0 行。
- 来源完整、`sourceRows="0"`、`batchCounts.total=0`、`writeEffect=not_sent` 且运行成功时，报告“成功，来源 0 行，无需写入”。不要从空页或缺失记录推断 0 行，不扩大窗口补跑。前置和后置接口的影响单独看步骤。
- 核对运行时间时使用 `startedAt` 和 `finishedAt`，受理时间 `createdAt` 不计入执行耗时。运行中只报截至观察时的已用时间，缺少结束时间时不以更新时间推算。平台执行结束也不能证明远端进程已经停止。
- `batchCounts.committedRows` 是整次运行所有已提交批次的 `loadedRows` 精确十进制合计，包含部分写入和已可见批次，不包含未确认及回滚批次。无已提交批次、缺少任一已提交批次行数或旧服务可能不返回该值，缺失不得当作零。不能以单页批次之和推算总量。失败时同时报告已经提交及仍未确认的范围。
- `batchCounts` 汇总全部目标批次，`committed` 包含已可见批次，`visible` 是已可见的数量。Doris 报告可见性、接收行数 `loadedRows`、过滤行数 `filteredRows` 和未选中行数 `unselectedRows`。明细分页时核实所有批次和计数齐全再求和，缺失不补零。旧版本和重复键可能计入接收行数，实际变更键数需另行对账。其他目标按驱动回执报告已提交批次和已知影响行数。
- 新版 `scheduled_task_import_evidence` 可提供原来源 `sourceConnectionId`、`sourceRuntimeGeneration`，以及可验证的定时上一日窗口 `windowStart`、`windowEnd`。手动执行不据此推测时间窗。批次 `operationId` 用于关联原操作，`transactionId` 存在时保留精确十进制字符串。旧服务或旧记录可能只有部分字段。
- `writeEffect` 只描述目标批次。`not_sent` 未发送，`aborted` 均未提交，`committed_before_stop` 停止前已有提交，`pending_visibility` 已提交待可见，`unknown` 有批次回执未确认，`unconfirmed` 暂无完整结论。没有批次且回执不完整也不能断言未写入。旧服务缺少字段时只报告已有证据。历史 `data_import_before_write_failed` 只能证明未发送目标批次，不能据此断定表配置有误。
- 定时导入 Doris 时，支持该能力的 Worker 对尚未发出当前 HTTP 请求的临时建连故障最多尝试 3 次。首次建连失败返回 `doris_stream_connect_failed` 时，该批未发送，不代表先前批次未生效。按运行编号、步骤和批次查看 Worker 应用日志 `connection.doris_stream.transport`（节点、阶段、次数、耗时、原因）及 `connection.doris_stream.settlement`（回执或入库异常）。重定向仅重试下一跳建连，不重发已发请求。原请求可能生效且证据不足时仍按原运行核对，不据耗时或缺失日志推断结果。
- 提交响应缺失时用 `scheduled_task_request_get` 按原动作和请求编号读取回执，先确定是否已受理、是否有运行编号。查不到就说明证据缺口，不能断定未执行或重发。

## 数据通知

选择已启用的表格查询接口，使用 `scheduled_task_notice_contract` 核对版本、稳定字段和外部入参，按[触发条件与模板](references/data-notice.md)配置。先用 `scheduled_task_notice_preview` 只读试算。确认外发字段、接收渠道和计划后，用 `scheduled_task_notice_create` 创建默认停用任务，或 `scheduled_task_notice_update_safe` 按修订完整更新。启用与正式运行可能外发，`scheduled_task_notice_run_now` 不用于试算。新工具默认关闭，缺失时先核对环境及开放状态。

## 接口执行

按日汇总时，`PREVIOUS_DAY_START` 是任务时区的上一自然日零点，`PREVIOUS_DAY_END` 是计划触发当日零点。应使用左闭右开窗口，核对业务时区和参数类型。重跑历史区间时先核实传入的实际边界与重复写入影响。

同库搬数或汇总能在执行库内完成时，优先选 `API_EXECUTE`。按配置顺序执行 1～32 个已发布且启用的 `SQL_EXECUTE` 接口。单条 `INSERT INTO … SELECT …` 可在接口指定的同一个库内搬数，平台不拉取数据行。各步骤可以使用不同接口或重复使用同一接口，独立写入，不共享会话、结果集或事务。查询接口向指定表流式导入走下方数据导入流程。需要 Doris 自行调度时使用 Doris 定时作业技能。

1. 先核对 `scheduled_task_types` 和 `scheduled_task_worker_status` 的 `apiExecuteReady`。使用 `data_api_list` 指定 `apiType: SQL_EXECUTE`、`enabled: true`、`publishedOnly: true`、`archived: false`，再用 `scheduled_task_api_contracts` 按顺序传 `apiIds`（1～32 个，可重复）读取名称、版本、语句类型、连接、库和精确的 `parametersJSON`。仅契约不能证明实际写入范围。先核对发布 SQL、必填过滤、日期边界、重复执行影响和上下游可见性。删除、覆盖或批量更改遵循[变更确认规则](../task-planning/references/destructive-changes.md)。
2. 创建用 `scheduled_task_api_create` 传新 `requestId`、`name`、`rule:{zone,cron?}`、`definition:{runTimeoutSeconds?,steps:[{apiId,versionId,params,timeoutSeconds?}]}` 及 `confirmed:true`。参数来源为 `STATIC`（带精确的 `valueJSON`）、`SCHEDULED_AT`、`PREVIOUS_DAY_START`、`PREVIOUS_DAY_END`，日期按任务时区与本次计划时刻计算。未配置参数用空对象。每步默认 1800 秒，可设 1～1800 秒，整次从 Worker 开始运行计时。新建或重新保存后，任一步的发布版本变化都会在执行前阻止整次受理。
3. 更新用 `scheduled_task_api_update_safe`，另传任务 `id` 和最新 `revision`，从 `scheduled_task_get` 的 `apiExecute.steps` 保留所有未改步骤及参数。创建默认停用，明确获准后用 `scheduled_task_set_enabled` 启用。五字段 Cron 留空仅手动。停止调度不取消已受理运行。
4. 手动运行前用 `scheduled_task_api_contracts` 传 `taskId`、`revision`（与 `apiIds` 互斥）取得各步当前契约和本次参数建议 `paramsJSON`。预填值按读取时刻计算，必须核对日期。用 `scheduled_task_api_run_now` 传任务 `id`、`revision`、新 `requestId`、`confirmed:true` 和有序的 `steps:[{apiId,versionId,paramsJSON}]`。每步传精确 JSON 对象文本，无参数传 `"{}"`。同一任务仍在排队或执行时不并行启动，计划到点记录跳过。
5. 提交响应缺失时用 `scheduled_task_request_get` 查原动作及请求编号。受理成功后用 `scheduled_task_run_get`、`scheduled_task_api_steps` 传原运行 `id` 查看各步实际版本、阶段、影响行数和操作编号。影响行数为字符串，null 代表未返回。任一步失败就停止后续步骤。已提交步骤仍然生效。按原运行查原因，分步只读对账。不能用本人另一次执行的回执代替后台主体原回执，不自动重发或补跑。

## 工作空间脚本任务

按计划触发的脚本需要有明确的结束条件。持续消费、长时间驻留的进程使用[常驻任务](../resident-tasks/SKILL.md)。同一工作空间同一路径已被占用时，先按运行编号查实际进程，不能仅凭定时任务跳过就停止常驻运行。

确定需要 `WORKSPACE_SCRIPT` 后，按[工作空间](../workspaces/SKILL.md)的约定准备入口文件并发布空间版本，使用 `workspace_context` 指定 `versionId` 核对该版本中的入口及绑定环境；`workspace_versions` 可列出版本。项目内任意 Python `.py` 或 Node `.js` / `.mjs` / `.cjs` 文件可作为入口，平台直接启动解释器，不执行任意 Shell。任务固定版本、入口参数和执行范围。发布时不安装依赖。

工作空间任务切换版本时，已受理的运行沿用原版本。具备历史引用清理能力的服务会释放已无依赖的旧版本引用。排队、执行中或未取得完整运行证据时仍可能保留引用。查旧空间占用时用 `workspace_get` 核对 `deleteBlockers`，不能只查当前任务配置。

在 `definition` 同时填写 `connectionScope` 和 `networkMode`，格式见[工作空间](../workspaces/SKILL.md)。首次启用或扩大范围时，对比手动运行与任务的发布版本、入口、直连和网络差异并取得授权。新建两项均省略时默认共享网络且不注入连接。更新同时省略保留原范围，旧任务可能沿用全部可用直连，不能把缺字段当空数组。连接代次已变时须重读核对。

同一工作空间的同一路径在手动运行和不同定时任务之间互斥。已有待执行或运行中任务时，新的手动触发直接拒绝，定时到点记录跳过。历史失败不要求人工解锁。遇到入口占用时先查真实进程和运行器，不能强行并发启动。

1. 用 `scheduled_task_workspace_create` 传新的 `requestId`、`name`、`rule:{zone,cron?}`、`definition:{workspaceId,workspaceVersionId,entryPath,arguments?,connectionScope?,networkMode?}`、可选 `notifyMode` / `notifyChannelIds` 和 `confirmed:true`。保存只做静态校验，任务初始停用；依赖将在运行时安装。更新使用 `scheduled_task_workspace_update_safe` 并传任务 `id` 和最新 `revision`，应保留已有参数和通知配置；成功后切换当前配置，已受理运行保留原快照。
2. 仅在已授权启用时通过 `scheduled_task_set_enabled` 启用，无单独的任务发布动作；手动运行用 `scheduled_task_workspace_run_now` 传 `id`、最新 `revision`、新 `requestId` 和 `confirmed:true`。规则使用五字段 Cron 和 IANA 时区，Cron 留空表示仅手动；运行均使用任务当前发布的空间版本，不受空间草稿改动影响。下一次启动读取最新空间变量并复核已绑定的连接代次；不要在代码、工具参数、聊天或日志中提供凭据。
3. 用 `scheduled_task_run_get`、`scheduled_task_run_list` 和 `scheduled_task_trigger_list` 查看受理、终态和计划跳过；脚本运行的 `workspaceId` 与运行 `id` 可直接用于 `workspace_run_get` 和 `workspace_run_output`，增量读取直到没有剩余输出。`PLATFORM_TASK_ID`、`PLATFORM_RUN_ID`、`PLATFORM_TRIGGER_TIME`、`PLATFORM_TASK_TIMEZONE` 和 `PLATFORM_TRIGGER_TYPE` 由平台注入；时间为触发时刻，类型为 `cron` 或 `manual`。
4. 取消只提交意图。中断时报告失败，使用 `workspace_run_get` 查看原进程退出证据，再查输出及目标数据，不自动重跑。提交响应缺失时用 `scheduled_task_request_get` 查原动作与原 `requestId`。

## 数据接口定时导入

MySQL 的 TIMESTAMP 默认保留来源会话时间。按[类型、精度和数据保护](references/import-checks.md#类型、精度和数据保护)比较映射，特别核实跨天和小数秒。导入按实际值检查，已有较窄目标不能只凭声明宽度判定必然失败，也不能根据样本保证全部数据能写。

`DATA_IMPORT` 从已发布、已启用且允许原始行导入的 `SQL_QUERY` 顺序读取数据，写入同一张已有表。任务的 `before`、`after` 各自执行，其返回值不传给来源。需要传参时在来源接口中配置 `preQuery`，读取 `scheduled_task_source_contract` 的 `parametersJSON` 配置该来源的外部参数。来源、目标支持 Doris、MySQL、MariaDB、SQL Server 和 ClickHouse，具体对象和类型受连接及引擎限制。

Doris Unique Key 默认整行更新。用户需要多路分别写同一张表的不同字段时，先看[部分列更新](references/import-checks.md#部分列更新)。目标检查传 `dorisPartialUpdate:true`，创建或改版用 `definition.dorisPartialUpdate:true`。每个来源的 SQL 原始输出就是写入列，不另配字段列表。不要仅因缺列而自行开关，更新时省略保留原值。先检查实际工具签名，旧服务没有此字段时不得按部分更新提交。

### 创建或改版前

1. 已知来源时用 `scheduled_task_source_contract` 传接口 `id`，核对当前 `versionId` 和精确 `parametersJSON`。前后接口用 `scheduled_task_hook_contract`。查找候选时用 `data_api_import_candidates_snapshot`，首次传 `keyword`、`pageSize`，续页保持筛选并传上页 `nextCursor` 至 `cursor`。`total` 取自快照创建时，游标失效或版本冲突需重新查询。
2. 按[原始行导入条件](../apis/references/import-source.md)核实每个来源。导入跳过响应脚本、字典、合计和缓存，可能包含最终结果中隐藏的字段。新建或改版接口时，获准后在 `definitionJSON` 内显式开启 `queryEnabled` 和 `allowImportSource`。发布前通过 `report_api_impact` 核对 `candidate.sourceRows`，发布并启用后确认 `publishedUsage.sourceRows`。若接口能查但无法导入，先用 `data_api_development_context` 区分版本、启用状态与导入权限。
3. 按[导入兼容性检查](references/import-checks.md)逐个比对原始列和目标表。调用 `scheduled_task_import_target_check` 时，若工具支持且已取得原始列名，一并传 `sourceColumnNames`。`sourceColumnCheck.matches=false` 时先处理差异。Doris 表另核对 `keyColumns`、`sequenceColumn` 和 `sequenceType`。无法判断类型或精度时明确说明，不能仅靠列名匹配宣称可运行。
4. 核实业务窗口、时区、重复执行影响及授权范围。五字段 Cron 留空表示仅手动。前一自然日按任务时区取 `PREVIOUS_DAY_START` 至 `PREVIOUS_DAY_END`，结束值为触发日零点，通常按 `>= start AND < end` 查询。动态时间来源只用于非数组的字符串、日期或日期时间参数，DATE 按日期格式输出。迟到数据与历史变化需另定处理方式。

### 分库来源和观察时间

- 同一未固定库 MySQL 接口可按发布版本明确授权多个库。`scheduled_task_source_contract` 返回 `importDatabases` 时，首个来源在 `definition.sourceDatabase`，后续来源在 `definition.additionalSources[].sourceDatabase` 分别指定清单中的一个库。可重复使用同一接口版本并配置不同参数，总计最多 32 个来源。禁止给前后步骤、写入任务或普通接口选库。手动运行只能按已保存的顺序提交版本和参数，不能切库。运行证据 `steps[].sourceDatabase` 标识所选分库。选库不会向数据行注入分库编号，需要时按[分片键参数示例](../development-standards/references/table-mapping.md#把分库身份写入目标)核对。
- 原业务要求按执行机查询前的 Unix 微秒排序时，先核对[执行机取时条件](references/import-checks.md)，预检传 `observedMicrosColumn`，保存传 `definition.observedMicrosColumn`。目标只接受已映射的 Doris BIGINT 顺序列，任何来源都不能再返回该列。运行详情 `target.observedMicrosColumn` 说明生成列，步骤开始时间不代表实际微秒值。普通更新保留原配置。
- 采集顺序与业务顺序分开。`CURRENT_TIMESTAMP(6)` 使用来源库时钟，两个分库时间有偏差时不能据此裁决新旧。`observedMicrosColumn` 每个来源开始查询前由 Worker 取一次，同一来源各行同值，跨来源可能相同或回拨。要求同键严格排序时按真实事件版本和稳定次键先在来源排出唯一结果。若两库各自使用本地编号，确认业务键是否要加入分片标识。无法确定裁决顺序就先说明缺少的依据，不用常数或自造递增值补齐。

### 增量、回填和删除

1. 日期型接口按任务时区取相邻两个零点。示例条件为 `changed_at >= ? AND changed_at < ?`，绑定开始和下一天零点。前一日 `23:59:59.999999` 落入本窗，结束零点只属于下一窗。手动补数按各接口声明填写明确的日期参数，不能把计划中的自动窗口当成手动默认值。
2. 批内有同时间戳时按业务键或稳定事件序号共同排序。迟到数据按获准期限向前重叠回读，先验证目标有可靠去重或合并规则。追加型目标重新跑整窗可能重复入库。补数前先核实已提交范围、空窗、同键更新及重复回读结果。
3. 按分库、分区和窗口核对来源完整性、接收或过滤行数、去重后键数与业务金额。目标可见并对账通过才推进业务维护的水位。空窗只有在来源读取完整且实际为零时才能记为零。跨库查询不保证同一时点快照。
4. 源查询少一行不能推断为删除。只有明确的变更事件、软删除标记或已核实完整的快照差异才可形成删除候选。执行删除前另行确认对象、范围及恢复方案。

### 保存与运行

- 新命令预先生成并保存 32 位小写十六进制随机 `requestId`。ID、参数 JSON 均保留原文本，不经 JavaScript Number 转换大整数或高精度小数。下列命令按授权传 `confirmed:true`。
- `scheduled_task_create` 传 `requestId`、`name`、首个来源当前发布的 `versionId` 作为 `sourceVersionId`、`rule:{zone,cron?}`、`definition:{apiId,sourceDatabase?,targetConnectionId,targetDatabase,targetSchema?,targetTable,observedMicrosColumn?,params,runTimeoutSeconds?,timeoutSeconds?,before?,additionalSources?,after?}` 及可选的通知设置。SQL Server 必填 `targetSchema`。`apiId` 和 `params` 属于首个来源，不能另传原始 SQL、源连接或列映射。
- 可选的 `before` 和 `after` 只用 `{apiId,versionId,params,timeoutSeconds?}`，禁止选库。`additionalSources` 每项用 `{apiId,versionId,params,sourceDatabase?,timeoutSeconds?}`。例如 32 个分库复用同一已发布版本，首个来源选第一个库，再配置 31 项逐项选库，核对无漏库或意外重复。各步独立配置 `STATIC`（`valueJSON` 为精确 JSON 文本）、`SCHEDULED_AT`、`PREVIOUS_DAY_START` 或 `PREVIOUS_DAY_END`。前后接口可用已发布且启用的查询或写入接口，无需开放原始行。
- 更新使用 `scheduled_task_update_safe`，另传任务 `id`、最新 `revision`。保存切换当前配置，无额外任务发布动作，已受理运行保留原快照。新建默认停用。启停用 `scheduled_task_set_enabled`，传任务 `id`、`revision`、`requestId`、`enabled`。停用不撤销已受理运行。
- 手动执行前重读任务修订和各接口契约，核实启用状态、已批准的实际参数与日期。`scheduled_task_run_now` 传任务 `id`、`revision`、`requestId` 和 `steps:[{versionId,paramsJSON}, ...]`，顺序为可选前置、所有来源、可选后置。无参数的步骤传 `"{}"`。不能选择历史发布版。同一任务仍在运行时不创建新运行。历史失败不授权重跑。

### 结果与恢复

- 用 `scheduled_task_run_list`、`scheduled_task_trigger_list` 和 `scheduled_task_run_get` 区分运行结果、跳过与受理。按上文报告结论。`scheduled_task_import_evidence` 传运行 `id` 与可选 `page`、`pageSize`，核对本次固定的目标、各步骤和批次。任一步失败时后续步骤停止，前面生效的步骤和已提交批次仍然保留。
- `sourceEvidenceState` 的 `not_recorded`、`recorded_incomplete`、`recorded_complete` 分别表示无读取记录、记录不完整、记录完整。未记完成不能推断没有读取。旧版单源的 `legacy:true` 表示没有逐步回执，步骤显示未知只作占位，按原运行和批次判断。
- 获准取消时用 `scheduled_task_run_cancel` 传运行 `id`、当前运行 `revision`、新 `requestId` 和 `confirmed:true`。取消只提交意图。查看原记录时只调用查询工具，不能重发接口或写入。
- 失败后按[导入失败处理流程](../recovery/references/import-failures.md)检查所有来源和原批次，数据已齐就结束。不能根据一步超时、运行失败或某个来源被跳过直接补数。

## 删除与恢复

先只读检查任务状态、当前生效版本、时区和计划、活动运行和实际资源占用。任务仍启用时说明停用后哪些后续触发或供数会受影响，给出“仅停用”“停用并删除”“暂不操作”的选择。不能为了核查先停用，不能自动取消运行。停用不撤销已经受理的运行。

- 对已停用任务，用 `scheduled_task_get` 核实 `revision` 仍与批准时一致。若本次获准先停用，用原回执核对任务身份和受理结果，再重读任务，核实仅出现预期的停用变更。回执不提供最新修订，不能猜测修订号。
- 确认没有未结束的运行。发现新运行或意外修改时暂停。仅在删除也获批准时调用 `scheduled_task_delete`，传 `id`、核实后的 `revision`、新 `requestId` 和 `confirmed:true`。删除保留历史，不移除来源接口或目标数据。
- 部分已删除任务仍保留未取得完整回执的历史运行及引用。不能凭删除推断原读取、写入或外部进程已结束。实际运行中的工作仍须排空。
- 用 `scheduled_task_list` 的 `deletedUnresolved:true` 查看此类已删除任务及保留修订。恢复获准后用 `scheduled_task_restore` 传 `id`、该 `revision`、新 `requestId` 和 `confirmed:true`。恢复后保持停用，保留历史证据。删除或恢复结果未知时，用 `scheduled_task_request_get` 传原 `requestId` 和动作 `scheduled_task.delete` 或 `scheduled_task.restore` 核对。

普通已删除任务没有通用恢复入口。恢复、重新启用和再次运行分别按用户明确授权执行。

## 后台执行与权限

后台执行需要预先绑定启用的 SERVICE 主体；如未配置，请管理员在管理端“数据开发 → 定时任务 → 后台执行设置”中创建或绑定，插件不管理该主体。仅管理员在已有授权范围内操作；凭据不进入聊天，参数、SQL 和查询结果不写普通日志或审计，仅在获得授权时展示必要业务内容。定时导入适配版本、权限及数据可见性的实际验证以平台状态与任务记录为准。

## 执行时限、版本和进度

- 接口执行和数据导入的新定义都可设置 `definition.runTimeoutSeconds`，默认 3600 秒，范围 1～86400 秒。每步按本步时限与整次剩余时间中较短者执行。计划时间决定业务日期，开始执行前的排队时间不占用执行预算。单步的 `timeoutSeconds` 对读取来源及写入接口默认 1800 秒，范围 1～1800 秒。导入首个来源写在 `definition.timeoutSeconds`，覆盖读取、等待提交和最后一批。前后查询最多 30 秒，忽略返回内容，零行也可成功。
- 新建、更新任务均绑定所确认的发布版本。计划触发因版本变化跳过时，查看 `dependency_changed` 和原任务。手动调用遇到 `data_api_revision_conflict` 时先核对所有步骤。比较 `scheduled_task_get`、接口契约、SQL 目标与参数差异，获准后使用相应的安全更新工具。原受理运行始终使用原快照。旧定义无整次时限字段时沿用原规则，更新时保留已配置的短时限并核对跟版差异。
- `scheduled_task_run_get` 和运行列表的可选 `progress` 是 Worker 最近心跳观察。`index` 从 0 开始，`stage` 为阶段，`readRows` 是采样值，`committedBatches` 不代表已可见。按 `observedAt` 和 `deadline` 判断采样时效。缺失不代表已停止。使用步骤和批次证据核对终态，禁止重放未知结果。

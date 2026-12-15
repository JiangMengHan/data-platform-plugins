---
name: prod-data-platform-scheduled-tasks
description: 线上：在数据开发平台创建、调整、启停、删除和核对接口执行、工作空间脚本和查询接口定时导入任务，排查接口能查却不能导入的问题，处理手动运行、历史回填与待核对记录。
---

**当前环境：线上。** 只有用户对当前任务明确要求连接线上时才使用 `prod-data-platform` 对应的 MCP 工具，不混用测试服。环境不明确时先询问。只读授权不含写入。线上删除须先说明目标、影响和恢复限制，取得明确确认。

# 平台定时任务

多项关联业务操作或单项高风险操作（含线上删除）先按[任务方案与高风险操作确认](../task-planning/SKILL.md)核对影响并取得明确认可。已批准的同一方案无需逐步重复确认。

规划、新建或改造定时任务及其数据链路时，先读取[多项目数据开发规范](../development-standards/SKILL.md)。已有资源不因规范不符而改名或迁移。

涉及业务数据或资源用途时，按[业务知识工作流](../knowledge/SKILL.md)优先检索，并按该技能主动记录符合条件的长期业务逻辑。

先通过宿主发现 `scheduled_task_types` 和本次操作对应的 `scheduled_task_*` 工具，并以实际工具 schema 为准。接口执行、工作空间脚本与数据导入使用不同的创建、更新和运行工具，共享任务启停及运行记录。若缺少相应工具，按连接排查流程核对服务端及插件版本。

`scheduled_task_worker_status({})` 由管理员只读查询 Worker 的心跳、状态、各能力就绪情况和已登记活动运行数。`starting` / `draining` / `stopped` 可能暂时不受理新运行；结合 `online`、`heartbeatAt` 和对应运行记录判断，旧心跳不证明旧进程已停止，也不证明任务完成。多个导入运行共享有界的批次写入限额，额度被占用时等待，等待受运行上下文约束；已发送或结果未知的批次不自动重发。请求结果未知先按原请求 ID 核对，不盲目重发。

运行通知默认关闭。只有用户在创建或更新时明确要求，才传 `notifyMode`（`SUCCESS` / `FAILURE` / `ALWAYS`）和 `notifyChannelIds`；`FAILURE` 包含待核对，主动取消不通知。渠道先用 `notification_channel_list` 读取并确认启用；更新时使用 `scheduled_task_api_update_safe`、`scheduled_task_update_safe` 或 `scheduled_task_workspace_update_safe`：同时省略通知模式和渠道时保留当前配置，明确传 `notifyMode: NONE` 才关闭。通知渠道与投递核对见 `prod-data-platform-notifications`。

## 接口执行

`API_EXECUTE` 按配置顺序执行 1～32 个已发布且启用的 `SQL_EXECUTE` 接口。单条 `INSERT INTO … SELECT …` 可在接口指定的同一个库内搬数，平台不拉取数据行。各步骤可以使用不同接口或重复使用同一接口，独立写入，不共享会话、结果集或事务。查询接口向指定表流式导入走下方数据导入流程。需要 Doris 自行调度时使用 Doris 定时作业技能。

1. 先核对 `scheduled_task_types` 和 `scheduled_task_worker_status` 的 `apiExecuteReady`。使用 `data_api_list` 指定 `apiType: SQL_EXECUTE`、`enabled: true`、`publishedOnly: true`、`archived: false`，再用 `scheduled_task_api_contracts` 按顺序传 `apiIds`（1～32 个，可重复）读取名称、版本、语句类型、连接、库和精确的 `parametersJSON`。仅契约不能证明实际写入范围。先核对发布 SQL、必填过滤、日期边界、重复执行影响和上下游可见性。删除、覆盖或批量更改遵循[变更确认规则](../task-planning/references/destructive-changes.md)。
2. 创建用 `scheduled_task_api_create` 传新 `requestId`、`name`、`rule:{zone,cron?}`、`definition:{runTimeoutSeconds?,steps:[{apiId,versionId,params,timeoutSeconds?}]}` 及 `confirmed:true`。参数来源为 `STATIC`（带精确的 `valueJSON`）、`SCHEDULED_AT`、`PREVIOUS_DAY_START`、`PREVIOUS_DAY_END`，日期按任务时区与本次计划时刻计算。未配置参数用空对象。每步默认 1800 秒，可设 1～1800 秒，整次从 Worker 开始运行计时。新建或重新保存后，任一步的发布版本变化都会在执行前阻止整次受理。
3. 更新用 `scheduled_task_api_update_safe`，另传任务 `id` 和最新 `revision`，从 `scheduled_task_get` 的 `apiExecute.steps` 保留所有未改步骤及参数。创建默认停用，明确获准后用 `scheduled_task_set_enabled` 启用。五字段 Cron 留空仅手动。停止调度不取消已受理运行。
4. 手动运行前用 `scheduled_task_api_contracts` 传 `taskId`、`revision`（与 `apiIds` 互斥）取得各步当前契约和本次参数建议 `paramsJSON`。预填值按读取时刻计算，必须核对日期。用 `scheduled_task_api_run_now` 传任务 `id`、`revision`、新 `requestId`、`confirmed:true` 和有序的 `steps:[{apiId,versionId,paramsJSON}]`。每步传精确 JSON 对象文本，无参数传 `"{}"`。同任务活动或未确认的未知运行会阻止新运行，计划到点记录跳过。
5. 提交响应不明用 `scheduled_task_request_get` 按原动作及请求编号核对。受理成功用 `scheduled_task_run_get`、`scheduled_task_api_steps` 传原运行 `id` 查看各步实际版本、阶段、影响行数和操作编号。影响行数为字符串，null 代表未返回。任一步失败或未知即停止，已成功步骤仍可能生效。取消只提交意图。用 `scheduled_task_run_reconcile` 核对后台主体原回执，不能用本人直接写入的查证工具代替。无证据继续未知，不自动重发或补跑。只有用户明确确认原 SQL 已终止且已核实各步业务影响，才用 `scheduled_task_api_acknowledge` 传运行 `id`、最新运行 `revision`、新 `requestId` 和 `confirmed:true` 解除调度阻塞。原未知状态、凭据占用和证据保留。

## 工作空间脚本任务

先按 `prod-data-platform-workspaces` 的约定准备入口文件并发布空间版本，使用 `workspace_context` 指定 `versionId` 核对该版本中的入口及绑定环境；`workspace_versions` 可列出版本。项目内任意 Python `.py` 或 Node `.js` / `.mjs` / `.cjs` 文件可作为入口，平台直接启动解释器，不执行任意 Shell。空间和任务发布只固定代码及环境声明，不安装依赖。

同一工作空间的同一路径在手动运行和不同定时任务之间互斥；已有待执行、运行中或待核对任务时，新的手动触发直接拒绝，定时到点记录跳过。入口待核对时先处理原运行，不重放。升级前已受理的重复运行在领取时发现冲突会明确失败，不执行脚本。

1. 用 `scheduled_task_workspace_create` 传新的 `requestId`、`name`、`rule:{zone,cron?}`、`definition:{workspaceId,workspaceVersionId,entryPath,arguments?}`、可选 `notifyMode` / `notifyChannelIds` 和 `confirmed:true`。保存只做静态校验，任务初始停用；依赖将在运行时安装。更新使用 `scheduled_task_workspace_update_safe` 并传任务 `id` 和最新 `revision`，应保留已有参数和通知配置；成功后切换当前配置，已受理运行保留原快照。
2. 仅在已授权启用时通过 `scheduled_task_set_enabled` 启用，无单独的任务发布动作；手动运行用 `scheduled_task_workspace_run_now` 传 `id`、最新 `revision`、新 `requestId` 和 `confirmed:true`。规则使用五字段 Cron 和 IANA 时区，Cron 留空表示仅手动；运行均使用任务当前发布的空间版本，不受空间草稿改动影响。下一次启动读取最新空间变量和所有可用数据连接；不要在代码、工具参数、聊天或日志中提供凭据。
3. 用 `scheduled_task_run_get`、`scheduled_task_run_list` 和 `scheduled_task_trigger_list` 查看受理、终态和计划跳过；脚本运行的 `workspaceId` 与运行 `id` 可直接用于 `workspace_run_get` 和 `workspace_run_output`，增量读取直到没有剩余输出。`PLATFORM_TASK_ID`、`PLATFORM_RUN_ID`、`PLATFORM_TRIGGER_TIME`、`PLATFORM_TASK_TIMEZONE` 和 `PLATFORM_TRIGGER_TYPE` 由平台注入；时间为触发时刻，类型为 `cron` 或 `manual`。
4. 取消只提交意图。中断后的 `needs_verification` 不证明未执行，先通过 `workspace_run_get` 检查原进程退出证据，再检查原运行输出及目标数据，不自动重跑。在用户明确确认已核对外部影响后，才使用 `scheduled_task_workspace_acknowledge` 携带运行 `id`、运行最新 `revision`、新 `requestId` 和 `confirmed:true` 解除后续运行阻塞；原运行继续保留结果未知的事实。响应不明用 `scheduled_task_request_get` 查询原动作和原 `requestId`。

## 数据接口定时导入

首个来源和 `additionalSources` 都须使用已启用、已发布且支持原始行导入的 `SQL_QUERY`。导入跳过脚本、字典、合计和缓存，可能读取最终结果隐藏的列。可选的前后接口支持已启用、已发布的查询或写入接口，按自身逻辑执行，无需为此开放原始行。

- **新建、迁移或改版**时，先按[原始行导入条件](../apis/references/import-source.md)核对用途和原始列。获准后在接口的 `definitionJSON` 内设 `"queryEnabled":true` 和 `"allowImportSource":true`。新版本默认关闭导入，发布前用 `report_api_impact` 确认 `candidate.sourceRows=true`，发布并启用后核实 `publishedUsage.sourceRows=true`。
- **接口能查却不在候选中**，或 `scheduled_task_source_contract` 返回 `data_api_capability_not_ready`、`data_api_unavailable` 时，用 `data_api_development_context` 检查当前版本和 `publishedUsage.sourceRows`。按[来源排查步骤](../apis/references/import-source.md)核实原因。不要凭预览、`final=true` 或通用错误码推断导入开关状态，也不要用查询结果代替导入。

平台按顺序从源库流式读取并写入同一现有目标表。任何步骤失败或结果未知时停止，前面已执行的接口和已提交批次不会回滚。来源和目标支持 Doris、MySQL、MariaDB、SQL Server 和 ClickHouse。来源须通过相应引擎的只读对象、实际字段元数据和安全类型校验。ClickHouse 要求已支持的本地表引擎，SQL Server 和 ClickHouse 来源不能包含无法安全核对的隐藏列或外部表。源表删除不会自动删除目标行。需要 Doris 自己调度 INSERT 时使用 `prod-data-platform-doris-scheduled-jobs`。

1. 需要查找来源时用 `data_api_import_candidates_snapshot`，首次传 `keyword`、`pageSize`，续页沿用筛选，并将上页 `nextCursor` 放入请求的 `cursor`。`total` 为创建时快照，游标过期或版本冲突时重新查询。已知接口 `id` 时可直接用 `scheduled_task_source_contract` 逐个读取来源的 `versionId`、参数声明及精确的 `parametersJSON`，前后接口用 `scheduled_task_hook_contract`。核对各步版本与预期一致，候选和契约均不授予执行权限。使用 `connection_candidates` 或 `connection_list` 确认目标连接及运行代次，按连接类型使用 `sql_console_metadata` 查询数据库、Schema 和基础表，或使用 Doris 元数据工具检查 Doris 表模型。SQL Server 需分别选择原始 Schema 与表名。源 SQL 输出列名决定写入列，不能另填源连接、SQL 或列映射。每次新运行由平台固定各接口当时的当前发布版本，不能选择历史版本。
2. 确认源查询**实际输出**的列名与类型，并对照目标表结构；接口响应字段或样本值不能代替源列元数据。需要排查或准备新目标表时，可在授权范围内通过 `data_api_workbench_query` 执行与实际来源、参数一致的只读结构查询（适用时使用 MySQL `LIMIT 0`），读取 `resultText` 中 `columns[].databaseType`，并用所选连接的元数据工具查看目标结构。例如数值常量的实际类型可能是 `BIGINT`，不能只因值小就选 `INT`。动态模板须按实际参数核对，不要机械拼接 SQL。来源字段的可空性未知或可能为空时，目标非空字段在发送批次前逐行校验，实际出现空值则报错；此前已提交的批次不会回滚。MySQL、MariaDB、SQL Server 只追加，主键或唯一键冲突时报错；ClickHouse 按引擎语义追加，不能假定去重。Doris Duplicate Key 追加可能重复，Unique Key 可能覆盖已有行。分批失败时前面批次可能已写入。只配置需要的参数和可选五字段 Cron、时区；启用的无计划任务仅供手动运行，停用任务不受理新运行。前一自然日窗口使用任务时区的日历边界：`PREVIOUS_DAY_END` 是触发日零点，时间区间通常按 `>= start AND < end` 处理，避免把次日零点包含进去。动态时间来源只支持非数组的字符串、日期和日期时间参数；DATE 参数按日期格式输出。源数据迟到或历史变动需要业务单独处理。
3. `scheduled_task_create` 传 `requestId`、`name`、第一个来源契约的当前 `versionId` 作为 `sourceVersionId`、`rule:{zone,cron?}`、`definition:{apiId,targetConnectionId,targetDatabase,targetSchema?,targetTable,params,runTimeoutSeconds?,timeoutSeconds?,before?,additionalSources?,after?}`（SQL Server 必填 `targetSchema`）、可选 `notifyMode` / `notifyChannelIds` 和 `confirmed:true`；`before`、`after` 和 `additionalSources` 中每项均为 `{apiId,versionId,params,timeoutSeconds?}`。`apiId` 和 `params` 属于第一个导入接口，`additionalSources` 按数组顺序追加，导入接口最多 32 个。更新使用 `scheduled_task_update_safe`，另传 `id`、最新 `revision`。各接口独立配置参数来源 `STATIC`、`SCHEDULED_AT`、`PREVIOUS_DAY_START` 或 `PREVIOUS_DAY_END`；固定值的 `valueJSON` 是精确 JSON 文本。保存切换当前配置，正在运行的版本保持不变；没有额外的任务发布操作。
4. `scheduled_task_set_enabled` 传任务 `id`、`revision`、`requestId`、`enabled` 和确认。手动执行前重新读取各接口契约，`scheduled_task_run_now` 传任务 `id`、`revision`、`requestId`、确认及 `steps:[{versionId,paramsJSON}, ...]`，顺序严格对应可选前置、所有导入接口、可选后置；`paramsJSON` 是该接口的精确 JSON 对象文本，无参数传 `"{}"`。不能通过 JavaScript Number 转换大整数或高精度小数。新命令预先生成并记住 32 位小写十六进制随机 `requestId`，各种 ID 都作为字符串。正在运行或待核对时不创建新的运行；停用不会撤销已受理运行。
5. `scheduled_task_run_list`、`scheduled_task_trigger_list` 和 `scheduled_task_run_get` 查看运行、跳过原因与详情；`scheduled_task_import_evidence` 传运行 `id` 与可选 `page`、`pageSize`，读取固定的目标连接、库、Schema、表、各步骤状态以及对应的源读取和批次状态、计数。Doris 使用原事务和可见性证据，其他目标的 `committed` 表示驱动已确认本批提交；影响行数由数据库提供时才返回，缺失不代表零。计数以十进制字符串返回，缺失不是零；`sourceEvidenceState` 的 `not_recorded`、`recorded_incomplete`、`recorded_complete` 表示持久证据状态，没有完成记录不证明源读取没有完成。受理、源读取完成、批次提交和数据可见是不同事实。`scheduled_task_run_cancel` / `scheduled_task_run_reconcile` 传运行 `id`、运行 `revision`、`requestId` 和确认；取消是意图，不能证明外部写入已撤回；核对只检查原读取与原批次，不重发接口或写入，受理不代表核对已完成。响应丢失时用 `scheduled_task_request_get` 按原 `requestId` 和完整动作（如 `scheduled_task.run`、`scheduled_task.reconcile`）查询，再查看关联运行与操作；查不到、外部不可达或证据不足都保留待核对，禁止换身份重发。仅在用户明确确认原接口、读取和写入已终止、已核查目标和全部批次后，可调用 `scheduled_task_import_acknowledge` 携带原运行 ID、最新 revision、新 requestId 和 confirmed:true，解除后续调度阻塞；原运行仍未知，凭据占用及证据保留。

旧版单源运行的证据中，步骤若有 `legacy:true`，表示历史版本没有记录逐步骤回执；该步骤展示为未知是占位信息，不代表已有步骤级审计事实。保留并查看原始源读取与批次记录，必要时在核实后人工确认，不重放原运行。

## 删除与恢复

先只读检查任务状态、当前生效版本、时区和计划、运行及待核对事实。任务仍启用时说明停用后哪些后续触发或供数会受影响，给出“仅停用”“停用并删除”“暂不操作”的选择。不能为了核查先停用，不能自动取消运行或代用户作人工确认。停用不撤销已经受理的运行。

- 对已停用任务，用 `scheduled_task_get` 核实 `revision` 仍与批准时一致。若本次获准先停用，用原回执核对任务身份和受理结果，再重读任务，核实仅出现预期的停用变更。回执不提供最新修订，不能猜测修订号。
- 确认没有未结束、核对中或未经人工确认的未知运行。发现新运行或意外修改时暂停。仅在删除也获批准时调用 `scheduled_task_delete`，传 `id`、核实后的 `revision`、新 `requestId` 和 `confirmed:true`。删除保留历史，不移除来源接口或目标数据。
- 仍有未知导入或接口执行结果但均已人工确认的任务允许在满足前述条件后删除。原运行、凭据占用、来源引用及目标依赖继续保留。删除不证明原执行已结束。历史未知结果本身不阻塞其他功能或发布，实际运行中的工作仍须排空。
- 用 `scheduled_task_list` 的 `deletedUnresolved:true` 查看此类已删除任务及保留修订。恢复获准后用 `scheduled_task_restore` 传 `id`、该 `revision`、新 `requestId` 和 `confirmed:true`。恢复后保持停用并可继续核对。删除或恢复结果未知时，用 `scheduled_task_request_get` 传原 `requestId` 和动作 `scheduled_task.delete` 或 `scheduled_task.restore` 核对。

普通已删除任务没有通用恢复入口。恢复、重新启用和再次运行分别按用户明确授权执行。

## 后台执行与权限

后台执行需要预先绑定启用的 SERVICE 主体；如未配置，请管理员在管理端“数据开发 → 定时任务 → 后台执行设置”中创建或绑定，插件不管理该主体。仅管理员在已有授权范围内操作；凭据不进入聊天，参数、SQL 和查询结果不写普通日志或审计，仅在获得授权时展示必要业务内容。定时导入适配版本、权限及数据可见性的实际验证以平台状态与任务记录为准。

## 执行时限、版本和进度

- 接口执行和数据导入的新定义都可设置 `definition.runTimeoutSeconds`，默认 3600 秒，范围 1～86400 秒。每步按本步时限与整次剩余时间中较短者执行。计划时间决定业务日期，排队时间不占用执行预算。单步的 `timeoutSeconds` 对读取来源及写入接口默认 1800 秒，范围 1～1800 秒。导入首个来源写在 `definition.timeoutSeconds`，覆盖读、等额度和最后一批。前后查询最多 30 秒，忽略返回内容，零行也可成功。
- 新建、更新任务均绑定所确认的发布版本。计划触发因版本变化跳过时，查看 `dependency_changed` 和原任务。手动调用遇到 `data_api_revision_conflict` 时先核对所有步骤。比较 `scheduled_task_get`、接口契约、SQL 目标与参数差异，获准后使用相应的安全更新工具。原受理运行始终使用原快照。旧定义无整次时限字段时沿用原规则，更新时保留已配置的短时限并核对跟版差异。
- `scheduled_task_run_get` 和运行列表的可选 `progress` 是 Worker 最近心跳观察。`index` 从 0 开始，`stage` 为阶段，`readRows` 是采样值，`committedBatches` 不代表已可见。按 `observedAt` 和 `deadline` 判断采样时效。缺失不代表已停止。使用步骤和批次证据核对终态，禁止重放未知结果。

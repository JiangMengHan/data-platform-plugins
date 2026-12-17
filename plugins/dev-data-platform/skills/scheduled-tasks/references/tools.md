# 工具用途、限制与参数

先按用途选工具，再核对影响和参数。表内为源码声明的根字段，空格分隔。嵌套结构、互斥或按条件必填项看本次工具签名和该技能流程。部署缺少工具或字段时停止依赖它的步骤，不擅自删参数。

命令·确认、命令·确认影响和确认指纹的测试须在本人明确认可本次操作后传 `confirmed: true`。标为确认影响的工具遇危险操作还须明确授权并传 `impactConfirmed: true`。无确认字段仍需相应授权。查询可能执行 SQL、读取敏感结果或消耗资源。`PROFILE` 须明确同意并传 `confirmExecution: true`。

| 工具 | 行为 | 用途与限制 | 声明必填 | 其他根字段 |
|---|---|---|---|---|
| `scheduled_task_api_acknowledge` | 命令·确认 | 仅在用户确认原 SQL 已终止且已核实各步业务效果后解除阻塞。保留未知记录和凭据占用，不重发。 | `id` `requestId` `revision` `confirmed` | — |
| `scheduled_task_api_contracts` | 查询 | 批量获取当前已启用 SQL 写入接口的发布版本、语句类型、连接、执行库与精确参数声明，不执行 SQL。 | — | `apiIds` `revision` `taskId` |
| `scheduled_task_api_create` | 命令·确认 | 名称用简洁易识别的中文，尽量不超过10个字。新建默认停用的接口执行任务。保存时确认各发布版本，受理时有变化则整组拒绝。按步骤顺序写入。步骤独立提交，失败或未知即停止。 | `requestId` `name` `rule` `definition` `confirmed` | `groupId` `membershipRevision` `notifyChannelIds` `notifyMode` |
| `scheduled_task_api_run_now` | 命令·确认 | 按已确认的任务修订和步骤版本受理手动写入。受理不等于成功，按原请求和运行核对。 | `id` `revision` `requestId` `steps` `confirmed` | — |
| `scheduled_task_api_steps` | 查询 | 按原运行 ID 查看有序写入步骤、实际版本、请求及操作编号和可空影响行数。中断时 interruption 标出成功前缀和停止位置，未知步骤不得重放。 | `id` | — |
| `scheduled_task_api_update_safe` | 命令·确认 | 未要求改名时保留原名，改名时用简洁中文，尽量不超过10个字。按修订更新有序写入任务。已受理运行保留原快照，同时省略通知两字段保留原设置。 | `id` `revision` `requestId` `name` `rule` `definition` `confirmed` | `groupId` `membershipRevision` `notifyChannelIds` `notifyMode` |
| `scheduled_task_create` | 命令·确认 | 名称用简洁易识别的中文，尽量不超过10个字。先用 scheduled_task_import_target_check 按相同 dorisPartialUpdate 核实目标。确认后按指定步骤版本创建停用的数据导入任务。每次受理均复核版本，变化后须重新绑定；选择当前发布的来源接口和已有目标连接、数据库、表，SQL Server 还须传原始 Schema。通知默认关闭，必须显式选择模式与渠道。 | `requestId` `name` `sourceVersionId` `rule` `definition` `confirmed` | `groupId` `membershipRevision` `notifyChannelIds` `notifyMode` |
| `scheduled_task_delete` | 命令·确认 | 确认后删除已停用且没有活动或未经确认运行的任务；已人工确认的未知导入或接口执行继续保留原运行、凭据和目标依赖。 | `id` `requestId` `revision` `confirmed` | — |
| `scheduled_task_get` | 查询 | 读取定时任务当前配置版本及并发修订。 | `id` | — |
| `scheduled_task_group_create` | 命令·确认 | 新建唯一的定时任务分组。结果未知按 scheduled_task.group_create 和原 requestId 核对。 | `requestId` `name` `confirmed` | — |
| `scheduled_task_group_delete` | 命令·确认 | 按分组修订删除没有当前任务的分组，已删除任务恢复时归入未分组。按 scheduled_task.group_delete 核对。 | `id` `revision` `requestId` `confirmed` | — |
| `scheduled_task_group_list` | 查询 | 按名称分页查询分组 ID、修订和当前未删除任务数。 | — | `keyword` `page` `pageSize` |
| `scheduled_task_group_move_checked` | 命令·确认 | 按目标分组修订、任务修订和归属修订一次移动 1 至 100 个任务，冲突整批拒绝，不改变调度。按 scheduled_task.group_move 和原 requestId 核对。 | `requestId` `tasks` `confirmed` | `groupId` `groupRevision` `ungrouped` |
| `scheduled_task_group_rename` | 命令·确认 | 按分组修订更名，保留组内任务。结果未知按 scheduled_task.group_rename 和原 requestId 核对。 | `id` `revision` `requestId` `confirmed` `name` | — |
| `scheduled_task_hook_contract` | 查询 | 读取任务 before 或 after 接口的类型、发布版本和精确对外参数。与来源接口内部的 preQuery 分开，不执行接口。 | `id` | — |
| `scheduled_task_import_acknowledge` | 命令·确认 | 仅在用户明确确认原读写已停止并核查影响后解除后续运行阻塞。不会修复任务或变更原结果。原运行仍未知，保留凭据占用及证据，不重发。 | `id` `requestId` `revision` `confirmed` | — |
| `scheduled_task_import_evidence` | 查询 | 查看原运行的 runPhase、失败原因、步骤及整次批次统计。batchCounts.committedRows 为全部已提交批次的 loadedRows 之和，缺失不按零处理。中断时 interruption 标出成功前缀和停止位置，另核对已提交批次。分库来源见步骤 sourceDatabase，执行机生成的列见 target.observedMicrosColumn，部分列更新见 target.dorisPartialUpdate。失败步骤的 columnIssue 可含来源与目标列位置（从 1 开始）、类型及安全目标列名。历史或无法定位列时可缺失。步骤 data_import_pre_query_empty 表示前置无匹配、未读取该来源。仅成功且完整读取 0 行、无批次时报告来源 0 行。writeEffect 表示目标批次影响，前后接口单独看步骤。Doris 另核对可见性，loadedRows 只统计导入接收行数，无法推算实际更新键数。其他数据库报告提交结果，缺失计数不按零处理。步骤 legacy=true 表示旧版未记录步骤回执，展示的未知不是已保存的步骤事实；不重发写入。 | `id` | `page` `pageSize` |
| `scheduled_task_import_target_check` | 查询 | 创建或更新定时导入前只读检查已有目标表，返回连接代次、模型和列数。Doris 唯一键表返回 keyColumns，映射顺序列另给 sequenceColumn 和 sequenceType。唯一键默认整行更新。dorisPartialUpdate=true 仅限写时合并，逐来源须含全部键和部分业务列，省略列保留旧值，NULL 会写空，新键尝试插入。检查 partialUpdateIssue。映射顺序值仍须非空，显式 observedMicrosColumn 由执行机生成，仅隐藏顺序列不支持。MySQL/MariaDB 来源 TIMESTAMP 保留会话时间和小数秒。Doris 支持 TEXT、STRING、布尔和浮点。可无损表示的数值和时间按实际值检查，超出范围停止，已提交批次保留。列不支持时按 targetTable 核对原因。可传单个来源的 sourceColumnNames，按原始列名检查缺列、重名、未匹配和不可写列，返回 sourceColumnCheck，索引从 0 开始。不执行来源查询，不验证来源类型或行值。 | `connectionId` `database` `table` | `dorisPartialUpdate` `observedMicrosColumn` `schema` `sourceColumnNames` |
| `scheduled_task_list` | 查询 | 按分组、名称、任务类型和启停状态筛选后分页，返回分组信息及独立归属修订 membershipRevision。 | — | `deletedUnresolved` `enabled` `groupId` `keyword` `page` `pageSize` `taskType` `ungrouped` |
| `scheduled_task_notice_contract` | 查询 | 按查询接口 id 读取当前已启用发布版本、稳定结果字段和外部参数，不执行查询。 | `id` | — |
| `scheduled_task_notice_create` | 命令·确认 | 保存默认停用的数据通知任务。先核对查询版本、模板字段、业务渠道和失败渠道修订。启用后可对外发送。 | `requestId` `confirmed` `name` `rule` `definition` | `groupId` `membershipRevision` |
| `scheduled_task_notice_preview` | 查询 | 按可选 scheduledAt 与当前管理员身份只读查询完整 FINAL，校验条件、模板和渠道修订，返回命中情况与预览，不发送。 | `name` `rule` `definition` | `scheduledAt` |
| `scheduled_task_notice_run_now` | 命令·确认 | 按已确认的任务修订正式查询，命中条件时向已配置渠道外发。受理后按运行编号核对，未知时不得重放。 | `id` `requestId` `revision` `confirmed` | — |
| `scheduled_task_notice_update_safe` | 命令·确认 | 按任务 id 和 revision 完整更新通知配置，启用中的任务会按新配置执行，已受理运行仍使用原快照。 | `id` `revision` `requestId` `confirmed` `name` `rule` `definition` | `groupId` `membershipRevision` |
| `scheduled_task_request_get` | 查询 | 按同一操作者、原动作与原请求 ID 查询受理结果；查无记录不证明未执行。 | `action` `requestId` | — |
| `scheduled_task_restore` | 命令·确认 | 恢复已删除但仍有待核对导入或接口执行的任务；恢复后任务保持停用，原运行和证据不改变。 | `id` `requestId` `revision` `confirmed` | — |
| `scheduled_task_run_cancel` | 命令·确认 | 确认后提交取消意图；外部写入是否停止仍需核对。 | `id` `requestId` `revision` `confirmed` | — |
| `scheduled_task_run_get` | 查询 | 按运行 ID 读取实际结果和脱敏原因。明确成功或失败直接报告，导入影响查 scheduled_task_import_evidence。可选 progress 是最近 Worker 心跳采样，index 从 0 开始。缺失不能证明已停止，不重发写入。 | `id` | — |
| `scheduled_task_run_list` | 查询 | 分页读取任务实际状态及脱敏原因。触发受理和执行结果分别报告。 | `taskId` | `page` `pageSize` |
| `scheduled_task_run_now` | 命令·确认 | 确认后受理数据导入手动运行；按配置顺序为每步提供当前版本和参数，结果未知先查原请求。 | `id` `requestId` `revision` `steps` `confirmed` | — |
| `scheduled_task_run_reconcile` | 命令·确认 | 仅当原执行有可查新证据时，确认后登记核对请求。受理后查原运行，不重发写入。明确的失败无需核对。 | `id` `requestId` `revision` `confirmed` | — |
| `scheduled_task_set_enabled` | 命令·确认 | 确认后启停任务；停用不会撤销已受理运行。 | `id` `requestId` `revision` `enabled` `confirmed` | — |
| `scheduled_task_source_candidates` | 查询 | 筛选已启用、已发布并允许导入原始行的数据库 SQL 查询接口；不读取源数据。 | — | `keyword` `page` `pageSize` |
| `scheduled_task_source_contract` | 查询 | 读取导入来源的精确 parametersJSON，包含前置查询所需的外部参数，不含内部取值。返回 importDatabases 时，每个导入来源必须明确选择一个获准的 sourceDatabase。不返回 SQL、凭据或查询结果。 | `id` | — |
| `scheduled_task_trigger_list` | 查询 | 分页读取计划触发和跳过原因。 | `taskId` | `page` `pageSize` |
| `scheduled_task_types` | 查询 | 列出已实现的定时任务类型。 | — | — |
| `scheduled_task_update_safe` | 命令·确认 | 未要求改名时保留原名，改名时用简洁中文，尽量不超过10个字。更新前用 scheduled_task_import_target_check 按相同 dorisPartialUpdate 核实目标，更新省略该字段保留原设置。按修订保存。已受理运行保留原快照。通知字段一起省略时保留，显式 NONE 才关闭。 | `id` `revision` `requestId` `name` `sourceVersionId` `rule` `definition` `confirmed` | `groupId` `membershipRevision` `notifyChannelIds` `notifyMode` |
| `scheduled_task_worker_status` | 查询 | 管理员只读查询 Worker 心跳状态、就绪能力和已登记的活动运行数量；状态是时点观测，不能证明某次任务完成或旧进程已停止。输入{}。 | — | — |
| `scheduled_task_workspace_acknowledge` | 命令·确认 | 仅在用户明确确认已核对外部副作用后，解除该中断运行对后续触发的阻塞；原运行仍保留待核对事实，不重跑。 | `id` `requestId` `revision` `confirmed` | — |
| `scheduled_task_workspace_create` | 命令·确认 | 名称用简洁易识别的中文，尽量不超过10个字。创建默认停用的工作空间脚本任务，按 definition 中的 connectionScope 和 networkMode 固定执行范围，默认不注入连接。依赖在运行时准备。 | `requestId` `name` `rule` `definition` `confirmed` | `groupId` `membershipRevision` `notifyChannelIds` `notifyMode` |
| `scheduled_task_workspace_run_now` | 命令·确认 | 手动运行工作空间脚本任务当前发布版本；同空间同入口已有手动或定时运行时拒绝新运行。使用 workspace_run_get 和 workspace_run_output 按相同 runId 查看执行和输出。 | `id` `requestId` `revision` `confirmed` | — |
| `scheduled_task_workspace_update_safe` | 命令·确认 | 未要求改名时保留原名，改名时用简洁中文，尽量不超过10个字。按修订更新工作空间定时配置并核对入口。省略连接范围和网络模式时保留原设置。已受理运行保留原快照，依赖在运行时准备。通知字段一起省略时保留，显式 NONE 才关闭。 | `id` `revision` `requestId` `name` `rule` `definition` `confirmed` | `groupId` `membershipRevision` `notifyChannelIds` `notifyMode` |

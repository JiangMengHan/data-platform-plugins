---
name: prod-data-platform-doris-imports
description: 线上：用 Stream Load 导入文件，或管理主 Doris 从 Kafka 持续消费的 Routine Load。跨数据库传查询结果用平台定时导入。
---

**当前环境：线上。** 只有用户对当前任务明确要求连接线上时才使用 `prod-data-platform` 对应的 MCP 工具，不混用测试服。环境不明确时先询问。只读授权不含写入。线上删除须先说明目标、影响和恢复限制，取得明确确认。

# Doris 导入管理

涉及字段来源、加工规则、条件依赖或版本绑定时，将[数据血缘](../lineage/SKILL.md)纳入开发和验收。变更生效后主动查重、创建或更新并双向复查，无需用户另行提醒。

文件或客户端字节用 Stream Load，Kafka 持续消费用 Routine Load。先[核对输入样式、输出字段与每张目标表](../development-standards/references/table-mapping.md)，包括多表路由、空值、坏行和重复导入影响。数据库查询结果搬运另见[平台定时任务](../scheduled-tasks/SKILL.md)。

查找工具、确认要求或必填参数时，按需查[本模块工具表](references/tools.md)。

Stream Load 的库表名须匹配 `^[A-Za-z_][A-Za-z0-9_]{0,63}$`，格式为 `csv` 或 `json`。分片上限为原始 512 KiB，SHA-256 用 64 位小写十六进制。`options` 仅支持 `column_separator`、`line_delimiter`、`columns`、`where`、`jsonpaths`、`json_root`、`strip_outer_array`、`read_json_by_line`、`max_filter_ratio`、`strict_mode`、`timezone`、`timeout`、`partitions`。值为最多 4096 字节的 UTF-8 字符串，不含控制字符。实际参数组合再由目标版本校验。

多项关联业务操作或单项高风险操作（含线上删除）先按[任务方案与高风险操作确认](../task-planning/SKILL.md)核对影响并取得明确认可。已批准的同一方案无需逐步重复确认。

规划、新建或改造导入作业与数据链路时，先读取[多项目数据开发规范](../development-standards/SKILL.md)。沿用已有 Topic、表和其他资源的真实名称及配置。

涉及业务数据或资源用途时，按[业务知识工作流](../knowledge/SKILL.md)优先检索，并按该技能主动记录符合条件的长期业务逻辑。

先调用 `connection_primary_doris_get`，取返回的 `connectionId`、`connection.runtimeGeneration`、主设置 `revision` 和数据库范围；主连接未设置、不可用或用户无管理员权限时说明原因，不切换身份或绕过。使用 `doris_sql_query` 安全查询内部 Catalog 的数据库列表。

Routine Load 的 SQL 字符串和反引号标识符不能含反斜杠。此限制只针对受审查的 SQL 文本，不限制 Kafka 消息或 Stream Load 文件中的数据。遇到 `invalid_input` 时按 [Doris SQL 字段原因码](../doris-tables/references/sql-workflow.md)核对。

直连 Kafka 时先核实 Topic 身份、分区、仍可读取的区间和各分区起点，不能假设会补读已有消息。用事务输出时还要核实下游是否按 `read_committed` 读取。按[从 Kafka 核对到 Doris](#从-kafka-核对到-doris)检查作业、批次和目标可见性。`RUNNING` 和消费位点都不能证明业务行已写齐。

### 暂停、恢复和停止

用户说“停一下”时先区分暂时暂停与永久终止。确认中列出数据库、作业名和 ID、当前状态、已派发任务及下游影响。不能确认用户要永久终止时不执行 `STOP`。`confirmationName` 由工具校验作业名，不能代替用户对不可恢复后果的明确认可。

- **暂停 `PAUSE`**：暂时中止调度，作业仍可管理；只有 `PAUSED` 状态可调用 `doris_routine_load_resume_checked` 恢复，通常从原消费进度继续。已派发的子任务可能继续完成，故不能保证暂停确认时数据立即停止变化；Kafka 数据保留不足也可能导致恢复失败。参考官方 [PAUSE ROUTINE LOAD](https://doris.apache.org/docs/4.x/sql-manual/sql-statements/data-modification/load-and-export/PAUSE-ROUTINE-LOAD/) 和 [RESUME ROUTINE LOAD](https://doris.apache.org/docs/4.x/sql-manual/sql-statements/data-modification/load-and-export/RESUME-ROUTINE-LOAD/)。
- **停止 `STOP`**：永久终止当前作业，状态为 `STOPPED`，不能通过 `RESUME` 重启；从作业生命周期看相当于移出活动任务，若以后还要导入，必须创建新的作业，并重新确认 Kafka 起始 offset 等配置，避免重复或漏读。停止本身不会删除已导入的目标表数据或 Kafka Topic。不要把停止当作“暂时停一下”；参考官方 [STOP ROUTINE LOAD](https://doris.apache.org/docs/4.x/sql-manual/sql-statements/data-modification/load-and-export/STOP-ROUTINE-LOAD/)。
- **查找停止的作业**：管理页面默认不勾选“包含历史”，停止后请在对应数据库勾选该项再查询。MCP 使用 `doris_routine_load_list` 时须显式传 `includeHistory:true`，对应 Doris 的 `SHOW ALL ROUTINE LOAD`；仅在 Doris 仍保留该历史时可查。未查到不能证明作业从未存在或已导入数据被删除。参考官方 [SHOW ROUTINE LOAD](https://doris.apache.org/docs/4.x/sql-manual/sql-statements/data-modification/load-and-export/SHOW-ROUTINE-LOAD/)。

查询终态作业示例，连接和修订值须替换为当次读取的实际值：

```json
{"connectionId":"<connectionId>","expectedRuntimeGeneration":2,"primaryRevision":3,"database":"<数据库>","state":"STOPPED","includeHistory":true,"page":1,"pageSize":20}
```

- `doris_routine_load_list` 传 `connectionId`、`expectedRuntimeGeneration`、`primaryRevision`、`database`、`page`、`pageSize`，可选 `keyword`、`state`、`includeHistory`。先指定数据库；名称包含筛选和状态筛选在有界完整结果上执行。超出服务端上限明确失败，不能当作空列表或完整结果。`includeHistory` 只包含 Doris 仍保留的终态作业，不保证永久历史。
- `doris_routine_load_tasks` 传相同固定上下文及列表返回的 `jobId`、`jobName`。查询前后核对 ID，但 Doris 不提供按 ID 原子查询语义，外部并发重建仍可能造成竞态。`STOPPED` / `CANCELLED` 作业不能查询当前子任务，平台返回 `doris_routine_tasks_unavailable`；请用 `includeHistory:true` 查看仍保留的作业历史。空列表表示当前无可见子任务，错误不表示空。
- `doris_sql_query` 也支持经库范围检查的 `SHOW [ALL] ROUTINE LOAD`、`SHOW ROUTINE LOAD TASK` 和 `SHOW LOAD`；返回列经筛选，Routine Load 的原始连接属性、进度 JSON 和错误不直接返回。需要结构化进度、属性与暂停原因时仍使用上述专用工具。原始 `SHOW CREATE ROUTINE LOAD` 未开放，不能据此绕开凭据保护。
- 用户明确确认后，使用 `doris_routine_load_pause_checked`、`doris_routine_load_resume_checked`、`doris_routine_load_stop_checked` 操作当前作业，传相同固定上下文、列表返回的 `jobId` / `jobName`、`confirmed:true`，以及调用前生成并保存的唯一 32 位小写十六进制 `attemptId`。暂停适用于运行中或待调度，恢复仅适用于已暂停，停止不可恢复且须传 `confirmationName` 等于完整作业名。发送前再次核对作业 ID、状态及可安全读取的属性；Doris 按名称执行，外部并发仍有无法消除的竞态。响应丢失时用 `doris_routine_load_attempt_get` 按原连接和 `attemptId` 查本人原操作，再按原操作编号及作业状态核对；无记录仍为未知，尝试编号用来关联原操作，不能凭编号自动重放。
- 创建和修改由用户或 Agent 编写、向用户完整展示并确认单条 SQL，调用 `doris_sql_execute`；传主连接 ID、运行代次、主设置修订、`namespace:{catalog:"internal",database:"库名"}` 和 `confirmed:true`。执行 `ALTER ROUTINE LOAD` 须在本人核对已有作业、位点和实际影响后同时提供 `impactConfirmed:true`。单表创建使用 `CREATE ROUTINE LOAD ... ON 表 ... FROM KAFKA`；单流多表省略 `ON`，须另传 `routineMultiTableConfirmed:true`，确认 Kafka 消息可以选择当前数据库中 Doris 账号有权写入的动态目标表，也包括将来新增的表。平台没有消息级表白名单，不能描述成只会写预先列出的几张表。修改使用 `ALTER ROUTINE LOAD`，须先暂停，再传列表中的 `routineJobId`。平台不自动暂停或恢复。修改 Kafka 分区 offset 可能跳读或重复消费，必须在确认时说明；未设置起始位置时，应按照所用 Doris 版本的默认规则解释，不代替用户假设。
- Kafka 密码、私钥等不得出现在普通 SQL 或聊天里。对每个敏感属性使用单独的字符串字面量 `'__DATA_PLATFORM_ROUTINE_SECRET_1__'` 至 `'__DATA_PLATFORM_ROUTINE_SECRET_8__'`；无法识别为已知非敏感项的参数同样按敏感处理。每个槽位单独调用 `sensitive_input_begin`，`action` 为 `doris_routine_sql`、`target` 为连接 ID，`context.dorisSql` 包含 `connectionId`、`runtimeGeneration`、`primaryRevision`、`catalog`、`database`、完整非秘密 `sql`、`routineSecretSlot`；修改时额外提供 `routineJobId`。让用户本人打开返回网页填写，再将各引用以 `routineSecrets:[{slot,inputRef}]` 传给 `doris_sql_execute`。SQL、连接、主设置、作业 ID 或槽位变化时重新申请；引用一次性有效。不要要求用户在聊天中粘贴秘密，也不要用脱敏的 `SHOW CREATE` 内容推测原凭据。
- 每次调用 `doris_sql_execute` 前生成并保存新的 32 位小写十六进制 `attemptId`，提交时一并提供；按原编号查证，不使用原编号或新编号重发结果不明确的命令。保留返回的 `operationId`；响应丢失时用 `doris_sql_attempt_get` 按原连接及 `attemptId` 查本人审计证据，有操作编号时先读 `doris_operation_get` 和原作业。仅当作业和实际目标可与原操作明确关联时，才能据此判断完成情况。禁止自动重放。当前状态可能由其他操作者改变，不能单凭现状证明原命令成功。证据不足时说明缺口。
- 返回字段只包括白名单信息；缺失计数、Topic、进度或 `pauseReason` 表示不可用，不转换为 0。`isMultiTable` 为 true / false 时来自 Doris，null 表示不可用；不要根据空表名猜测。暂停原因按已知 Doris 代码归一为 `manual`、`too_many_error_rows`、`create_tasks_failed`、`tasks_aborted`、`internal_error` 或 `cannot_resume`；后三类均不能单凭代码断定具体故障。作业属性、进度是受控子集；不会返回密码、原始错误、错误 URL 或原始 SQL。不要试图通过其他工具绕开敏感信息保护。

Routine Load 的动态多表范围固定在所选内部数据库，但具体表由消息选择，平台不提供目标表级白名单。显式删除语义仍被安全审查拒绝。参考文档解释 Doris 本身的行为，具体参数仍由目标版本判定。

## 从 Kafka 核对到 Doris

1. 用原发送回执核对 Topic 身份、分区、位置和保留范围。消息样本可能包含未提交或已中止的记录。
2. 如有[托管 Kafka](../resident-tasks/references/kafka.md#核对进度与吞吐)转换，核实原运行、发布入口、配置修订和分区提交进度。输入可能被过滤或拆分，用业务键或来源坐标关联输出，不能跨 Topic 比较位置。直连时跳过转换核对。
3. 用 `doris_routine_load_list` 和 `doris_routine_load_tasks` 核对作业、Topic、消费进度、事务和错误行数。再检查目标路由、过滤、时间窗与唯一键合并规则。按授权使用 `doris_sql_query` 查询必要的目标记录。
4. 分开报告已接收、已提交和目标可见的证据。若发送回执为分区 2 的位置 `"105"`，输入组下一位置为 `"106"`，只能说明已提交的进度覆盖该位置。不能据此断言 Doris 已有对应业务行。存在缺口时先列证据和影响，禁止自动重发、改位点或重建作业。

## Stream Load：客户端文件或数据流

大文件需区分“多个独立文件”和“同一操作的上传分片”。512 KiB 分片不能解除 128 MiB 单文件限制。先看[按完整记录切分和逐份核对](references/file-groups.md)，根据当前服务实际额度和 Doris 节点限额取较小值。

原样导入含换行、引号或反斜杠的字段时，优先评估 JSON 格式。对原始值做一次标准 JSON 序列化，文件里的 `\n` 表示实际换行，`\\n` 表示原文中的两个字符。不要先按 SQL 转义或把换行替换成空格。若从 SQL 写入改为导入，先核对原操作结果和目标连接，确认新方案后再提交。原结果未知时不得补写。

1. 先核对主 Doris 的连接 ID、运行代次、主设置修订、数据库与目标表。与用户确认 CSV/JSON 格式、列映射、分隔符、质量阈值和导入影响；不要静默放宽过滤比例。调用 `doris_stream_load_begin`，传固定连接上下文、`database`、`table`、`format`、可选 `options` 和调用方生成并保存的 `idempotencyKey`，确认后传 `confirmed:true`。已知文件大小和 SHA-256 时传 `expectedBytes`、`expectedSha256`。同一用户与幂等键的目标、选项和声明必须一致；响应丢失时先用 `doris_stream_load_get` 按该键查原操作。创建成功只表示预留暂存，不表示 Doris 已导入。
2. 只读取用户授权的客户端文件或流，不把客户端路径、服务器路径或 URL 当作平台文件来源。顺序读取实际字节，每片最多 **512 KiB 原始字节**，计算该片 SHA-256 小写十六进制，标准 base64 编码后调用 `doris_stream_load_append`，传 `operationId`、起始字节 `offset`、`dataBase64` 和 `sha256`。分片响应丢失时先调用 `doris_stream_load_get` 查看 `confirmedBytes`，再从已确认偏移继续；重复相同偏移、长度和摘要可返回原确认，不同内容或乱序会冲突。不要在聊天、工具结果或日志中展示文件内容、base64 或凭据。数据会经过 MCP 客户端和上下文；大量数据有协议开销。
   若宿主支持在不向模型暴露 MCP OAuth 令牌的情况下发送客户端原始字节，须在 begin 时先提供完整文件的 `expectedBytes` 和 `expectedSha256`，再使用同一平台的 `PUT /api/mcp/stream-loads/{operationId}/content?offset={confirmedBytes}`：由宿主安全携带同一 MCP resource 的 OAuth Bearer，设置 `X-Connection-ID`、`Content-Type: application/octet-stream` 和准确的 `Content-Length`，单次不超过 128 MiB。平台核对本人、连接和当前确认偏移，仍使用持久分片和审计；封存时复核整个文件的 SHA-256，上传只暂存，不等于导入。断线、并发上传或结果未知时先查原操作的 `confirmedBytes` 再从该处继续。宿主不支持安全复用授权时继续使用 MCP 分片，不要索要、复制或展示令牌，也不要传服务器路径或 URL。
3. 数据到齐后调用 `doris_stream_load_seal`；平台计算总摘要并核对声明，`size_mismatch` 或 `sha256_mismatch` 表示失败。封存后不能更改数据。提交前复核目标、摘要与导入影响，已有批准覆盖且无变化时沿用原确认，调用 `doris_stream_load_commit`（`confirmed:true`）；这是 Doris 写入的发送屏障，不要对不确定结果重新提交或更换 label。
4. 用 `doris_stream_load_get` 读取原操作。`doris_stream_connect_failed` 且 `effect=not_applied` 表示本次写入请求未发出，先检查节点和网络。原幂等键只关联原操作，不用于重新执行。`completed` 表示导入完成。`phase=failed` 且 `effect=applied` 说明有提交证据，`visibility=unconfirmed` 说明可见性未证实。稍后若 `visibility=visible`，按当前数据对账，原超时仍记为失败。旧服务的 `committed` 仅表示已提交。`failed` 应结合 `failureCode`、`effect` 及可用的加载与过滤计数说明。缺少计数不填零。`effect=unknown` 或 `label_conflict` 时，不能只看同名记录或空结果判断已写或未写。按原文件、摘要、目标和业务键只读对账，不重新提交。数据已齐则结束。有缺口按[补数决策](../recovery/references/import-failures.md#决定是否补数)先出方案，获批后只补仍缺失的记录。原操作记录和幂等键目前不自动删除。暂存过期后逻辑上不可上传，物理文件由后续新建操作的有界回收清理。
5. 如需尽早释放暂存，向用户说明影响并确认后调用 `doris_stream_load_cleanup`。它会取消尚未发送的上传或清理已终结操作的暂存，保留原操作与幂等记录；已发出的请求不能通过清理撤销。清理后的未发送操作不能继续上传或提交，若需要导入须明确创建新的操作与幂等键。

默认单文件 128 MiB、全局暂存额度 1 GiB、32 个已预留操作，过期时间 24 小时。每个服务实例默认最多 4 个原始上传和 4 个分片写入，实际以服务器配置为准。手动提交由 API 按负载控制，繁忙时可能拒绝新提交。Worker 的导入批次等待数不能代表手动提交结果，已开始的提交不会因降载自动撤回。按原操作核实回执，不自动重发。平台当前仅接受 ASCII 标识符及受控参数；网络需显式允许 Doris SQL 与发现的 FE/BE HTTP 节点。单节点 4.0.8-rc02、PLAINTEXT 的测试结果不代表 4.1、多节点或 TLS 已验收。

理解参数、时序和版本限制时读取 [Doris 导入参数与官方来源](references/import-parameters.md)。实际部署版本和官方当前 4.x 文档可能不同；当前共享测试为 4.0.8-rc02，不代表 4.1 已验证。

涉及 Routine Load 的选型、复杂配置或问题排查时，必须读取 [Routine Load 能力、完整参数和边界](references/routine-load-reference.md)，包括单流多表、映射转换、Kafka 属性、质量阈值、生命周期、官方文档分歧及当前平台支持矩阵。参考中的 Doris 原生能力不自动成为本平台 MCP 能力。

处理停止后重建、Kafka 保留过期、数据质量和目标表故障时，还须读取 [Routine Load 恢复与故障演练](references/routine-load-recovery.md)；不要仅凭 offset 或停止状态推断已成功入库，也不要自动跳过、重放或补发业务数据。

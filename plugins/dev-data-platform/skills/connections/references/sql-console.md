# SQL 工作台

使用 `connection_list`、`connection_get` 确认目标，再使用 `sql_console_metadata` 按 `connectionId`、`expectedRuntimeGeneration` 和 `kind`（`namespaces`、`tables`、`columns`）读取该账号可见的数据库、表或字段。读取表、字段时分别提供 `database`、`table`；表支持 `keyword` 和 `page`，每页最多 200 个，`truncated:true` 时递增 `page` 继续读取，没有固定总数上限。

SQL Server 还支持 `kind:schemas`，提供 `database`、`page` 分页读取包含可见表或视图的业务 Schema；结果的 `schemas[].name` 是原始名称，不包含 `sys` 和 `INFORMATION_SCHEMA`。按 Schema 浏览对象时，使用 `kind:tables` 并提供 `database`、`schema` 和 `objectType:table` 或 `view`，可用 `keyword` 筛选该 Schema 的对象名。返回项除兼容原有的 `name`、`type`，还提供独立的 `schema`、`objectName`。读取字段时使用 `kind:columns` 并提供 `database`、`schema`、`objectName`、`page`，Schema 和对象名称均传原文，不要拼接 `schema.objectName` 或自行加标识符引号。系统视图可将 `schema` 设为 `sys` 或 `INFORMATION_SCHEMA`，并指定 `objectType:view`。Schema 与 SQL Server 新字段列表每页最多 200 项，`truncated:true` 时递增 `page`；旧式 `table` 字段查询及其他数据库的字段截断语义不变。

跨页不是一致性快照，对象变化可能导致重复或遗漏；分页结果单页超出字节限制时整体失败，不能将部分结果当作完整页。数据库及旧字段列表的截断须单独处理。SQL Server 的列库结果可见不代表能够进入该库；`database_access_denied` 表示本次访问被拒，不能视为空库。元数据结果可能受账号权限过滤，空列表不能证明对象不存在。原 `connection_namespaces`、`connection_tables`、`connection_columns` 保留各自的固定库范围。SQL 执行使用所选已保存连接的数据库账号；实际权限由数据库账号决定，不能把受控查询工具的固定库限制视为该账号本身的权限边界。先核对环境、连接 ID、当前 `runtimeGeneration` 和数据库，再向用户展示完整 SQL 及目标，取得本次明确确认。平台账号须为管理员；工具连接授权不等于业务写入或连接线上的授权。

## 核对受控只读查询

网页工作台和 `sql_console_query_start` 只执行受控单条 SELECT。传 `connectionId`、`expectedRuntimeGeneration`、事先生成的唯一 `attemptId`、`sql` 及可选 `database`、`maxRows`。默认最多显示 1000 行，最长 15 秒，连接超时更短时按较短值。数据库会话参数以连接配置为准，平台保留只读、完整性和停止核验所需的保护。

用原 `connectionId`、`attemptId` 调用 `sql_console_query_get`，分开报告以下三项。丢响应、查无记录或结果不可取时都不自动重提。

- **执行结果**看 `phase`。成功时 `rowCount` 是返回行数，`truncated=true` 表示还有更多行。失败时读取 `errorCode` 和 `errorMessage`。`stop_unknown` 表示当时未能确认停止，后续有停止证据也不能改报成功或取消。
- **服务端结果**看 `resultAvailable` 和 `resultState`。`available` 可读取，`pending` 尚未结束，`not_applicable` 无可交付结果。`expired` 已过保留期，`not_cached` 表示未保留，`unavailable` 表示暂不可取，例如进程重启。`resultExpiresAt` 是最晚保留时间，结果最多缓存 60 秒。成功但结果过期时保留成功、行数和截断事实，不报零行。
- **停止证据**看 `stopEvidence`。`completion` 代表已确认完成读取，`lease` 和 `not_started` 分别表示原租约证明已停止或未开始执行。`pending`、`unconfirmed`、缺失证据都不能证明已停止。旧服务只在部分场景给出 `stopConfirmed:true`，按原阶段和实际证据说明。

用户明确要求停止时，用 `sql_console_query_cancel` 传原连接、尝试号及 `confirmed:true`，再查原编号。受理取消、超时或会话消失都不证明已停。需要查看租约时按原连接 `id` 用 `native_read_leases_page` 逐页核对，优先用 `leaseIdText` 精确匹配字符串 ID，旧版保留 `leaseId` 的原始数字文本。未列出也不能直接推断已停。仅获准主动核对后才用 `native_read_lease_reconcile`，传原连接 `id`、字符串 `leaseId` 和最新 `revision`，该调用可能回收租约。证据不足保留未知。

## 独立执行

修改数据或执行 DDL 前，在授权范围内核对最终 SQL、实际涉及的库表和过滤条件。跨库对象也要确认。覆盖、删除和批量操作按[删除与批量变更确认](../../task-planning/references/destructive-changes.md)说明影响及恢复路径。不得通过工作台、脚本或其他入口绕过 Doris 管理等工具明确拒绝的操作。用户只要求查看时，优先使用与任务匹配的受控只读入口。

危险操作另按[影响确认规则](../../connect/references/effects.md)明确核实，必要时同时传 `impactConfirmed:true`。`sql_console_execute` 接收 `connectionId`、`expectedRuntimeGeneration`、可选初始 `database`、唯一 `attemptId`、完整 `sql`、`confirmed:true` 和可选 `maxRows`/`maxBytes`，继续支持经本人授权的数据库写入、DDL 和其他命令。每次调用使用独立会话并在调用结束时关闭，不能跨调用保留事务、临时表或变量。平台仅对可证明安全的无状态只读查询在断线时最多自动重试一次，视图等无法证明安全的来源及写入不会自动重放。所有语句均可能产生副作用，包括 SELECT 和存储过程；在用户确认前不得调用。SQL、结果和凭据不得写入普通日志或持久笔记；不得把密码、密钥或其他秘密放进聊天或 MCP 参数，涉及秘密时使用相应的受保护输入功能或由本人通过安全渠道处理。

返回的 `resultText` 是精确 JSON 文本，`sets` 各自包含 `columns` 与 `rows`；多结果集独立显示，数字按精确文本处理。`affectedRowsAvailable:false` 表示驱动未提供可信影响行数；空结果集不等于影响行数为零。结果受行数、字段、字节与时间预算约束；超限或断连后的执行结果可能未知，不能视为未执行。

**先看本次回执的 `effect`。** `isError:true` 且 `effect=not_applied` 表示已确认本次操作未生效。直接向用户说明具体失败原因和修正办法，保留操作编号，不再发起待核对流程。例如 `database_access_denied` 应检查数据库账号对目标表的权限，`database_column_exists` 应核对字段，`database_sql_syntax` 应检查方言和语法。不要因此退出平台登录或自动重试。只读查询 `phase=failed` 时优先使用 `errorMessage` 及 `errorCode`。旧服务可能只返回错误码。

五类数据库均按已识别的数据库错误和执行阶段判断。Doris 对不同失败可能返回相同的通用错误。工作台会对可识别的单条加列语句在发送前检查当前账号的授权和已有字段，检查不完整时仍由数据库判断。不要从通用错误推断权限、成功或未执行。存储过程、多语句、已开始返回结果的操作或多步写入可能已经部分生效。

若原响应丢失、返回 `effect=unknown` 或超时断连后缺乏确定回执，使用 `sql_console_attempt_get` 按相同 `connectionId` 和原 `attemptId` 核对。`failed` 和 `denied` 都是明确的未成功状态，有 `code`、`message` 时直接反馈。缺失或 `unknown` 仍是未知，不能自动重试或把不存在的记录当作未执行。审计 `succeeded` 证明数据库确认了该语句，不证明任何事务已提交；独立会话关闭可能使未提交事务回滚，不能假定回滚已确认。

已有 `data_api_workbench_query` 是受限只读工作台，适合无需任意 SQL 的单条查询；`doris_sql_query`、`doris_sql_execute` 仍保留各自的守卫、敏感输入和审计恢复契约。不要把新工作台作为绕过凭据保护的方式。

## 手动执行 SQL

用户要求的数据库操作缺少对应工具，或当前插件不支持所需语法时，主动生成 SQL 并提示用户手动执行。已知不支持就直接说明“插件未提交”，不用发命令试错。若已经调用工具，先凭 `effect=not_applied` 等明确证据确认本次未生效，再说明具体限制。多步任务只给出仍需执行的语句，标明已完成的步骤。

1. **核对目标。** 写明环境、连接、数据库和对象，按引擎区分 Catalog 或 Schema。用已获准的只读信息核对当前定义、目标版本和方言。缺少关键定义时列出待补信息，可给标明“不可直接执行”的模板，不猜测字段属性。
2. **交付语句。** 在独立的 `sql` 代码块中给出可复制的完整 SQL，明确限定对象，保留未要求修改的属性。说明数据和下游影响、必要的备份及恢复限制。提示用户“请核对目标和影响后，使用已获授权的账号在数据库客户端中手动执行”。管理端网页 SQL 工作台只支持只读查询。涉及删除或覆盖时按[高风险操作要求](../../task-planning/references/destructive-changes.md)核对范围和恢复条件。不得输出密码、令牌或连接串。
3. **给出核验方法。** 将只读检查语句与变更分开放，说明预期结果。异步操作还需核对原生作业和实际结构。手动执行后按授权复查，确认结果前暂停依赖该变更的步骤。

缺少确认时先确认。权限被拒时说明原拒绝和所需权限，可在已授权范围内提供 SQL 供有权限的人员审核，不能换身份或改用其他入口代执行。引擎不支持或 SQL 有误时先修正方案。若已受理、可能部分生效、响应丢失或结果未知，按[原请求核对](../../recovery/references/commands.md)，不自动重发，也不建议用户手动重跑。

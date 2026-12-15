# SQL 工作台

使用 `connection_list`、`connection_get` 确认目标，再使用 `sql_console_metadata` 按 `connectionId`、`expectedRuntimeGeneration` 和 `kind`（`namespaces`、`tables`、`columns`）读取该账号可见的数据库、表或字段。读取表、字段时分别提供 `database`、`table`；表支持 `keyword` 和 `page`，每页最多 200 个，`truncated:true` 时递增 `page` 继续读取，没有固定总数上限。

SQL Server 还支持 `kind:schemas`，提供 `database`、`page` 分页读取包含可见表或视图的业务 Schema；结果的 `schemas[].name` 是原始名称，不包含 `sys` 和 `INFORMATION_SCHEMA`。按 Schema 浏览对象时，使用 `kind:tables` 并提供 `database`、`schema` 和 `objectType:table` 或 `view`，可用 `keyword` 筛选该 Schema 的对象名。返回项除兼容原有的 `name`、`type`，还提供独立的 `schema`、`objectName`。读取字段时使用 `kind:columns` 并提供 `database`、`schema`、`objectName`、`page`，Schema 和对象名称均传原文，不要拼接 `schema.objectName` 或自行加标识符引号。系统视图可将 `schema` 设为 `sys` 或 `INFORMATION_SCHEMA`，并指定 `objectType:view`。Schema 与 SQL Server 新字段列表每页最多 200 项，`truncated:true` 时递增 `page`；旧式 `table` 字段查询及其他数据库的字段截断语义不变。

跨页不是一致性快照，对象变化可能导致重复或遗漏；分页结果单页超出字节限制时整体失败，不能将部分结果当作完整页。数据库及旧字段列表的截断须单独处理。SQL Server 的列库结果可见不代表能够进入该库；`database_access_denied` 表示本次访问被拒，不能视为空库。元数据结果可能受账号权限过滤，空列表不能证明对象不存在。原 `connection_namespaces`、`connection_tables`、`connection_columns` 保留各自的固定库范围。SQL 执行使用所选已保存连接的数据库账号；实际权限由数据库账号决定，不能把受控查询工具的固定库限制视为该账号本身的权限边界。先核对环境、连接 ID、当前 `runtimeGeneration` 和数据库，再向用户展示完整 SQL 及目标，取得本次明确确认。平台账号须为管理员；工具连接授权不等于业务写入或连接线上的授权。

网页 SQL 工作台只允许受控的只读查询；SQL 未写 LIMIT 时服务端按最大行数改写，并设置时间等预算。受限查询可用 `sql_console_query_start`，传入 `connectionId`、`expectedRuntimeGeneration`、可选 `database`、事先生成的唯一 `attemptId`、`sql` 及可选 `maxRows`。默认最多显示 1000 行、超时 15 秒；用 `sql_console_query_get` 查询状态及结果，`truncated:true` 表示结果还有更多行。结果仅在服务内最多保留 60 秒，也可能因进程内缓存额度不足而未保存，不提供跨重启保证；即使 `phase=succeeded` 也须检查 `resultAvailable`，不可用不是空结果。提交响应丢失时按原编号核对，不重复提交；查不到记录不证明未执行。

数据库会话参数以连接上的配置为准，未配置时不自动设置额外的数据库资源参数；只读、完整性和停止核对所需的保护仍生效。平台侧超时会请求原生停止，不能保证数据库端一定及时停止。

用户要求停止时，用 `sql_console_query_cancel` 传原连接、查询编号及 `confirmed:true` 请求数据库原生取消，再用 `sql_console_query_get` 核对。取消受理不等于查询已经停止；`stop_unknown` 表示证据不足，应按返回的 `leaseId` 到连接的读取租约核对；先通过 `native_read_leases_page` 找到该租约的字符串 ID 和最新 `revision`，再按任务授权调用 `native_read_lease_reconcile`，传原连接 `id`、字符串 `leaseId` 和 `revision`。证据不足仍保持未知，不能因断开或看不到会话推断原查询已停止。后续返回 `stopConfirmed:true` 只表示原读取租约已有停止证据，原查询的结果仍不可用，不能推断其完成或取消结果。数据库及账号权限影响停止能力和证明范围。

修改数据或执行 DDL 前，在授权范围内核对最终 SQL、实际涉及的库表和过滤条件。跨库对象也要确认。覆盖、删除和批量操作按[删除与批量变更确认](../../task-planning/references/destructive-changes.md)说明影响及恢复路径。不得通过工作台、脚本或其他入口绕过 Doris 管理等工具明确拒绝的操作。用户只要求查看时，优先使用与任务匹配的受控只读入口。

`sql_console_execute` 接收 `connectionId`、`expectedRuntimeGeneration`、可选初始 `database`、唯一 `attemptId`、完整 `sql`、`confirmed:true` 和可选 `maxRows`/`maxBytes`，继续支持经本人授权的数据库写入、DDL 和其他命令。每次调用使用独立会话并在调用结束时关闭，不能跨调用保留事务、临时表或变量。平台仅对可证明安全的无状态只读查询在断线时最多自动重试一次，视图等无法证明安全的来源及写入不会自动重放。所有语句均可能产生副作用，包括 SELECT 和存储过程；在用户确认前不得调用。SQL、结果和凭据不得写入普通日志或持久笔记；不得把密码、密钥或其他秘密放进聊天或 MCP 参数，涉及秘密时使用相应的受保护输入功能或由本人通过安全渠道处理。

返回的 `resultText` 是精确 JSON 文本，`sets` 各自包含 `columns` 与 `rows`；多结果集独立显示，数字按精确文本处理。`affectedRowsAvailable:false` 表示驱动未提供可信影响行数；空结果集不等于影响行数为零。结果受行数、字段、字节与时间预算约束；超限或断连后的执行结果可能未知，不能视为未执行。

**先看本次回执的 `effect`。** `isError:true` 且 `effect=not_applied` 表示已确认本次操作未生效。直接向用户说明具体失败原因和修正办法，保留操作编号，不再发起待核对流程。例如 `database_access_denied` 应检查数据库账号对目标表的权限，`database_column_exists` 应核对字段，`database_sql_syntax` 应检查方言和语法。不要因此退出平台登录或自动重试。只读查询 `phase=failed` 时优先使用 `errorMessage` 及 `errorCode`。旧服务可能只返回错误码。

五类数据库均按已识别的数据库错误和执行阶段判断。Doris 对不同失败可能返回相同的通用错误。工作台会对可识别的单条加列语句在发送前检查当前账号的授权和已有字段，检查不完整时仍由数据库判断。不要从通用错误推断权限、成功或未执行。存储过程、多语句、已开始返回结果的操作或多步写入可能已经部分生效。

若原响应丢失、返回 `effect=unknown` 或超时断连后缺乏确定回执，使用 `sql_console_attempt_get` 按相同 `connectionId` 和原 `attemptId` 核对。`failed` 和 `denied` 都是明确的未成功状态，有 `code`、`message` 时直接反馈。缺失或 `unknown` 仍是未知，不能自动重试或把不存在的记录当作未执行。审计 `succeeded` 证明数据库确认了该语句，不证明任何事务已提交；独立会话关闭可能使未提交事务回滚，不能假定回滚已确认。

已有 `data_api_workbench_query` 是受限只读工作台，适合无需任意 SQL 的单条查询；`doris_sql_query`、`doris_sql_execute` 仍保留各自的守卫、敏感输入和审计恢复契约。不要把新工作台作为绕过凭据保护的方式。

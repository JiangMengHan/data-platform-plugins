# 工具用途、限制与参数

先按用途选工具，再核对影响和参数。表内为源码声明的根字段，空格分隔。嵌套结构、互斥或按条件必填项看本次工具签名和该技能流程。部署缺少工具或字段时停止依赖它的步骤，不擅自删参数。

命令·确认、命令·确认影响和确认指纹的测试须在本人明确认可本次操作后传 `confirmed: true`。标为确认影响的工具遇危险操作还须明确授权并传 `impactConfirmed: true`。无确认字段仍需相应授权。查询可能执行 SQL、读取敏感结果或消耗资源。`PROFILE` 须明确同意并传 `confirmExecution: true`。

| 工具 | 行为 | 用途与限制 | 声明必填 | 其他根字段 |
|---|---|---|---|---|
| `doris_operation_get` | 查询 | 按 operationId 读取 Doris SQL 命令或 Routine Load 管理命令的持久状态及非秘密目标。异步 DDL 的 verification.queries 是只读核对建议，不关联最新作业。Stream Load 使用 doris_stream_load_get 查询原导入 operationId。不重新发送命令。 | `operationId` | — |
| `doris_operation_inspect` | 可修复审计 | 按 operationId 核对持久结果；仅对已有明确回执修复待确认审计，不重新发送 SQL。缺少 Doris 证据时继续待核对。 | `operationId` | — |
| `doris_sql_attempt_get` | 查询 | 按连接和原 attemptId 读取本人提交审计。status=succeeded 且 phase=accepted 只代表已受理，按 operationId 核对。证据不足保留未知，不重发。 | `connectionId` `attemptId` | — |
| `doris_sql_execute` | 命令·确认影响 | 用户确认完整 SQL 后执行单条可审查的非删除 Doris SQL。覆盖写入、更新、MERGE、影响原对象的变更须额外明确 impactConfirmed:true。单条纯注释同步核对。内部表普通加列、添加或构建索引成功提交仅返回 phase=accepted，按 verification.queries 观察作业及结构，不能据同名作业报告完成。平台不接受字符串和反引号标识符中的反斜杠，原文导入可另行确认 JSON Stream Load。调用前生成并保存 attemptId，明确拒绝按 code、message、fieldErrors 和 effect=not_applied 反馈，结果未知时用 doris_sql_attempt_get 核对，不得重放。单流多表创建须确认 routineMultiTableConfirmed，消息可写入所选数据库内动态目标表，平台没有表白名单。秘密使用受保护输入。 | `confirmed` `attemptId` `connectionId` `expectedRuntimeGeneration` `sql` | `impactConfirmed` `inputRef` `namespace` `primaryRevision` `routineJobId` `routineMultiTableConfirmed` `routineSecrets` |
| `doris_sql_query` | 查询 | 管理员通过已保存且启用的 Doris 连接执行单条只读 SQL，支持经审查的 SELECT/EXPLAIN、库表及分区、Tablet、导入作业等元数据查询。平台不接受字符串和反引号标识符中的反斜杠。连接范围与结果预算独立生效，敏感列会过滤，未知语法和不可验证内容会拒绝。 | `connectionId` `expectedRuntimeGeneration` `sql` | `maxBytes` `maxRows` `namespace` `primaryRevision` |

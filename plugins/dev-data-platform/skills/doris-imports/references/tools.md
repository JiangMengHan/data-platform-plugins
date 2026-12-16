# 工具用途、限制与参数

先按用途选工具，再核对影响和参数。表内为源码声明的根字段，空格分隔。嵌套结构、互斥或按条件必填项看本次工具签名和该技能流程。部署缺少工具或字段时停止依赖它的步骤，不擅自删参数。

命令·确认、命令·确认影响和确认指纹的测试须在本人明确认可本次操作后传 `confirmed: true`。标为确认影响的工具遇危险操作还须明确授权并传 `impactConfirmed: true`。无确认字段仍需相应授权。查询可能执行 SQL、读取敏感结果或消耗资源。`PROFILE` 须明确同意并传 `confirmExecution: true`。

| 工具 | 行为 | 用途与限制 | 声明必填 | 其他根字段 |
|---|---|---|---|---|
| `doris_routine_load_attempt_get` | 查询 | 按本人、连接和原 attemptId 核对 Routine Load 操作；缺少唯一证据时保持 unknown。 | `connectionId` `attemptId` | — |
| `doris_routine_load_list` | 查询 | 只读查询指定数据库内主 Doris 的 Routine Load 作业；isMultiTable 标识动态多表，null 表示未知。默认不含终态，查询已停止作业须传 includeHistory:true。历史只包含 Doris 尚保留的记录；结果有界，不返回凭据或原始错误。 | `connectionId` `expectedRuntimeGeneration` `primaryRevision` `database` `page` `pageSize` | `includeHistory` `keyword` `state` |
| `doris_routine_load_pause_checked` | 命令·确认 | 确认后暂停指定 Routine Load，已派发的子任务可能继续完成；先保存 attemptId，结果未知时按原编号核对，不重放。 | `confirmed` `connectionId` `expectedRuntimeGeneration` `primaryRevision` `database` `jobId` `jobName` `attemptId` | `confirmationName` |
| `doris_routine_load_resume_checked` | 命令·确认 | 确认后恢复暂停的 Routine Load，需核对 Kafka 数据仍在保留期内；先保存 attemptId，结果未知时按原编号核对，不重放。 | `confirmed` `connectionId` `expectedRuntimeGeneration` `primaryRevision` `database` `jobId` `jobName` `attemptId` | `confirmationName` |
| `doris_routine_load_stop_checked` | 命令·确认 | 确认后永久停止指定 Routine Load，不可恢复；再次导入需新建作业并核对 Kafka 起点。先保存 attemptId，结果未知时按原编号核对，不重放。 | `confirmed` `connectionId` `expectedRuntimeGeneration` `primaryRevision` `database` `jobId` `jobName` `attemptId` | `confirmationName` |
| `doris_routine_load_tasks` | 查询 | 只读查询作业当前子任务；已停止或取消的作业不可查询子任务，请在包含历史的作业列表中查看。需传作业 ID、名称和主 Doris 固定上下文。 | `connectionId` `expectedRuntimeGeneration` `primaryRevision` `database` `jobId` `jobName` | — |
| `doris_stream_load_append` | 命令·无确认字段 | 按偏移追加受限 base64 分片；响应丢失先查询确认偏移，不回显数据。 | `operationId` `offset` `dataBase64` `sha256` | — |
| `doris_stream_load_begin` | 命令·确认 | 确认目标和导入选项后创建或取得同一幂等操作；创建本身不会写入 Doris。 | `confirmed` `connectionId` `expectedRuntimeGeneration` `primaryRevision` `idempotencyKey` `database` `table` `format` | `expectedBytes` `expectedSha256` `options` |
| `doris_stream_load_cleanup` | 命令·确认 | 确认清理本人未发送或已终结操作的暂存文件，保留操作和幂等记录；不能取消已发送的导入。 | `confirmed` `operationId` | — |
| `doris_stream_load_commit` | 命令·确认 | 确认后至多发送一次封存内容；结果未知只核对原操作，不重发。 | `confirmed` `operationId` | — |
| `doris_stream_load_get` | 查询 | 按本人操作 ID 或幂等键查看原导入状态，不返回文件内容。 | — | `idempotencyKey` `operationId` |
| `doris_stream_load_inspect` | 命令·无确认字段 | 按原连接和 label 核对事务状态；UNKNOWN 或记录缺失不表示未执行。 | `operationId` | — |
| `doris_stream_load_seal` | 命令·无确认字段 | 计算并核对总长度和摘要并封存；不触发 Doris 导入。 | `operationId` | — |

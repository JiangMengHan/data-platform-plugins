# 工具用途、限制与参数

先按用途选工具，再核对影响和参数。表内为源码声明的根字段，空格分隔。嵌套结构、互斥或按条件必填项看本次工具签名和该技能流程。部署缺少工具或字段时停止依赖它的步骤，不擅自删参数。

命令·确认、命令·确认影响和确认指纹的测试须在本人明确认可本次操作后传 `confirmed: true`。标为确认影响的工具遇危险操作还须明确授权并传 `impactConfirmed: true`。无确认字段仍需相应授权。查询可能执行 SQL、读取敏感结果或消耗资源。`PROFILE` 须明确同意并传 `confirmExecution: true`。

| 工具 | 行为 | 用途与限制 | 声明必填 | 其他根字段 |
|---|---|---|---|---|
| `data_api_cache_clear` | 命令·确认 | 确认后按 namespace revision 推进持久 epoch 并清理；可提前保存 attemptId，丢响应通过 operation_attempt_get 查证。 | `namespaceId` `revision` `confirmed` | `attemptId` |
| `data_api_cache_current_namespace` | 查询 | 读取当前发布实际绑定的 RAW 命名空间。 | `id` | — |
| `data_api_cache_delete_entry` | 命令·确认 | 确认后删除指定 entry/fence 代次；旧回源不能写回当前代。 | `namespaceId` `revision` `confirmed` `entryId` `generation` | `attemptId` |
| `data_api_cache_entries` | 查询 | 分页读取当前命名空间条目元数据与稳定 key/fence。 | `namespaceId` | `page` `pageSize` |
| `data_api_cache_entry` | 查询 | 管理员按实际结构化 key 读取条目；内容须显式 includeContent，受字节限额并仅作文本。 | `namespaceId` `keyJSON` | `includeContent` `maxBytes` |
| `data_api_cache_namespace` | 查询 | 读取命名空间权威 revision/epoch 与绑定。 | `namespaceId` | — |
| `data_api_cache_namespaces` | 查询 | 按接口分页读取实际 RAW 缓存命名空间。 | `id` | `page` `pageSize` |
| `data_api_cache_operation` | 查询 | 按原操作编号核对持久缓存失效事实，不凭当前内存键推断结果。 | `operationId` | — |
| `data_api_cache_prune` | 命令·确认 | 确认后有界维护指定时刻之前的历史 epoch，不回退当前代。 | `namespaceId` `revision` `confirmed` `before` | `attemptId` `limit` |
| `data_api_call_get` | 查询 | 按 callId 核对发起人、执行主体、选版、执行和交付。traceId 可查执行节点，未记录不能推断未执行。 | `callId` | — |
| `data_api_call_list` | 查询 | 按时间、接口、入口、用途、任务或操作编号分页检索逻辑调用，包含预览、RAW 和写入。结果为尽力记录的摘要，写入以原审计及回执为准。 | — | `actorId` `apiId` `apiType` `callId` `channel` `entryPoint` `from` `operationId` `ownerId` `page` `pageSize` `purpose` `requestId` `status` `taskRunId` `to` `versionId` |
| `data_api_query_log_get` | 查询 | 读取单次脱敏查询诊断与固定调用树身份。detailCoverage 列出参数和阶段摘要的总数、省略数与原因，旧记录可能缺失。stages&#91;&#93;.nativeState 是原生读取停止状态的尽力观察，缺失不代表已经停止。 | `logId` | — |
| `data_api_query_logs` | 查询 | 按日期、接口、版本、trace、状态、类型或来源分页读取脱敏日志；summaryOnly 可只取摘要。detailCoverage 标明参数和阶段的保留及省略情况。无 SQL、参数值或结果正文。 | — | `apiId` `apiType` `from` `page` `pageSize` `source` `status` `summaryOnly` `to` `traceId` `versionId` |
| `data_api_query_trace` | 查询 | 读取指定 trace 的有界已保留调用节点；区分节点截断与节点内详情省略（detailCoverage），标明缺失父节点与保留窗口，不保证覆盖全部执行。 | `traceId` | `limit` |
| `native_read_lease_reconcile` | 可回收租约 | 按连接id、leaseId和revision核对原生读取占用；根据实际状态回收，不以超时认定外部读取结束。 | `id` `leaseId` `revision` | — |
| `native_read_leases` | 查询 | 按连接id查询原生读取事实；停止状态未知时保留真实leaseId/revision再reconcile，不终止外部查询。记录不作为新查询的并发名额。 | `id` | — |
| `native_read_leases_page` | 查询 | 按连接有界游标分页查询原生读取事实，返回 hasMore 和 nextCursor；不终止外部查询。 | `id` | `cursor` `pageSize` |
| `operation_attempt_get` | 查询 | 按工具名、本人保存的可选 attemptId 和可选结果资源 ID 核对唯一原审计。Kafka 发送有完整证据时附 partition 和字符串 offset。证据缺失或有歧义时保留 unknown，不能重放。 | `tool` `attemptId` | `resourceId` |
| `operation_log_actions` | 查询 | 无参数读取已登记审计动作及模块，不执行操作。 | — | — |
| `operation_log_actors` | 查询 | 无参数读取操作日志操作者筛选候选，按稳定ID筛选。 | — | — |
| `operation_log_get` | 查询 | 按审计操作id读取安全操作日志，与业务请求编号不同。 | `id` | — |
| `operation_log_list` | 查询 | 在filter对象中提供分页、日期、操作者及身份域、模块、channel、entryPoint、requestId、runId 筛选，读取统一操作日志；条件不放在根级。 | `filter` | — |

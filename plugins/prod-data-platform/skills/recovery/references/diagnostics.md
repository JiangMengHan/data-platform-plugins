# 诊断与RAW缓存

核对操作日志时用 `operation_log_actions`、`operation_log_actors` 读取筛选项，`operation_log_list` 的分页、操作者、模块与时间放入 `filter`。可在 filter 内按 channel、actorDomain、entryPoint、requestId、runId 精确筛选。管理端网页、报表客户端、MCP 和独立上传分别是 admin_web、portal_web、mcp 和 mcp_upload。已知操作号用 `operation_log_get`。

`data_api_cache_current_namespace` 找当前发布绑定，`data_api_cache_namespaces` 查历史空间，`data_api_cache_namespace` 复核 revision 和 epoch。用 `data_api_cache_entries` 读取结构化 key 和 fence，`data_api_cache_entry` 默认只看元数据。获准删除单条时用 `data_api_cache_delete_entry` 绑定已读代次。

先按资源/运行的稳定身份定位执行日志或Trace，再读取详情。`data_api_query_logs` 可使用 `apiId`、`versionId`、`traceId`、`status` 精确筛选；定位时使用 `summaryOnly:true`，将列表项 `id` 作为 `logId` 传给 `data_api_query_log_get` 读取详情；未传 from/to 时默认查询最近七天，实际保留期以服务配置为准。from/to使用含时区RFC3339时间，例如2026-10-29T00:00:00+08:00，不能只传日期；统一操作日志用filter对象传分页、时间、操作者ID和模块，不把筛选放根级。operationId关联审计，不替代命令幂等UUID。

## 日志的覆盖范围

接口日志只记录脱敏摘要。异步队列满、写入失败、超出保留期都可能查不到记录，`FIXED_DATA` 不进入该日志。查不到时报告「未取得诊断证据」，不能断言没有执行或重跑。不要拼取 SQL、原始参数或秘密。查询失败不会因此产生操作审计。

- 列表、详情及 `data_api_query_trace` 的节点可有 `detailCoverage.parameter` 与 `detailCoverage.stage`。分别读 `total`、`retained`、`omitted` 和 `truncated`。参数摘要最多 200 项，阶段最多 64 项。`overLimit` 统计超过项数预算的数量，`longName` 统计超过 128 字符的参数名，`undeclared` 只统计未声明的输入键，不记录键名。旧记录缺少覆盖数据时说明范围未知。
- 例如参数为 201 项，保留 200 项、`overLimit=1` 时，只省略一项参数摘要。执行状态和 FINAL 仍按原回执判断，不能据此推断业务结果截断。
- Trace 最外层的 `truncated` 只指调用节点列表。另看 `retainedFrom`、`observedAt`、`missingParentRunIds` 和 `treeIssues`。即使列表未截断也不保证记录了所有节点。需看实际阶段时将节点 `id` 传给 `data_api_query_log_get` 的 `logId`。
- SQL 阶段 `nativeState` 是驱动观测。`not_started` 表示驱动判断未开始，`stopped` 表示驱动确认停止，`stop_unknown` 表示停止状态不明。字段缺失或阶段省略均不能证明已停止。普通接口未建立工作台查询的持久租约，按[工作台原查询](../../connections/references/sql-console.md)核对时不要混用编号。

## RAW 缓存

RAW缓存是源结果，不是经过transform/lookup/summary的当前FINAL。先列条目与安全元数据；用户明确需要内容时才用受控内容入口。删除和失效按各工具确认及版本契约，当前没有专用预热工具，不将清缓存作为重试未知写入的步骤。SQL_QUERY缓存配置最小NONE，DURATION用`{"strategy":"DURATION","durationSeconds":60}`；其他策略须依当前已提供定义配置，不猜字段。

对缓存清空、删除条目和清理历史代次，在调用前生成并保存 32 位小写十六进制 `attemptId`。响应丢失时，用同一 `attemptId` 和原工具名调用 `operation_attempt_get` 查本人审计；如得到唯一 `operationId`，再使用 `data_api_cache_operation` 查询原失效事实。未找到、存在多条或事实尚不明确时保留未知，不自行重复提交。`attemptId` 仅用于关联，不是幂等键。

## 逻辑调用与执行节点

- `data_api_call_list` 每项是一次逻辑调用，支持 apiId、versionId、channel、purpose、entryPoint、ownerId、actorId、taskRunId、operationId、requestId、callId 和 status 等条件。默认七天，日期使用含时区的 RFC3339。手动任务按原发起通道查询，计划触发为 scheduler，执行主体另看 actorDomain 和 actorId。open_api 是外部访问，开放授权调整仍查管理员的操作日志。
- 把列表项 id 传给 `data_api_call_get` 的 callId，核对 status、executionStatus、deliveryStatus、failureStage、errorCode 与 effect。`status=failed` 且 `effect=unknown` 时报告调用失败，保留影响的不确定性，不能据此重新执行。底层成功后仍可能投影或复核失败，服务端已生成或写出不表示对端保存。traceId 可交给 `data_api_query_trace` 查看已保留的查询节点，nodeCount 是观测数。固定数据、SQL 写入与导入 RAW 可能没有表格查询节点。数值缺失不能解释为零。
- 调用摘要与节点异步记录，清理、进程退出或队列压力下可能缺失。查不到时不要断言没有执行。写入仍按本人原工具和原尝试号、任务步骤或专用回执核对，不能根据日志状态自动重发。

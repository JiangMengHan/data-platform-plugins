# 诊断与RAW缓存

核对操作日志时用 `operation_log_actions`、`operation_log_actors` 读取筛选项，`operation_log_list` 的分页、操作者、模块与时间放入 `filter`。已知操作号用 `operation_log_get`。

`data_api_cache_current_namespace` 找当前发布绑定，`data_api_cache_namespaces` 查历史空间，`data_api_cache_namespace` 复核 revision 和 epoch。用 `data_api_cache_entries` 读取结构化 key 和 fence，`data_api_cache_entry` 默认只看元数据。获准删除单条时用 `data_api_cache_delete_entry` 绑定已读代次。

先按资源/运行的稳定身份定位执行日志或Trace，再读取详情。`data_api_query_logs` 可使用 `apiId`、`versionId`、`traceId`、`status` 精确筛选；定位时使用 `summaryOnly:true`，将列表项 `id` 作为 `logId` 传给 `data_api_query_log_get` 读取详情；未传 from/to 时默认查询最近七天，实际保留期以服务配置为准。from/to使用含时区RFC3339时间，例如2026-10-29T00:00:00+08:00，不能只传日期；统一操作日志用filter对象传分页、时间、操作者ID和模块，不把筛选放根级。operationId关联审计，不替代命令幂等UUID。

日志与Trace是安全摘要。正文不可用时报告边界，不通过其他工具拼出SQL、原始请求或秘密。查询失败不会因此产生操作审计。

`data_api_query_log_get` 的实际 SQL 阶段可能有 `nativeState`：`not_started` 表示驱动判断未开始，`stopped` 表示驱动确认停止，`stop_unknown` 表示停止状态不明。该字段是当次驱动观测，不保证所有间接执行已结束；缺失可能是历史记录、缓存命中或诊断未记录，不能推断已停止。Trace 是不含阶段的摘要，需要按节点日志 ID 查询详情。日志异步尽力记录，队列满等情况可能丢失，FIXED_DATA 不进入此日志链；缺记录不能证明没有执行。检查 Trace 的 `truncated`、`retainedFrom`、`missingParentRunIds` 和 `treeIssues`，不能把截断、过期或缺失的节点当作完整调用树。

RAW缓存是源结果，不是经过transform/lookup/summary的当前FINAL。先列条目与安全元数据；用户明确需要内容时才用受控内容入口。删除和失效按各工具确认及版本契约，当前没有专用预热工具，不将清缓存作为重试未知写入的步骤。SQL_QUERY缓存配置最小NONE，DURATION用`{"strategy":"DURATION","durationSeconds":60}`；其他策略须依当前已提供定义配置，不猜字段。

对缓存清空、删除条目和清理历史代次，在调用前生成并保存 32 位小写十六进制 `attemptId`。响应丢失时，用同一 `attemptId` 和原工具名调用 `operation_attempt_get` 查本人审计；如得到唯一 `operationId`，再使用 `data_api_cache_operation` 查询原失效事实。未找到、存在多条或事实尚不明确时保留未知，不自行重复提交。`attemptId` 仅用于关联，不是幂等键。

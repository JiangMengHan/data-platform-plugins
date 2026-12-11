# 写入结果检查

SQL 写入超时、断连或返回 `effect=unknown` 时，数据库可能已经执行。使用 `data_api_sql_attempt_get` 传原接口 `id` 和调用前保存的 `attemptId` 查询本人审计证据；Doris 直接 SQL 使用 `doris_sql_attempt_get` 传原 `connectionId` 和 `attemptId`。缺少记录或有多条匹配均保持未知，再根据授权检查目标数据库事实；平台不自动重试，编号不是幂等键。取消等待不撤回已发送 SQL。

执行成功但后续刷新失败时，单独报告刷新错误，不要再次发送写入。可用的 `operationId` 用于查阅操作日志，但不能替代数据库结果检查。

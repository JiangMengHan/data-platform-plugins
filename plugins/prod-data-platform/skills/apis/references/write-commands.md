# SQL 直接写入

若写入范围依赖 [preQuery](pre-query.md)，只提供对外参数。每个输入对象在发送前解析其前置结果，批量写入须整批通过校验。无法确定写入范围时不要执行。查询时看到的 ID 集合不保证与写入时一致，禁止用真实写命令做取参预览。

编写写接口前先按[两表字段与投影检查](../../development-standards/references/table-mapping.md)核实实际类型、列序、必填项、键和重复写入语义。INSERT 的显式目标列按位置接收 SELECT 表达式，不能只比较别名集合。纯 UPDATE 或 DELETE 重点核对受影响对象、过滤范围和恢复方式。`data_api_saved_sql_debug` 只面向查询接口。只读验证时，可在授权范围内单独检查等价 SELECT 的投影或命中范围，不能据此确认写权限、约束和提交效果。

同库搬数或汇总加工能在执行库内完成时，按[定时任务选型](../../development-standards/SKILL.md#定时任务选型)优先用单条受控 `INSERT INTO … SELECT …`，显式列出字段和业务范围。周期性执行或按顺序运行多个已发布写入接口，使用[定时任务的接口执行](../../scheduled-tasks/SKILL.md)。后台写入按原任务运行和步骤核对。

只在用户明确要求写入时读取本页。SQL_EXECUTE仅允许已配置的INSERT/UPDATE/DELETE；不能使用它建表、建库或执行任意HTTP动作。数据库夹具缺失时明确说明，不修改现有业务表来迁就测试。

编写或审查SQL_EXECUTE模板前先读[动态SQL完整指南](dynamic-sql.md)。尤其注意：写入时未填写且无有效默认值的参数可能不存在，不能直接用`参数 != null`检测缺失；查询模板的空值规则不能直接套用。已保存版本SQL调试不支持SQL_EXECUTE。

最小写定义包含connectionId、semanticRevision、namespace:{database:实际库名}、sql(XML模板)、statementKind及parameters。例如：

```json
{
  "connectionId":"<连接ID>",
  "semanticRevision":1,
  "namespace":{"database":"<实际数据库>"},
  "sql":"<update>UPDATE items SET note=#{note} WHERE id=#{id}</update>",
  "statementKind":"UPDATE",
  "parameters":[
    {"property":"id","fieldType":"NUMBER","required":true},
    {"property":"note","fieldType":"STRING","required":true}
  ]
}
```

先核对用户授权的表、WHERE条件和影响范围，替换真实连接修订；此例不代表任何已有items表可写。定义按精确JSON文本保存、发布、启用，执行前固定当前发布版本。

实际执行前复核发布版本、参数和动态条件对目标范围的影响。批量更新、删除或覆盖按[删除与批量变更确认](../../task-planning/references/destructive-changes.md)展示范围、排除项和恢复限制。批参数条数不能代替预计受影响行数。关键过滤缺失、作用范围无法核实或实际参数超出批准范围时暂停，不能为试验先写一条真实记录。

调用前生成并保存新的 32 位小写十六进制 `attemptId`，然后使用 `data_api_sql_execute`，提供该编号、接口 `id`、`expectedVersionId`、`confirmed:true` 和单项 `paramsJSON`，或用 `batchItemsJSON` 提交参数对象数组；单项和批量互斥。每次调用都会执行一次，`attemptId` 仅用于查证，不是幂等键。成功时返回执行结果、影响行数（可能为空）、耗时和操作编号。大整数与小数保持精确 JSON 文本。

明确返回 `effect=not_applied` 时直接说明 `code` 和 `message`，如数据库拒绝写入权限或目标字段不存在。核对结果为 `failed` 或 `denied` 时可附带对应的失败原因。已提交部分批次、提交确认丢失或前序写入是否回滚不明时，不得把后续失败解释为整个任务未生效。

超时断连且没有确定回执，或收到 `effect=unknown` 时，不能自动重试；用 `data_api_sql_attempt_get` 传原接口 `id` 和 `attemptId` 查询本人审计证据，再结合目标数据核对。记录缺失或存在多条匹配均保持未知，不代表未执行。取消等待不撤回已发送的 SQL。MySQL、MariaDB、SQL Server 和 Doris 批次使用数据库事务；MariaDB 的回滚能力取决于目标表存储引擎，ClickHouse 批次逐项执行，不能假设整批原子。

同库长时间搬数可将一条通过方言守卫的 `INSERT … SELECT` 保存为写入接口，使用已确认版本的定时“接口执行”步骤。直接写入与面板写入仍按 30 秒短时执行。导入前后写入与独立后台写入共用单步 1～1800 秒配置。同步提交后断连或超时先核对原尝试，禁止转为后台重复提交。

# 工具用途、限制与参数

先按用途选工具，再核对影响和参数。表内为源码声明的根字段，空格分隔。嵌套结构、互斥或按条件必填项看本次工具签名和该技能流程。部署缺少工具或字段时停止依赖它的步骤，不擅自删参数。

命令·确认、命令·确认影响和确认指纹的测试须在本人明确认可本次操作后传 `confirmed: true`。标为确认影响的工具遇危险操作还须明确授权并传 `impactConfirmed: true`。无确认字段仍需相应授权。查询可能执行 SQL、读取敏感结果或消耗资源。`PROFILE` 须明确同意并传 `confirmExecution: true`。

| 工具 | 行为 | 用途与限制 | 声明必填 | 其他根字段 |
|---|---|---|---|---|
| `data_etl_preview` | 查询 | 使用任务已保存的修订与有界样本预览；不写 Kafka、不推进消费进度。 | `id` `revision` `messages` | — |
| `data_etl_request_get` | 查询 | 按同一操作者与原请求 ID 查询受理事实；查无记录不证明未执行。 | `requestId` | — |
| `data_etl_run_batches` | 查询 | 分页读取原运行待核对批次；offset 为十进制字符串，不返回消息内容。 | `id` | `page` `pageSize` |
| `data_etl_run_get` | 查询 | 按运行 ID 读取当前持久事实。 | `id` | — |
| `data_etl_run_list` | 查询 | 分页读取持续任务运行事实。 | `taskId` | `page` `pageSize` |
| `data_etl_run_reconcile` | 命令·确认 | 确认后登记原运行的核对意图，不重发输出；受理不代表核对完成。 | `id` `requestId` `confirmed` | — |
| `data_etl_run_replay` | 命令·确认 | 确认可能重复后，从已核对的 Kafka 已提交位点或尚无提交时的原固定首次起点创建关联新运行；平台核验旧执行者、Topic 和起点，新消费者取得分区时再次核对位点。证据不足时保留待核对，不重发旧请求或缓存。 | `id` `requestId` `revision` `acknowledgeDuplicates` `confirmed` | — |
| `data_etl_start_checked` | 命令·确认 | 确认后仅启动所核对的任务修订；版本变化时拒绝。requestId 用于原请求核对。 | `id` `requestId` `confirmed` `expectedRevision` | — |
| `data_etl_stop_checked` | 命令·确认 | 确认后仅停止指定的当前运行；运行变化时拒绝。requestId 用于原请求核对。 | `id` `requestId` `confirmed` `expectedRunId` | — |
| `data_etl_task_create` | 命令·确认 | 确认后保存 Bloblang 映射与交付模式；transformConfig 与 transformConfigFile 二选一，后者是当前工作区内相对路径，仅由已启用并信任的 Codex 插件在发送前展开，平台拒绝未展开值。映射可解析 JSON、CSV 和文本并生成 Doris 单流多表消息，平台原样发送结果。 | `requestId` `config` `confirmed` | — |
| `data_etl_task_delete` | 命令·确认 | 确认后删除已停止且没有待核对运行的任务；保留历史，不删除 Kafka Topic 和消息。 | `id` `requestId` `revision` `confirmed` | — |
| `data_etl_task_get` | 查询 | 按任务 ID 读取已保存的 ETL 配置；transformConfig 是 Bloblang 映射文本。 | `id` | — |
| `data_etl_task_list` | 查询 | 分页读取数据 ETL 任务状态，不返回转换配置。 | — | `keyword` `page` `pageSize` |
| `data_etl_task_patch` | 命令·确认 | 按预期修订修改明确提供的 ETL 配置字段；transformConfig 与 transformConfigFile 二选一，文件引用由已启用并信任的 Codex 插件在发送前展开。省略字段保留，复用原校验和请求核对。 | `id` `revision` `requestId` `patch` `confirmed` | — |
| `data_etl_task_status` | 查询 | 按任务 ID 读取精简状态、修订与运行身份，不返回转换配置。 | `id` | — |

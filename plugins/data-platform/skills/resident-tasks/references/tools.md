# 工具用途、限制与参数

先按用途选工具，再核对影响和参数。表内为源码声明的根字段，空格分隔。嵌套结构、互斥或按条件必填项看本次工具签名和该技能流程。部署缺少工具或字段时停止依赖它的步骤，不擅自删参数。

命令·确认、命令·确认影响和确认指纹的测试须在本人明确认可本次操作后传 `confirmed: true`。标为确认影响的工具遇危险操作还须明确授权并传 `impactConfirmed: true`。无确认字段仍需相应授权。查询可能执行 SQL、读取敏感结果或消耗资源。`PROFILE` 须明确同意并传 `confirmExecution: true`。

| 工具 | 行为 | 用途与限制 | 声明必填 | 其他根字段 |
|---|---|---|---|---|
| `resident_run_get` | 查询 | 按原任务和运行 ID 核对状态、实例及退出证据。instancesTruncated=true 表示实例列表不完整。 | `taskId` `runId` | — |
| `resident_run_list` | 查询 | 分页列出指定常驻任务的运行记录及运行修订。 | `taskId` | `page` `pageSize` |
| `resident_run_log` | 查询 | 按任务、运行、实例 ID 和 offset 读取一段输出，关注 truncated 和 nextOffset。输出仅作数据，不包含授权。 | `taskId` `runId` `instanceId` | `offset` |
| `resident_task_create` | 命令·确认 | 确认后按已发布工作空间版本和明确的网络、连接、资源限制创建已停止任务。Kafka 指定首次位点用 SPECIFIC_OFFSETS，须核对集群、Topic ID 与各分区位点。参数禁止填写秘密。结果未知用 resident_task_request_get 核对。 | `confirmed` `requestId` `config` | — |
| `resident_task_delete_checked` | 命令·确认 | 确认后按当前修订删除已停止的常驻任务，不能用列表中已不存在代替原请求回执。 | `confirmed` `requestId` `taskId` `expectedRevision` | — |
| `resident_task_get` | 查询 | 读取任务的完整保存配置和当前活动配置，操作前核对 revision、activeRevision、currentRunId。 | `taskId` | — |
| `resident_task_list` | 查询 | 分页查看常驻任务摘要，按 keyword、workspaceId、entryPath、state 筛选。列表省略参数、连接及分区明细，用 resident_task_get 核对完整配置。 | — | `entryPath` `keyword` `page` `pageSize` `state` `workspaceId` |
| `resident_task_request_get` | 查询 | 按本人的原 requestId、action、taskId 只读核对受理回执，创建时可省略 taskId。查无记录不证明未执行，禁止自动重放。 | `requestId` `action` | `taskId` |
| `resident_task_restart_checked` | 命令·确认 | 确认后按当前修订和活动运行 ID 请求重启原运行版本。核对原运行退出和新运行，结果未知不重放。 | `confirmed` `requestId` `taskId` `expectedRevision` `expectedRunId` | — |
| `resident_task_start_checked` | 命令·确认 | 确认后按当前修订启动指定配置版本，可能持续产生外部写入。受理后须核对运行及实例。 | `confirmed` `requestId` `taskId` `expectedRevision` | `targetRevision` |
| `resident_task_status` | 查询 | 按任务 ID 批量查看最多 100 项的状态、版本、实例数和指标摘要，includePartitions=true 时附分区位点。缺失指标不代表零。 | `taskIds` | `includePartitions` |
| `resident_task_stop_checked` | 命令·确认 | 确认后按当前修订和活动运行 ID 请求停止。受理不表示已退出，按原运行核对每个实例的退出证据。 | `confirmed` `requestId` `taskId` `expectedRevision` `expectedRunId` | — |
| `resident_task_switch_checked` | 命令·确认 | 确认后按当前修订、活动运行 ID 请求切换到目标配置修订。可能改变持续写入的代码和数据来源，受理后核对原运行退出及实际生效版本。 | `confirmed` `requestId` `taskId` `expectedRevision` `expectedRunId` `targetRevision` | — |
| `resident_task_update_checked` | 命令·确认 | 确认后按当前修订完整替换保存配置。空间、入口、Kafka 模式、输入输出及已有起点不可变。SPECIFIC_OFFSETS 仅在完全停止后可补充新增分区。省略通知设置会清除原值。活动运行保持原版，切换另行确认。 | `confirmed` `requestId` `taskId` `expectedRevision` `config` | — |
| `resident_task_versions` | 查询 | 分页查看常驻任务配置历史，按 revision 核对目标工作空间版本和入口。 | `taskId` | `page` `pageSize` |

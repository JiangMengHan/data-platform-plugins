# 工具用途、限制与参数

先按用途选工具，再核对影响和参数。表内为源码声明的根字段，空格分隔。嵌套结构、互斥或按条件必填项看本次工具签名和该技能流程。部署缺少工具或字段时停止依赖它的步骤，不擅自删参数。

命令·确认、命令·确认影响和确认指纹的测试须在本人明确认可本次操作后传 `confirmed: true`。标为确认影响的工具遇危险操作还须明确授权并传 `impactConfirmed: true`。无确认字段仍需相应授权。查询可能执行 SQL、读取敏感结果或消耗资源。`PROFILE` 须明确同意并传 `confirmExecution: true`。

| 工具 | 行为 | 用途与限制 | 声明必填 | 其他根字段 |
|---|---|---|---|---|
| `doris_scheduled_job_attempt_get` | 查询 | 按原尝试身份核对操作；未发现记录不代表未执行。 | `connectionId` `attemptId` `action` | — |
| `doris_scheduled_job_context` | 查询 | 读取主 Doris 会话时区；定时 Job 按集群管理。 | `connectionId` `expectedRuntimeGeneration` `primaryRevision` | — |
| `doris_scheduled_job_create` | 命令·确认 | 提交完整 CREATE JOB SQL。平台不接受字符串和反引号标识符中的反斜杠。创建成功不代表 Task 或数据写入成功，结果未知不能重放。 | `connectionId` `expectedRuntimeGeneration` `primaryRevision` `database` `expectedTimeZone` `sql` `confirmed` `attemptId` | — |
| `doris_scheduled_job_drop` | 命令·确认 | 确认后管理指定 Doris Job；暂停会中断运行任务，删除不可恢复，未知结果不重放。 | `connectionId` `expectedRuntimeGeneration` `primaryRevision` `jobId` `jobName` `confirmed` `attemptId` | `confirmationName` `taskId` |
| `doris_scheduled_job_get` | 查询 | 按 Job ID 和名称读取作业；不返回未经安全审查的 SQL。 | `connectionId` `expectedRuntimeGeneration` `primaryRevision` `jobId` `jobName` | — |
| `doris_scheduled_job_list` | 查询 | 查看主 Doris 定时 INSERT 作业；仅 Doris 尚保留的记录，限定数据库连接不支持。 | `connectionId` `expectedRuntimeGeneration` `primaryRevision` `page` `pageSize` | `executeType` `keyword` `status` |
| `doris_scheduled_job_pause` | 命令·确认 | 确认后管理指定 Doris Job；暂停会中断运行任务，删除不可恢复，未知结果不重放。 | `connectionId` `expectedRuntimeGeneration` `primaryRevision` `jobId` `jobName` `confirmed` `attemptId` | `confirmationName` `taskId` |
| `doris_scheduled_job_resume` | 命令·确认 | 确认后管理指定 Doris Job；暂停会中断运行任务，删除不可恢复，未知结果不重放。 | `connectionId` `expectedRuntimeGeneration` `primaryRevision` `jobId` `jobName` `confirmed` `attemptId` | `confirmationName` `taskId` |
| `doris_scheduled_job_task_cancel` | 命令·确认 | 确认后管理指定 Doris Job；暂停会中断运行任务，删除不可恢复，未知结果不重放。 | `connectionId` `expectedRuntimeGeneration` `primaryRevision` `jobId` `jobName` `confirmed` `attemptId` | `confirmationName` `taskId` |
| `doris_scheduled_job_tasks` | 查询 | 按 Job ID 和名称读取 Doris 当前保留的 Task，不代表完整历史。 | `connectionId` `expectedRuntimeGeneration` `primaryRevision` `jobId` `jobName` `page` `pageSize` | — |

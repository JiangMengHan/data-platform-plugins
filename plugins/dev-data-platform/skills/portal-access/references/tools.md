# 工具用途、限制与参数

先按用途选工具，再核对影响和参数。表内为源码声明的根字段，空格分隔。嵌套结构、互斥或按条件必填项看本次工具签名和该技能流程。部署缺少工具或字段时停止依赖它的步骤，不擅自删参数。

命令·确认、命令·确认影响和确认指纹的测试须在本人明确认可本次操作后传 `confirmed: true`。标为确认影响的工具遇危险操作还须明确授权并传 `impactConfirmed: true`。无确认字段仍需相应授权。查询可能执行 SQL、读取敏感结果或消耗资源。`PROFILE` 须明确同意并传 `confirmExecution: true`。

| 工具 | 行为 | 用途与限制 | 声明必填 | 其他根字段 |
|---|---|---|---|---|
| `portal_access_get` | 查询 | 仅管理端超级管理员可按客户端 userId 或报表、面板 reportId 二选一分页核对权限和来源。区分直接授权、权限组、管理员和实际有效权限。各列表共用分页参数，逐项来源组最多 100 个，须核对总数。 | — | `page` `pageSize` `reportId` `userId` |
| `portal_access_patch` | 命令·确认 | 仅管理端超级管理员可确认后按 access_patch 预览批量增减客户端普通用户的直接授权和权限组。结果未知用原 attemptId 核对 operation_attempt_get，不重放。 | `confirmed` `previewToken` | `attemptId` |
| `portal_access_preview` | 预览·签发一次性令牌 | 仅管理端超级管理员可预览客户端授权变更。核对目录展开、增减项及有效权限变化，组成员最多 1000 人。changed=false 无须提交。确认后用绑定本人当前会话及动作的 5 分钟单次 previewToken 调用对应命令，过期或冲突须重新预览和确认。 | `action` | `addFolderIds` `addGroupIds` `addReportIds` `copyFromUserId` `groupId` `name` `removeGroupIds` `removeReportIds` `userIds` |
| `portal_access_resolve` | 查询 | 仅管理端超级管理员可按 1 至 100 个邮箱查找客户端账号，按输入顺序逐项返回 found 和用户摘要。两端同邮箱账号独立。 | `emails` | — |
| `portal_group_create` | 命令·确认 | 仅管理端超级管理员可确认后按 group_create 预览创建客户端报表权限组。结果未知用原 attemptId 核对 operation_attempt_get，不重放。 | `confirmed` `previewToken` | `attemptId` |
| `portal_group_delete` | 命令·确认 | 仅管理端超级管理员可确认后按 group_delete 预览删除未关联用户的客户端权限组。结果未知用原 attemptId 核对 operation_attempt_get，不重放。 | `confirmed` `previewToken` | `attemptId` |
| `portal_group_get` | 查询 | 仅管理端超级管理员可按 groupId 读取客户端权限组修订、报表和面板、成员。列表分别返回总数，共用当前分页参数。 | `groupId` | `page` `pageSize` |
| `portal_group_list` | 查询 | 仅管理端超级管理员可分页列出客户端报表权限组。按名称筛选，reports 为报表和面板数量，relations 为关联客户端用户数。 | — | `keyword` `page` `pageSize` |
| `portal_group_patch` | 命令·确认 | 仅管理端超级管理员可确认后按 group_patch 预览修改客户端权限组，影响关联用户。结果未知用原 attemptId 核对 operation_attempt_get，不重放。 | `confirmed` `previewToken` | `attemptId` |

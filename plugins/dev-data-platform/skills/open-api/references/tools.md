# 工具用途、限制与参数

先按用途选工具，再核对影响和参数。表内为源码声明的根字段，空格分隔。嵌套结构、互斥或按条件必填项看本次工具签名和该技能流程。部署缺少工具或字段时停止依赖它的步骤，不擅自删参数。

命令·确认、命令·确认影响和确认指纹的测试须在本人明确认可本次操作后传 `confirmed: true`。标为确认影响的工具遇危险操作还须明确授权并传 `impactConfirmed: true`。无确认字段仍需相应授权。查询可能执行 SQL、读取敏感结果或消耗资源。`PROFILE` 须明确同意并传 `confirmExecution: true`。

| 工具 | 行为 | 用途与限制 | 声明必填 | 其他根字段 |
|---|---|---|---|---|
| `open_api_change_apply_checked` | 命令·确认 | 仅超级管理员。按本人当前连接的预览凭证提交。delete 不可撤销，保留原数据接口、审计和变更回执。结果未知用原 attemptId 调用 operation_attempt_get 核对，不重放。 | `confirmed` `token` `attemptId` | — |
| `open_api_change_preview` | 预览·签发一次性凭证 | 仅超级管理员。save 传 name 和完整 apis 清单，新建自动启用，开放固定版本全部查询行和固定字段。支持启停、吊销。delete 传 id 和 revision，核对 before 中将永久删除的调用方、全部授权和密钥。返回五分钟单次凭证，密钥仅网页签发。 | `action` | `apis` `id` `keyId` `name` `revision` |
| `open_api_client_get` | 查询 | 仅超级管理员。按调用方 id 读取修订、完整非秘密配置、固定与当前发布版、有效密钥编号。 | `id` | — |
| `open_api_client_list` | 查询 | 仅超级管理员。分页检索调用方，可按 apiId 反查授权和外部发布影响。 | — | `apiId` `keyword` `page` `pageSize` `status` |
| `open_api_markdown` | 查询 | 仅超级管理员。按调用方 id、revision 和可选 paths 生成 Markdown 文件名和正文，不查询数据或返回密钥。 | `id` `revision` | `paths` |
| `open_api_route_template` | 查询 | 仅超级管理员。按数据接口 id 查看当前发布版自动生成的路径、名称、说明、参数和全部固定返回字段。授权时无需逐个读取。 | `id` | — |

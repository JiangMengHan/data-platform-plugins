# 工具用途、限制与参数

先按用途选工具，再核对影响和参数。表内为源码声明的根字段，空格分隔。嵌套结构、互斥或按条件必填项看本次工具签名和该技能流程。部署缺少工具或字段时停止依赖它的步骤，不擅自删参数。

命令·确认、命令·确认影响和确认指纹的测试须在本人明确认可本次操作后传 `confirmed: true`。标为确认影响的工具遇危险操作还须明确授权并传 `impactConfirmed: true`。无确认字段仍需相应授权。查询可能执行 SQL、读取敏感结果或消耗资源。`PROFILE` 须明确同意并传 `confirmExecution: true`。

| 工具 | 行为 | 用途与限制 | 声明必填 | 其他根字段 |
|---|---|---|---|---|
| `connection_candidates` | 查询 | 分页读取已启用且可用的候选连接；enabled 筛选不生效，排障请用 connection_list。选中后用 connection_get 取得最新修订和代次。 | — | `enabled` `groupId` `keyword` `page` `pageSize` `type` `ungrouped` |
| `connection_columns` | 查询 | 读取表/视图字段；输入 id 和 object:{database:数据库名,table:列表结果中的表名}。不读取记录。 | `id` `object` | — |
| `connection_columns_batch` | 查询 | 批量读取同一数据库中 1 至 8 张已知表的字段；仅元数据，不读取样本，结果标明字段截断及 best_effort 一致性。任一表失败或总结果超限时整体失败；缩小范围后再查。 | `id` `database` `tables` | — |
| `connection_create` | 命令·确认 | 确认后创建初始禁用连接，配置字段在根级。可选非敏感sessionParameters绑定连接会话；credentialAction须为replace，密码仅通过绑定完整计划的inputRef提交。 | `poolConfig` `name` `credentialAction` `confirmed` `type` `host` `port` `username` `tlsMode` | `allowEmptyPassword` `attemptId` `database` `description` `doris` `groupId` `id` `identifier` `inputRef` `revision` `sessionParameters` `ssh` |
| `connection_credential_revoke` | 命令·确认 | 确认后按连接id/revision撤销明确versionId的保留凭据；撤销可能影响在途读取及导入恢复，先核对凭据版本和占用。 | `id` `revision` `confirmed` `versionId` | `attemptId` |
| `connection_credential_versions` | 查询 | 按连接分页查看非秘密凭据版本、当前状态及可观察占用，结果非锁定快照；不返回凭据。 | `id` | `cursor` `pageSize` |
| `connection_delete` | 命令·确认 | 确认后按连接id/revision删除无阻塞依赖的连接元数据，不删除外部数据库。 | `id` `revision` `confirmed` | `attemptId` |
| `connection_dependencies` | 查询 | 按连接 id 分页读取依赖，供禁用或删除前核对；不会移除依赖。 | `id` | `page` `pageSize` |
| `connection_get` | 查询 | 按 id 读取已保存连接及 revision、semanticRevision、runtimeGeneration；lastTest 是历史观测。poolRuntime.pools 是当前 API 进程共享池的瞬时观察，worker 为可选的任务进程心跳采样。均不含临时连接，累计等待数可能随池回收或重启减少；不能据此断定数据库可达或停止状态。 | `id` | — |
| `connection_group_create` | 命令·确认 | 确认后创建连接分组，名称不能重复。 | `confirmed` `name` | `attemptId` |
| `connection_group_delete` | 命令·确认 | 确认后按分组 id 和最新 revision 删除空分组；含连接的分组不可删除。 | `id` `revision` `confirmed` | `attemptId` |
| `connection_group_list` | 查询 | 列出连接分组及每组已有连接数；未分组是空 groupId，不是分组记录。 | — | — |
| `connection_group_update` | 命令·确认 | 确认后按分组 id 和最新 revision 修改名称。 | `id` `revision` `confirmed` `name` | `attemptId` |
| `connection_list` | 查询 | 按 page/pageSize 分页列出已保存连接；id 用于连接详情和库表发现。enabled 是配置、available 是凭据等平台条件，lastTest 是历史测试，均不是实时数据库健康。 | — | `enabled` `groupId` `keyword` `page` `pageSize` `type` `ungrouped` |
| `connection_namespaces` | 查询 | 按 id 列出当前账号可见的数据库，最小输入为 {"id":"连接ID"}，不需要object。实际访问权限由数据库判定；SQL Server 也可指定已知库名。 | `id` | `object` |
| `connection_preview` | 查询 | 按数据库账号权限预览表或视图。输入 id 和 object:{database:数据库名,table:表名或视图名,limit:20}。limit为1～100，样本不代表完整查询结果。 | `id` `object` | — |
| `connection_primary_doris_get` | 查询 | 读取当前主Doris默认连接，无参数；主设置不改变已有接口/作业的固定连接绑定。 | — | — |
| `connection_primary_doris_set` | 命令·确认 | 确认后通过input指定主Doris默认连接及修订；已有接口固定绑定保持原值。 | `confirmed` `input` | `attemptId` |
| `connection_set_enabled` | 命令·确认 | 确认后按连接id/revision设置enabled；先核对依赖，不隐式运行连接测试。 | `id` `revision` `confirmed` `enabled` | `attemptId` |
| `connection_table_ddl` | 查询 | 读取建表定义，不执行DDL；输入 id 和 object:{database:数据库名,table:列表结果中的表名}。 Doris 仅 internal 且受回显限制。SQL Server 基础表仅合成部分定义。MySQL、MariaDB、ClickHouse 请改查字段。 | `id` `object` | — |
| `connection_tables` | 查询 | 列出数据库的表和视图。输入 id 和 object:{database:列库结果中的数据库名}。筛选 keyword/page 位于 object 内，不在根级。 | `id` `object` | — |
| `connection_test` | 测试并记录观测 | 管理员按 id 测试平台到已保存数据库的连接；可能更新最近测试观测，不修改连接配置或启用状态。结果仅表示当次测试。 | `id` | — |
| `connection_test_draft` | 测试·换密时消费引用 | 测试完整草稿及其会话参数，不保存或启用草稿、不覆盖已保存连接的测试观测；沿用密码用keep和既有id/revision。替换密码时单次消费绑定完整计划的受保护输入引用，重试须重新填写。testedRuntimeGeneration=0表示未绑定保存代次。 | `poolConfig` `name` `credentialAction` `type` `host` `port` `username` `tlsMode` | `allowEmptyPassword` `database` `description` `doris` `groupId` `id` `identifier` `inputRef` `revision` `sessionParameters` `ssh` |
| `connection_types` | 查询 | 读取数据库类型和当前能力；开始连接发现、选择数据库方言时使用。 | — | — |
| `connection_update` | 命令·确认 | 确认后按id和最新revision更新连接配置；sessionParameters省略保留、空数组清空，变化影响运行代次。credentialAction=keep保持密码，replace需要绑定完整计划的inputRef。 | `poolConfig` `name` `credentialAction` `confirmed` `id` `revision` `type` `host` `port` `username` `tlsMode` | `allowEmptyPassword` `attemptId` `database` `description` `doris` `groupId` `identifier` `inputRef` `sessionParameters` `ssh` |
| `sql_console_attempt_get` | 查询 | 按本人、连接及原 attemptId 核对 SQL 执行；failed 或 denied 可返回 code 和 message，缺失或不明确保持未知，不重放。 | `connectionId` `attemptId` | — |
| `sql_console_execute` | 命令·确认影响 | 用户确认目标和完整 SQL 后在独立单次会话执行。删除、覆盖、更新、危险变更、多语句、过程与影响不明的命令须核对范围和恢复方式，再明确传 impactConfirmed:true；数据库账号权限决定范围，SQL 可有副作用。可证明安全的无状态只读查询断线时最多自动重试一次，其他语句不自动重放。每次调用会关闭会话，不能跨调用保留事务或临时表。明确拒绝返回具体 code、message 和 effect=not_applied；仅结果未知或响应丢失时按原 attemptId 核对，不能重放；密码等秘密不得放入工具参数。 | `confirmed` `connectionId` `expectedRuntimeGeneration` `attemptId` `sql` | `database` `impactConfirmed` `maxBytes` `maxRows` |
| `sql_console_metadata` | 查询 | 管理员按连接 ID 和运行代次读取账号可见元信息。kind=namespaces/tables/columns；SQL Server 支持 schemas、按 schema 和 objectType=table/view 筛选对象，并以 schema/objectName 分页读取字段。表、Schema 和 SQL Server 分组字段每页最多 200 个，truncated=true 时递增 page；跨页不是一致性快照，单页超出字节限制时整体失败。旧 table 字段查询保持原语义。 | `connectionId` `expectedRuntimeGeneration` `kind` | `database` `keyword` `objectName` `objectType` `page` `schema` `table` |
| `sql_console_query_cancel` | 命令·确认 | 确认后向数据库请求停止本人原查询；受理不表示已停止，使用 sql_console_query_get 核对。 | `confirmed` `connectionId` `attemptId` | — |
| `sql_console_query_get` | 查询 | 按本人、连接和 attemptId 核对原查询。phase 表示执行结果，resultState 表示结果可取性，stopEvidence 表示停止证据。truncated 表示有更多行，缓存过期和取消受理均不证明已停止。 | `connectionId` `attemptId` | — |
| `sql_console_query_start` | 启动远程查询 | 在独立会话异步执行单条受限只读 SELECT，默认最多 1000 行和 15 秒；保存 attemptId，响应丢失时只核对原编号。 | `connectionId` `expectedRuntimeGeneration` `attemptId` `sql` | `database` `maxRows` |
| `ssh_bastion_create` | 命令·确认 | 创建 SSH 跳板机；必须用 ssh_bastion_create 受保护输入引用填写密码或私钥。 | `confirmed` `input` `inputRef` | `attemptId` |
| `ssh_bastion_delete` | 命令·确认 | 按修订删除未被连接使用的跳板机。 | `id` `revision` `confirmed` | `attemptId` |
| `ssh_bastion_get` | 查询 | 读取 SSH 跳板机的非秘密配置和修订。 | `id` | — |
| `ssh_bastion_host_key` | 查询 | 无凭据获取 SSH 主机指纹；首次观察不能证明身份，展示给用户并核对确认后才能使用。 | `host` `port` | — |
| `ssh_bastion_list` | 查询 | 列出 SSH 跳板机及关联连接数，不返回密钥。 | — | — |
| `ssh_bastion_set_enabled` | 命令·确认 | 按修订启用或禁用跳板机；变更影响关联数据连接的新请求。 | `id` `revision` `confirmed` `enabled` | `attemptId` |
| `ssh_bastion_test` | 查询 | 测试跳板机 SSH 握手和认证，不连接数据库；结果仅表示当次测试。 | `id` | — |
| `ssh_bastion_test_draft` | 测试·确认指纹并消费引用 | 测试未保存的新跳板机：先由用户核对确认主机指纹，再使用受保护输入引用；不保存配置。 | `confirmed` `input` `inputRef` | — |
| `ssh_bastion_update` | 命令·确认 | 按修订更新跳板机；替换凭据使用 ssh_bastion_update 受保护输入引用。 | `id` `confirmed` `input` `credentialAction` | `attemptId` `inputRef` |

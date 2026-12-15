# 连接变更

变更前确认用户要求的连接和动作。读取connection_get的最新revision；不要为测试工具而禁用、改密、撤销或删除无关现有连接。

- 创建/更新使用工具 schema 声明的根级连接配置：type、host、port、username、tlsMode、poolConfig、name/description，以及其他类型按需提供的 database 和 Doris 的 `doris` 节点配置。SQL Server 是实例级连接，不指定默认数据库；数据库权限由账号在 SQL Server 中的权限决定。不要把字段包进 input 或 object；密码永不作为这些字段之一提交。其他数据库不同用途的池分别生效；Doris 每个进程跨所有 FE 共用连接上限，maxOpen 大于 1 时预留 1 个恢复连接。查询仍受本次调用的总时限约束。
- 创建可指定小写唯一 `identifier`，留空自动生成，创建后不可修改；该标识也要放入受保护输入计划。创建使用credentialAction=replace；新连接默认禁用，保存不等于测试或启用。
- MariaDB 使用独立的 `type: "mariadb"`，默认端口 3306；`database` 可留空；填写后，原连接元数据发现及 `data_api_workbench_query` 等受控查询限定该库。SQL 工作台独立会话可访问数据库账号有权访问的其他库，不能把配置当作权限隔离。连接测试识别目标版本，不能将其作为 MySQL 类型使用。
- 更新先读详情，传id与revision并保留未要求修改的配置；credentialAction=keep沿用密码，replace需要inputRef。密码为空也须显式allowEmptyPassword，不把省略密码解释为清空。
- 可按用户要求配置非敏感 `sessionParameters`，例如 MySQL 的 `[{"name":"time_zone","value":"+08:00"}]`。名称和值均为文本，最多 24 项，值按字面量处理而非 SQL 表达式；只填写目标数据库和账号支持的会话变量，密码、令牌和密钥仍须通过受保护输入。未配置时不自动下发自定义资源参数；操作自身的只读、结果完整性和原生停止保护仍生效。参数作用于平台使用该连接建立的数据库会话，工作空间脚本自行建立的连接不自动应用。更新时省略保留、传空数组清空；变更会推进运行代次，可能影响 SQL 语义的变更还受连接依赖和未完成读取保护。测试草稿可检查目标数据库是否接受所填参数。
- 少数会话变量由平台控制，不能在连接中覆盖：MySQL/MariaDB 的 `sql_mode`、`autocommit`、`names`、`character_set_client`、`character_set_connection`、`character_set_results`、`collation_connection`；Doris 的 `sql_mode`、`session_context`；ClickHouse 的 `readonly`、`max_parallel_replicas`、`skip_unavailable_shards`、`result_overflow_mode`；SQL Server 的 `quoted_identifier`、`implicit_transactions`、`textsize`。Doris 参数值不能包含反斜杠。
- 连接分组非必选。创建连接时可传 `groupId`；更新时省略 `groupId` 保留原分组，传空字符串移除分组，传真实分组 ID 调整分组。变更分组不改变连接语义修订或运行代次。
- MySQL、MariaDB、SQL Server、ClickHouse 可选择已保存的 SSH 跳板机：先通过 `ssh_bastion_get` 核对跳板机当前版本，根级提供 `ssh: {"bastionId":"<跳板机ID>","versionId":"<当前版本ID>"}`；数据库 host 和 port 是跳板机可访问的目标，域名在跳板机解析，`127.0.0.1` 指跳板机本机。更新时省略 `ssh` 保留原方式，显式 `ssh: {"bastionId":""}` 切回直连。Doris 暂不支持 SSH；工作空间脚本的连接环境变量不注入 SSH 连接。连接测试需要验证 SSH 和数据库完整链路；`ssh_bastion_test` 只测试 SSH 握手与认证。
- 新增跳板机时先用 `ssh_bastion_host_key` 获取主机公钥类型和 SHA256 指纹，向用户展示并请本人通过可信渠道核对确认。首次观察本身不能证明服务器身份；用户确认前不要测试认证或创建。用确认的指纹填 `hostKeyFingerprint`，测试或连接时平台仍严格核对服务器实际公钥，变化时拒绝，不自动信任新指纹。
- 跳板机用 `ssh_bastion_list` / `ssh_bastion_get` 查询，`ssh_bastion_create` / `ssh_bastion_update` / `ssh_bastion_set_enabled` / `ssh_bastion_delete` 按 schema、修订及确认维护。可用 `ssh_bastion_test_draft` 测试未保存的新跳板机；仅在用户确认指纹后传 `confirmed:true`，测试不保存配置。先用 `sensitive_input_begin`，测试、创建或更换凭据的 action 分别为 `ssh_bastion_test_draft`、`ssh_bastion_create`（两者 target 为名称）或 `ssh_bastion_update`（target 为跳板机 ID），`context.sshBastion` 提供与后续工具 `input` 完全一致的非秘密字段：name、description、host、port、username、hostKeyFingerprint、authType、revision。密码或私钥及口令仅由本人在受保护页面填写；后续只传 inputRef，不能放入聊天、工具参数或日志。引用按用途单次使用；测试后创建需要重新申请创建用途并由本人输入。修改凭据用 `credentialAction=replace`，保持凭据用 `keep`。关联连接存在时不能改跳板机地址、账号、指纹或认证方式，也不能删除；先按用户要求解除关联。凭据或启停状态变更会更新关联连接的运行代次；禁用后关联连接不再接受新请求，旧操作的凭据版本保留用于恢复。
- 分组管理使用 `connection_group_create({"name":"<名称>","confirmed":true})`、`connection_group_update({"id":"<分组ID>","revision":<最新修订>,"name":"<新名称>","confirmed":true})`、`connection_group_delete({"id":"<分组ID>","revision":<最新修订>,"confirmed":true})`。先通过 `connection_group_list` 核对 ID、修订及连接数；只能删除空分组。名称冲突需更名，分组非空先按用户要求调整组内连接，修订冲突需刷新。结果未知先核对原操作，不自动重放。
- Doris 的 `doris` 为 `{"strategy":"round_robin","endpoints":[{"host":"fe1.example","port":9030},{"host":"fe2.example","port":9030,"tlsServerName":"fe2.example"}]}`；各节点可选 `tlsServerName`，根级 host/port 须与第一个节点一致。更新时从详情保留全部节点及证书名称，只有用户明确要求调整时才变更。服务端的 clusterId 和 routingRevision 是只读事实，不放进敏感输入计划。已有多节点或节点证书名称的连接更新不能省略 `doris`；旧版单节点且无证书名称的配置仍可兼容旧格式。
- 测试草稿不保存配置或覆盖已保存测试记录；返回testedRuntimeGeneration=0表示这份观测不绑定已保存连接代次，不是代次回退，不可替代connection_get.runtimeGeneration。沿用密码时提供既有id/revision和keep，输入新密码时使用本次草稿测试引用。

需秘密时先调用sensitive_input_begin：

| 业务 | action | target |
| --- | --- | --- |
| 新建连接 | connection_create | 本次连接名称 |
| 更新连接 | connection_update | 连接ID |
| 测试草稿 | connection_test_draft | 本次连接名称 |

所有连接用途都要在sensitive_input_begin的context.connection里提供与后续业务工具相同的完整非秘密配置：
```json
{"name":"<连接名称>","type":"doris","host":"fe1.example","port":9030,"database":"<数据库或空字符串>","username":"<数据库账号>","tlsMode":"disabled","doris":{"strategy":"round_robin","endpoints":[{"host":"fe1.example","port":9030},{"host":"fe2.example","port":9030}]},"poolConfig":{"maxOpen":5,"maxIdle":1,"maxLifetimeSeconds":1800,"maxIdleTimeSeconds":300,"connectTimeoutMillis":5000,"queryTimeoutMillis":30000}}
```
context 只含上述字段、可选 identifier、groupId、`sessionParameters` 和 `ssh:{bastionId,versionId}`，以及 Doris 的 `doris:{strategy,endpoints}`；绝不包含密码/token 或服务端只读字段。groupId、sessionParameters 和 ssh 是否提供及其值、Doris 节点列表和证书名称必须与后续业务参数完全一致。对已有参数的连接更换密码或使用新密码测试时，须在受保护计划和后续调用中明确提供拟使用的 sessionParameters；不能省略后依赖当前配置。使用 SSH 连接替换或测试数据库密码时必须显式提供跳板机 ID 和经核对的 versionId；版本变化后重新申请输入。更新先用 connection_get 取得当前配置，合并本次已授权变更，再把拟使用配置放入 context.connection。页面显示真实目标连接和本次拟使用配置；后续业务参数必须与这份计划一致，改计划就重新申请引用。

请用户核对页面名称、类型、服务器、数据库和账号后填写，再查sensitive_input_status。无密码数据库让用户明确勾选“此连接使用空密码”，不要仅依赖空输入框。就绪后业务工具只传inputRef。引用绑定当前OAuth连接、用户、用途和目标，五分钟/单次；修改用途或断线后不能随意复用。业务失败后先核对结果，再决定是否需重新填写。

启停、删除、撤销凭据均使用已核对的修订。连接测试不授权后续动作。`connection_delete` 传 `id`、`revision` 和 `confirmed:true`，只移除平台连接，不删除外部数据库，可能清理未占用的凭据版本。先核对是否为主 Doris、是否禁用、分页依赖、在途占用及已知脚本对连接变量的使用。检查结果不能排除外部使用方。切换主连接、禁用、重新绑定依赖和删除须明确列在批准范围内。保护规则拒绝时报告原错误，不自动改绑。

主Doris仅在用户明确要求时修改；它只是默认选择，不改变已有接口的固定绑定。保留凭据撤销前，通过 `connection_credential_versions` 按连接 ID 和游标分页核对真实 `versionId`、当前版本标志及读取、Doris SQL、Stream Load、定时导入的保留占用；`importPins:null` 表示该类占用不可观察，不能当作零。撤销当前凭据会使连接不可用，撤销被占用的保留凭据可能阻碍原操作核对；现有撤销动作不会因占用自动拒绝，须先向用户说明影响并明确确认。占用和版本列表是当时观察，不代表锁定后不会变化。

连接依赖可用 `connection_dependencies` 的 page/pageSize 分页；正在核对原生读取占用时优先用 `native_read_leases_page`，按 `nextCursor` 逐页读取本人管理员可见事实。结果为非快照的实时观察，不以空页、超时或租约未列出推断外部读取已停止。需要主动核对时，按具体任务授权调用 `native_read_lease_reconcile`，传原连接 `id`、从列表取得的字符串 `leaseId` 和该租约最新 `revision`；只有充分停止证据才会记为 stopped，证据不足继续保持未知。

`connectTimeoutMillis` 限制建连。`queryTimeoutMillis` 限制交互查询，普通受控查询还要取本次操作剩余时间中更小的值。后台流式读取及写入使用独立长时限。`maxOpen` 按进程、连接合计，拆分的普通池与长时池共享额度。同一连接同时读写导入需至少两个名额。数据库原生设置仍可能更早终止操作。

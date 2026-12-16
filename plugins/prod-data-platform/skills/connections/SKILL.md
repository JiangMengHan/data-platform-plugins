---
name: prod-data-platform-connections
description: 线上：在数据开发平台发现、测试或维护数据库连接，浏览库表、字段和样本，按授权执行 SQL。插件不支持所需的改表等操作时，生成 SQL 并提示用户手动执行。
---

**当前环境：线上。** 只有用户对当前任务明确要求连接线上时才使用 `prod-data-platform` 对应的 MCP 工具，不混用测试服。环境不明确时先询问。只读授权不含写入。线上删除须先说明目标、影响和恢复限制，取得明确确认。

# 连接发现与维护

查表先看[各引擎能取得的结构证据](references/discovery.md#能取得哪些结构证据)。为写入做准备时同时核实源、目标和实际投影。浏览结构无需读取业务行，连接测试成功也不能证明有目标写权限。

先区分[工作台只读、接口、导出与单次执行](../apis/references/sql-paths.md)。数据库名称可见、能单独查询两库、允许同条 SQL 跨库是三件事。未固定库 MySQL 的一次性跨库只读查询，按[库范围和合并示例](references/discovery.md)使用 `data_api_workbench_query` 的 `readDatabases`。此清单只约束本次 SELECT。

改表先核对现有定义和目标方言，Doris 先查[管理 SQL 范围](../doris-tables/references/allowlist.md)。插件不支持且确认尚未提交或本次未生效时，按[手动执行 SQL](references/sql-console.md#手动执行-sql)给出完整语句和验证方法。已受理或结果未知时只核对原操作，不提示用户重复执行。

查找工具、确认要求或必填参数时，按需查[本模块工具表](references/tools.md)。

`connection_set_enabled` 按修订启停，不会顺带测试连通性。主 Doris 用 `connection_primary_doris_get` 查当前设置，`connection_primary_doris_set` 改默认值不迁移已绑定接口。撤销历史凭据前用 `connection_credential_versions` 和 `native_read_leases_page` 核实占用，确认具体版本及恢复影响后才可用 `connection_credential_revoke`。SSH 跳板机测试成功还需要单独验证目标数据库。

多项关联业务操作或单项高风险操作（含线上删除）先按[任务方案与高风险操作确认](../task-planning/SKILL.md)核对影响并取得明确认可。已批准的同一方案无需逐步重复确认。

规划、新建或改造数据连接时，先读取[多项目数据开发规范](../development-standards/SKILL.md)。已有连接不因规范不符而改名或重复创建。

涉及连接、数据库、表的业务含义或数据开发时，先按[业务知识工作流](../knowledge/SKILL.md)检索相关项目和平台事实；只主动记录符合该技能条件的长期业务逻辑，简单资源归属不自动入库，也不为完善知识而追问。

发现库表或配置连接时，按需读取类型和连接列表，再按稳定 ID 操作。排查已保存连接时通常从 `connection_list` 开始，无须先调用 `connection_types`。连接工具根级参数叫 `id`；工作台和接口定义里的同一连接标识叫 `connectionId`。按当前工具 schema 填写，不按工具名字猜字段。连接的 `identifier` 是创建后固定的易读标识，工作空间使用它自动注入连接变量；它与操作资源的 `id` 不同。

- 浏览数据库、表、字段、DDL和样本时，按需阅读 [发现参数与顺序](references/discovery.md)。
- 查看 `connection_get` 的连接池运行指标时，阅读[指标范围及口径](references/discovery.md)。
- 需要执行受限只读查询或在独立会话中执行用户授权的数据库命令时，阅读 [SQL 工作台](references/sql-console.md)。
- 创建/修改/启停/删除/主连接/凭据维护时，按需阅读 [连接变更](references/maintenance.md)。
- 连接分组是可选的组织方式，可通过 `connection_group_list` 查看，按需创建、修改和删除空分组；分组不改变连接授权或数据库访问。
- SSH 跳板机通过 `ssh_bastion_list` / `ssh_bastion_get` 管理；连接选择跳板机后，数据库 IP、域名和回环地址均从跳板机的网络环境解析和访问。Doris 暂不支持 SSH。详见 [连接变更](references/maintenance.md)。

排查数据库连接时，先用 `connection_list({"page":1,"pageSize":20})` 找到真实连接，从 `items[].id` 取得 ID，再用 `connection_get({"id":"<连接ID>"})` 核对类型、地址、端口和状态。`enabled` 是启用配置，`available` 是平台侧凭据等是否可用，均不是数据库实时健康；`lastTest` 是历史观测，应同时看 `testedAt` 和 `testedRuntimeGeneration` 与当前 `runtimeGeneration`，旧记录不能证明当前可达。

在任务允许记录测试观测时，`connection_test({"id":"<连接ID>"})` 从平台使用已保存凭据做一次连接测试，需要管理员权限；它会记录凭据使用安全事件，并可能更新该连接的最近测试观测，但不修改连接配置或启用状态。严格要求不产生持久记录时不要调用；仅报告现有观测及其时间。测试成功只说明该次从平台的连接测试成功，失败也不单独证明数据库宕机。结合服务器服务、进程与日志时，转到 `prod-data-platform-hosts` 技能，并先确认连接与服务器是同一目标。

连接测试不作为启用、设主或发布的前置授权。修改前读取当前 revision；主 Doris 不改变已有固定绑定。

秘密通过受保护网页和单次inputRef提交；credentialAction=keep不申请密码引用。不要将密码放入配置JSON、聊天或日志。

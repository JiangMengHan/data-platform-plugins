# 调用前判断影响

技能中的工具表来自编译时注册。实际使用先对照当前环境的工具及输入结构、本人权限和目标版本。出现同名工具但缺字段时，核对服务部署和客户端发现缓存，必要时重新连接并再次查看签名。不能省略保护字段、换目标或凭插件版本宣称环境已支持。

| 用户意图 | 合适的做法 | 不要从名称推断的行为 |
|---|---|---|
| 只读核对 | 优先读取对象、契约、审计及原运行。需要样本或实际 SQL 再核对范围。 | Query 是注册分类。查询数据、远程探测、申请受保护输入、消耗引用和修复状态各有影响。 |
| 检查连接 | 已保存的 `connection_test` 可能更新最近观测。`connection_test_draft` 换密码时消耗绑定计划的引用。 | `ssh_bastion_test_draft` 先核对指纹并传 `confirmed:true`。它和 `host_test_draft` 都会消费一次性引用。`ssh_bastion_test` 只测跳板机。`kafka_cluster_test` 实际联系集群。 |
| 填写秘密 | `sensitive_input_begin`、`workspace_variable_input_begin` 建立受保护的引用。 | 看到引用、通过测试、获得登录态均不能证明保存、执行或业务授权。 |
| [客户端报表授权](../../portal-access/SKILL.md) | 查现状用 `portal_access_get`。拟变更时用 `portal_access_preview` 生成一次性令牌，确认后调用对应命令。 | 预览不改变权限。修改权限组会影响关联用户，撤销一个来源后需核对剩余来源。 |
| 分析 SQL | `EXPLAIN_ONLY` 用于计划。`data_api_saved_sql_analysis`、`data_api_sql_analysis`、`data_api_workbench_analysis` 的 `PROFILE` 都需明确授权和 `confirmExecution:true`。 | PROFILE 会真正查询，`sql_console_query_start` 会启动远端读取。只查已有 Doris Profile 用 `doris_query_profile`。 |
| 查看和恢复 | 只读先用 `doris_operation_get`、`operation_log_get`、`native_read_leases_page`。 | `doris_operation_inspect` 可能修复审计，`native_read_lease_reconcile` 可能回收占用，不能用来满足仅查看的要求。 |
| 变更草稿或写入 | 先按方案核对对象、修订、预期差异与影响，按实际签名填写。 | 工具表标为“命令·无确认字段”的知识创建与修改、工作空间节点写入、Stream Load 部分步骤都需要对应授权。Kafka 建 Topic 和发消息要求 `confirmed:true`，发送会触发真实下游。 |
| 预览、导出和发送 | 报表面板写绑定、下载凭证、渠道测试、公告发送、重发分别确认。 | `report_panel_execute` 即便 `preview:true` 也可能真实写入。`report_export` 登记意图。`data_export_link` 返回持有即可下载的链接。 |

## 数据库命令

- `sql_console_execute` 和 `doris_sql_execute` 分别按单次会话和管理 SQL 规则处理。`confirmed` 只用于用户已经确认的目标和原文。涉及删除、覆盖、更新、改权限、影响原对象的 DDL、存储过程、多语句或影响不明的通用命令时，先明确环境、影响范围、已批准 SQL 和恢复条件。已确认这些影响后才可按签名同时传 `impactConfirmed:true`。同一批准范围不重复询问。不能默认置真。`sql_impact_confirmation_required` 表示本次欠缺影响确认，不能擅自重提。
- 普通查询用受控查询入口。临时 MySQL 跨库读取需明确 `readDatabases`，不能由导入授权推导。定时任务按原发布版本和授权范围执行。语法未识别不代表可以自动切换到权限更宽的入口。
- 工具缺字段时核对服务与插件版本。即使目录中声明支持，也要以本次实际发现和授权为准。带可选 `attemptId` 的命令在首次调用前保存编号，按原工具和本人用 `operation_attempt_get` 核对。核对身份不等于可自动重发。

## 开始前保存什么

- 工具契约包含 `revision`、`expectedRuntimeGeneration`、`expectedVersionId`、`primaryRevision` 或预览令牌时，从本次读取中取得并核对，不能互相替代。无修订保护的更新先重读目标，说明并发风险，写后再核对。
- 使用领域要求的 `requestId` 或 `attemptId`。支持可选 `attemptId` 的命令也提前生成并保存，按[原操作核对表](../../recovery/references/commands.md)选择入口。受理、运行、提交、可见和外部接收分别记录。无唯一证据保留未知，不自动重放。
- 管理端登录和会话、服务主体管理、Doris 页面专用动作与预留取消并非本插件开放的通用工具。不要从管理端菜单推导 MCP 操作。反过来，工具存在也不证明外部引擎版本、配置、表权限、Worker 或存储已就绪。

---
name: prod-data-platform-apis
description: 线上：在数据开发平台开发查询接口、导入来源接口或写接口，核对源表、SQL 实际输出与目标表。支持前置查询、跨数据库结果传参、对外参数合并、SQL_QUERY、SQL_EXECUTE、组合查询、调试、发布、版本影响与目录管理。
---

**当前环境：线上。** 只有用户对当前任务明确要求连接线上时才使用 `prod-data-platform` 对应的 MCP 工具，不混用测试服。环境不明确时先询问。只读授权不含写入。线上删除须先说明目标、影响和恢复限制，取得明确确认。

# 接口开发与查询

涉及字段来源、加工规则、条件依赖或版本绑定时，将[数据血缘](../lineage/SKILL.md)纳入开发和验收。变更生效后主动查重、创建或更新并双向复查，无需用户另行提醒。

对外授权、反查外部调用方和按调用方下载 Markdown 只用[接口开放](../open-api/SKILL.md)。发布影响中的 usage.externalRoutes 统计直接固定引用（含停用），不代表可调用数量。内部发布不会自动切换外部路径。


配置前置查询、合并对外入参或检查结果字段传参时，先读[前置查询取参](references/pre-query.md)。

先选接口用途。给报表查询看 FINAL，跨连接搬明细用允许原始行的 `SQL_QUERY`，同库直接写入用 `SQL_EXECUTE`。开发导入来源或写入接口时，先由 AI [核对源表、SQL 实际输出和目标表](../development-standards/references/table-mapping.md)，再设计字段和写法。单纯查数不要求有目标表。

先按[SQL 入口、方言与预算](references/sql-paths.md)编写查询。遇到函数识别、参数或版本差异时查[函数表](references/sql-functions.md)。保存版调试按当前规则，已发布版本沿用发布时的规则。需要管理元数据时改查[管理查询的适用范围](../doris-tables/references/allowlist.md)，不能据此扩大业务接口能力。

查找工具、确认要求或必填参数时，按需查[本模块工具表](references/tools.md)。

接口查询涉及脚本处理时，先按[执行负载](../overview/SKILL.md#执行负载)分开查看 API 与 Worker 的等待数。等待计入脚本预算。出现 `busy`、`execution_timeout` 或 `execution_cancelled` 时按原请求、执行阶段和回执核实，不能据此推定其他步骤或写入的结果。

改名称或说明用 `data_api_update`，移动用 `data_api_move`，复制用 `data_api_copy`，启停用 `data_api_set_enabled`。逻辑变更走 `data_api_version_save`，核对 `report_api_impact` 的直接依赖和截断后再单独 `data_api_publish`。`data_api_version_latest` 与 `data_api_published_get` 可不同，按发布版本执行用 `data_api_query_checked`。JOIN 表达式先查 `data_api_expression_functions` 和 `data_api_expression_check`，不要套用 SQL 函数表。

多项关联业务操作或单项高风险操作（含线上删除）先按[任务方案与高风险操作确认](../task-planning/SKILL.md)核对影响并取得明确认可。已批准的同一方案无需逐步重复确认。

规划、新建或改造数据接口、目录或新增业务查询逻辑时，先读取[多项目数据开发规范](../development-standards/SKILL.md)。已有资源不因规范不符而改名或迁移。

处理具体业务的数据接口或 SQL 前，先按[业务知识工作流](../knowledge/SKILL.md)检索相关项目和平台事实；交流中按该技能主动记录符合条件的长期业务逻辑，不为补全未披露的信息追问。

从旧数据平台迁移接口时，先读取[旧平台迁移技能](../legacy-migration/SKILL.md)，结合插件中的旧版说明、旧配置和实际数据库理解并核对业务逻辑。

为定时任务准备接口时先按[定时任务选型](../development-standards/SKILL.md#定时任务选型)区分两种用途。平台传输原始行用 `SQL_QUERY`，同库搬数或汇总能用一条写入 SQL 完成时优先用 `SQL_EXECUTE`。写入接口无需开启原始行导入。

先按任务选择参考，不默认加载全部内容：

- 工作台、固定JSON或SQL_QUERY的创建/保存/调试/发布/查询：[读取与查询定义](references/read-query.md)。
- 要把 `SQL_QUERY` 用作定时导入来源，创建或保存前先核对[原始行导入条件](references/import-source.md)。获准导入原始列时在 `definitionJSON` 内显式设 `"allowImportSource":true`。预览成功只验证查询，无法验证导入。
- 编写或审查 SQL_QUERY / SQL_EXECUTE 的 XML 模板时，先读取[动态 SQL 完整指南](references/dynamic-sql.md)：包含节点、表达式、全部模板函数、参数缺省与示例。不要按完整 MyBatis/OGNL 语法推断。
- JOIN_QUERY/UNION_QUERY：[组合查询](references/composite.md)。
- 加工、字典、汇总和RAW缓存：[结果处理](references/processing.md)。
- SQL_EXECUTE 和批量执行：[写命令](references/write-commands.md)。
- 版本切换、归档、移除或移动目录前，读[版本与目录维护](references/management.md)。

先读取类型、连接元数据和接口定义。definitionJSON、paramsJSON、batchItemsJSON 使用精确 JSON 文本，禁止经 JavaScript Number 改写大整数或小数。元数据分页不等于业务结果分页：正式查询返回完整 FINAL，超限须明确失败，不能拼接分页伪装完整结果。

保存配置追加版本，发布另行切换指向；保存版本查询和 SQL 调试仅接收已保存 versionId，不存在未保存草稿预览。树移动使用 `data_api_tree_move` 完成原子移动与排序。EXPLAIN 只读，PROFILE 会实际执行查询，按用户明确选择设置 confirmExecution。

字典候选先指定当前接口 excludeApiId 并固定版本。RAW 缓存和 FINAL 区分；写成功后刷新失败单独说明。用户要求导出已获授权结果时由宿主导出，不绕过完整结果限额。

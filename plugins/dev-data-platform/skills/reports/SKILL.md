---
name: dev-data-platform-reports
description: 测试服：在数据开发平台创建、配置、预览、发布、查询或归档报表与数据面板，检查接口依赖，处理面板真实写入。
---

**当前环境：测试服。** 只使用 `dev-data-platform` 对应的 MCP 工具，不混用线上插件。日常任务未指定环境时默认测试服。删除、覆盖等操作的环境不明确时先澄清，不能默认执行。

# 数据报表与面板

查找工具、确认要求或必填参数时，按需查[本模块工具表](references/tools.md)。

先用 `report_capabilities` 和 `report_definition_validate` 识别当前服务契约。`report_api_impact` 对每份报表最多展示 200 项问题，核实是否截断、直接依赖和需重绑的任务。普通报表定义上限 1 MiB、参数最多 128 个、绑定 1 至 64 个，面板 `apiIds` 最多 64 个。`report_preview` 的 `publicationId` 填报表保存版本 ID，接口仍采用当前发布版本。`report_query` 使用发布标识。`report_export` 仅登记导出意图，不能当作下载成功。

多项关联业务操作或单项高风险操作（含线上删除）先按[任务方案与高风险操作确认](../task-planning/SKILL.md)核对影响并取得明确认可。已批准的同一方案无需逐步重复确认。

规划、新建或改造报表、面板及目录时，先读取[多项目数据开发规范](../development-standards/SKILL.md)。已有资源不因规范不符而改名或迁移。

处理具体业务报表前，先按[业务知识工作流](../knowledge/SKILL.md)检索相关项目和平台口径，并在交流中按该技能主动记录符合条件的长期业务逻辑。报表使用平台当前用户身份：超级管理员和管理员均可管理、预览及查询报表。`report_list`、`report_get`、目录树和保存历史属于管理入口；`report_available`、`report_schema` 和 `report_query` 查询已启用、已发布的报表。普通用户的统一认证及报表访问后续单独开发，不假设其当前可以连接 MCP。

从旧数据平台迁移报表时，先读取[旧平台迁移技能](../legacy-migration/SKILL.md)，结合插件中的旧版说明、旧配置和实际数据库理解并核对业务逻辑。

固定报表不配置行为、行操作或写入接口。主数据源仅允许已启用、已发布的 `SQL_QUERY`、`JOIN_QUERY`、`UNION_QUERY`；选项源还允许已发布的 `FIXED_DATA`。创建或配置时读取接口当前发布契约，但不要指定接口版本：每次报表查询自动使用接口当前发布版本。在途查询固定本次选定的接口发布版本和调用图，不承诺跨 SQL、数据源或 RAW 缓存属于同一数据库事务时点；接口重发后下一次查询使用新版本。不兼容时修复并保存/发布报表，不回退接口版本或删除用户配置。

`PANEL` 使用独立的 v1 定义，可在管理端和 MCP 配置、预览、发布并查询。两类管理员可在本人明确授权的操作范围内使用面板写绑定，普通用户的逐面板授权尚未实现。`report_panel_execute` 即使设置 `preview:true` 也会实际执行写接口。用户只要求查看或预览时不得调用，写入前核对目标、版本、参数与影响范围。创建或操作面板前读取[面板配置和操作](references/panel-draft.md)及[运行时与 HTML 示例](references/panel-runtime.md)，并先检查 `report_capabilities`。生成或修改面板界面时还须读取[面板界面与表单默认规则](references/panel-ui.md)：默认使用 Element Plus、按报表样式组织标题和筛选区，并为每个表格和图表提供数据导出；用户明确提出其他界面要求时以用户要求为准。

先按任务读取参考：

- 新建、配置或修改完整定义，选择表格列及图表：[定义与展示配置](references/definition.md)。
- 选择或配置固定报表的表单组件，判断绑定类型、选项和日期规则：[11 类表单组件](references/forms.md)。面板 HTML 表单使用上面的面板界面规则。
- 查找、复制、移动、版本、发布、查询、归档、删除目录及排障：[操作工作流](references/workflows.md)。

配置前用 `report_capabilities` 检查服务支持的报表配置版本；若与本技能的版本 3 不一致，先提示插件或服务契约不匹配。创建前可用 `report_definition_validate` 只读检查完整定义和当前接口契约；接口重新发布前用 `report_api_impact` 检查对已发布报表的影响。预检不保存、不发布、不执行数据查询；截断或并发修改后不能视为完整保证。

创建、配置保存和修改名称/说明均生成不可变保存版本；发布只切换报表发布指向，不生成版本。两类管理员均可预览已保存报表版本；普通查询使用当前已启用的发布版本。编辑时可用 `report_development_context` 一次读取管理资源及最新保存版本的修订；需要修改定义时显式传 `includeDefinition:true`。发布、启停等资源操作的 `revision` 使用管理资源修订，保存配置的 `revision` 使用保存版本修订。不要把报表保存版本、报表发布指向与数据接口版本混为一谈。

`definitionJSON` 和 `paramsJSON` 是精确 JSON **文本**；读取 MCP 的文本结果并保留数字原文，不能经 JavaScript `Number` 重编码大整数或高精度小数。工具写入需要 `confirmed: true`；仅在用户已授权该具体操作时设置，已有授权无需重复询问。创建报表、目录或复制时在调用前保存随机 `attemptId`；响应丢失时通过 `operation_attempt_get` 使用原工具名及编号核对，查不到唯一证据仍为未知，不自动重放。发生修订冲突先读取当前状态。查询返回完整结果，不提供业务分页拼接。

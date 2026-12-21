# 数据开发平台 Codex 插件

本仓库独立维护数据开发平台的 Codex 插件，同时作为公开 Git 插件市场。测试服和线上插件分别连接各自环境；平台服务、插件发布和用户授权相互独立。

| 测试服 | 线上 |
| --- | --- |
| <img src="plugins/dev-data-platform/assets/icon.png" width="80" alt="测试服插件图标"> | <img src="plugins/prod-data-platform/assets/icon.png" width="80" alt="线上插件图标"> |

## 先根据需求选入口

从[能力选择、操作前责任与网页差异](plugins/data-platform/skills/development-standards/references/decision-guide.md)开始。各技能的工具表同时列出用途、影响和参数。说明适用的版本以当前连接实际提供的能力为准。

| 你要做什么 | 优先查看 |
|---|---|
| 开发导入接口、分库搬数、同库写入 | [核对源表、SQL 输出与目标表](plugins/data-platform/skills/development-standards/references/table-mapping.md)及[32 库示例](plugins/data-platform/skills/scheduled-tasks/references/import-checks.md) |
| 查询、发布接口、报表或下载明细 | [SQL 入口差异](plugins/data-platform/skills/apis/references/sql-paths.md)、[报表](plugins/data-platform/skills/reports/SKILL.md)、[后台导出](plugins/data-platform/skills/data-exports/SKILL.md) |
| 查谁能看报表或面板、维护权限组、给客户端用户授权或撤权 | [客户端报表权限](plugins/data-platform/skills/portal-access/SKILL.md)仅供管理端超级管理员使用。客户端账号在管理端网页维护。 |
| 管理外部接口授权、下载 Markdown 文档 | [接口开放](plugins/data-platform/skills/open-api/SKILL.md)，仅超级管理员。密钥签发和轮换在管理端完成。 |
| 查询报表列来源、评估影响、维护字段映射 | [数据血缘](plugins/data-platform/skills/lineage/SKILL.md)。网页只读，插件按授权预览和提交。 |
| 处理文件、消息、流式入仓 | [Doris 导入](plugins/data-platform/skills/doris-imports/SKILL.md)、[Kafka](plugins/data-platform/skills/kafka/SKILL.md)、[数据 ETL](plugins/data-platform/skills/data-etl/SKILL.md) |
| 在工作空间内编写代码、运行一次或持续运行 | [工作空间树与发布版本](plugins/data-platform/skills/workspaces/SKILL.md)、[常驻任务与 Kafka 批处理](plugins/data-platform/skills/resident-tasks/SKILL.md) |
| 判断权限、诊断故障或核对原操作 | [连接与身份](plugins/data-platform/skills/connect/SKILL.md)、[概览](plugins/data-platform/skills/overview/SKILL.md)、[恢复与回执](plugins/data-platform/skills/recovery/SKILL.md) |

## 安装与更新

在 Codex 插件界面添加公开的 GitHub 仓库地址、选择 `main`，或使用：

```bash
codex plugin marketplace add https://github.com/JiangMengHan/data-platform-plugins.git --ref main
codex plugin add dev-data-platform@data-platform-private
# 需要线上插件时：
codex plugin add prod-data-platform@data-platform-private
```

更新时刷新市场并重新安装所需插件，然后开启新聊天：

```bash
codex plugin marketplace upgrade data-platform-private
codex plugin add dev-data-platform@data-platform-private
```

线上插件使用 `prod-data-platform@data-platform-private`。测试服和线上插件均已安装时，更新插件统一升级到同一版本；刷新共享市场可能同时更新已安装的两个插件。部分客户端可能在启动时自动刷新，具体时机以实际版本为准。已有同名本地市场的用户应先检查 `codex plugin marketplace list` 中的来源，避免把旧本地来源当成 GitHub 来源。添加仓库不等于获得平台权限；每位用户还需通过宿主的 OAuth 流程使用自己的平台身份。

测试插件连接内网测试服，使用者需具备相应网络访问能力。线上插件只在用户对当前任务明确要求访问线上时使用。

## 操作前的确认

多项关联业务操作和单项高风险操作按[任务方案与高风险操作确认](plugins/data-platform/skills/task-planning/SKILL.md)处理。只要求评估时限于获准的只读检查。线上删除先核对对象、影响和恢复能力，具体情形见[删除与批量变更确认](plugins/data-platform/skills/task-planning/references/destructive-changes.md)。同一方案已获明确批准时，无需逐步重复确认。发生意外变化或结果未知时停止相关步骤，按[原操作核对索引](plugins/data-platform/skills/recovery/references/commands.md)查证。

[数据开发规范](plugins/data-platform/skills/development-standards/SKILL.md)涵盖新建、存量改造、历史回填、上线和验收。这些指引约束插件的操作流程，平台仍按本人身份、实际工具和服务端规则执行。安装插件不授予线上访问、业务写入或长期知识维护权限。

## 失败处理

排查定时导入时按[定位、对账和补数](plugins/data-platform/skills/recovery/references/import-failures.md)读取原运行、已提交批次和目标数据。运行失败不代表已写入数据回滚。数据已齐则结束，缺失时先列出方案，获批后只补仍然缺失的记录。下一轮调度不重跑历史窗口。插件在用户调用时排查，不承诺无人值守补数。

## 定时任务开发

新任务按[定时任务选型](plugins/data-platform/skills/development-standards/SKILL.md#定时任务选型)选择。普通同步优先定时导入，同库搬数和汇总优先 SQL 接口执行，复杂业务或外部系统交互再评估脚本。建表或配置导入前按[导入兼容性检查](plugins/data-platform/skills/scheduled-tasks/references/import-checks.md)逐个核对来源。任务结果与写入影响按[运行结论](plugins/data-platform/skills/scheduled-tasks/SKILL.md#先报告运行结论)分别说明。

## 插件钩子

从 0.1.136 起，两个环境包各自包含 Windows、macOS 和 Linux 的 x64、ARM64 程序。文件展开和业务知识复核用同一份 Go 源码，运行时无需安装 Go、Python 或第三方包。Windows 通过系统的 `powershell.exe` 选择 `hooks/bin/windows-x64.exe` 或 `windows-arm64.exe`。macOS 和 Linux 使用 `/bin/sh` 和 `uname` 选择对应的可执行文件。钩子直接通过标准输入和输出交换 UTF-8 JSON。

安装或更新后，在 Codex 的 Hooks 页面重新审核并信任对应环境的四条钩子，再开启新会话。仅在列表中看到钩子不能确认它已执行。若仍看到 `py -3`，请核对实际安装的插件版本。启动失败时检查对应程序是否完整、是否允许执行及启动命令是否可用，不需要更改系统脚本执行策略。钩子不扩大平台权限。

### 业务知识复核与主动维护血缘

插件包含 `PreToolUse`、`PostToolUse` 和 `Stop` 钩子：本轮调用或尝试调用平台登记为 `Command` 的 MCP 工具后，在结束前要求 AI 按知识技能复核是否有值得保存的业务逻辑；仅调用 `Query` 工具不会触发。前置标记用于覆盖宿主不会触发 `PostToolUse` 的失败调用，不能把失败或拒绝视为成功。混合读写的 `sql_console_execute` 按平台的 `Command` 分类处理。钩子按环境和会话轮次隔离，状态只包含无内容的标记，不保存对话、工具参数或结果。未登记的新工具不会触发，平台工具分类变化时需同步命令列表。

[血缘复核名单](plugins/data-platform/hooks/lineage-tools.json)是命令名单的子集。接口和报表的创建、版本保存与发布，ETL、定时导入、定时写入、脚本及相关 Doris 对象的变更会在同一次提醒中加入[字段血缘复核](plugins/data-platform/skills/lineage/SKILL.md)。通用 SQL 工具也可能改变结构，因此先按本轮实际操作判断。只读 SQL、仅改说明或未生效的操作不据此登记血缘。单独提交血缘、维护知识、管理权限、清理缓存或触发既有任务只复核业务知识。混合操作保留血缘提醒。

常驻任务的创建、配置更新、删除和切换版本会提示复核血缘。启动可指定历史修订，因此也触发复核。仅运行已有版本且字段、规则与绑定均无变化时无需写入。停止和原版本重启只复核业务知识。

钩子只依据工具名标记待复核类别，不解析 SQL 或结果，不访问平台。每个环境每轮最多提醒一次。插件在开发时主动查重并维护字段血缘。首次登记创建资产、字段和规则，已有登记复用并按差异修订。本人持续授权或已批准方案覆盖时，AI 在实际变更生效后预览、提交并双向复查，无需逐次提醒。即使未启用钩子，也按领域技能执行。未授权时主动提出具体方案，移除和恢复须核对相应授权。标记目录每个 UTC 小时最多扫描一次，清理超过 24 小时的空标记。

### 本地文件展开

插件的 `PreToolUse` 钩子还支持两类受控本地文本文件输入：

- 数据 ETL 创建和更新可用 `transformConfigFile` 传当前工作区内相对路径，代替整段内联 `transformConfig`。两个字段必须二选一；操作须已带 `confirmed:true`，文件限制为 512 KiB。
- 工作空间可用 `contentFile` 创建或保存单个 UTF-8 文本文件，代替内联 `content`。两个字段必须二选一；草稿写入不要求 `confirmed`，允许空文件，单个文件最多 10 MiB，实际还受工作空间可用容量和整个请求的 JSON 编码大小限制。

钩子只读取普通文件，拒绝绝对路径、工作区越界、符号链接、无效 UTF-8、NUL 字节和超限文件，并在 MCP 请求发送前把正文写入对应内联字段、删除文件字段。目录、二进制文件、批量文件和 ZIP 不使用此入口。这样正文不会作为模型生成的工具参数进入模型上下文；但正文仍会经过本地 MCP 传输和网络发送到平台，不应将文件当作秘密载体。文件无效时钩子拒绝调用。若宿主跳过钩子，平台会拒绝未展开的文件字段。

## 维护与发布

- `plugins/data-platform/`：共享技能、参考资料、环境图标及基础清单。
- `plugins/dev-data-platform/`、`plugins/prod-data-platform/`：生成的环境插件，不单独编辑。
- `.agents/plugins/marketplace.json`：Codex 插件市场清单。
- `cmd/data-platform-hook/` 包含钩子源码和测试。`scripts/build_hooks.py` 用 `go.mod` 指定的 Go 工具链交叉编译六个目标，关闭 CGO，移除本地路径与版本库信息。
- `make sync` 重建钩子并生成两个环境包。`make check` 在任务临时目录重编译、逐字节比对六份程序，检查包内容和执行权限，并通过实际钩子命令运行回归测试。只在当前宿主运行对应的程序，交叉编译不能代替其他系统的运行验证。
- `scripts/sync-mcp-command-tools.py`：以指定平台源码的 MCP 注册表核对或更新钩子命令列表；插件构建不依赖平台源码。
- `scripts/verify-data-platform-plugin.py` 与 `scripts/test_platform_plugins.py`：校验资源、环境隔离及技能引用。
- `tests/`：插件示例的运行与模板测试。

### 工具与 SQL 规则的版本核对

普通使用和离线检查不需要平台源码。`make check` 会核对索引指纹、技能链接、工具在流程正文中的引用和命令钩子分类。离线检查不能检测其他仓库随后发生的变化。

维护者在可信的平台工作区运行 `python3 scripts/check-platform-contracts.py --platform ../data-platform`。它用 Go 测试临时覆盖文件读取全装配注册、输入与显式输出结构、确认提示、SQL 函数、方言、变量和建表回显属性，不请求平台服务。`scripts/contract-probes/review-files.txt` 另列需人工复核的业务规则文件。命中差异时先审查对应实现和旧版兼容性，更新操作说明、限制、案例及必要的钩子分类。新模块须核对分类及影响，新规则文件须补进列表。

确认后加 `--write` 重建共享插件中的模块工具表、函数表及脚本目录中的摘要，再按下方命令同步环境包、执行验证和源码比对。不要手改生成的表。核对通过仅表明与指定源码一致，无法替代目标环境工具发现、角色授权、驱动兼容性和真实链路验收。

修改钩子、共享技能或环境配置后，更新共享清单版本。维护者需准备 Go、Python 3、Node.js 和 pnpm。

```bash
make sync
pnpm install --frozen-lockfile
make check
```

平台 MCP 工具或 `Query` / `Command` 分类变化时，先从对应版本的平台源码同步并核对命令列表，再执行上面的同步与检查。同时检查新增或调整的命令是否可能改变字段依赖、版本绑定或加工规则，按实际用途维护共享的 `hooks/lineage-tools.json`。同步时会拒绝重复、未排序、非命令或血缘自身的工具。

```bash
python3 scripts/sync-mcp-command-tools.py --registry ../data-platform/backend/internal/transport/mcp/registry.go --write
python3 scripts/sync-mcp-command-tools.py --registry ../data-platform/backend/internal/transport/mcp/registry.go
```

核对差异、平台服务兼容性及两个环境包后，提交并推送至此仓库的 `main`；已配置该市场的客户端可以刷新到新版本。不要将密码、令牌、私钥或完整连接串提交到仓库。平台能力发生变化时，需在同一任务同步维护对应插件，而不是以插件发布代替平台发布。

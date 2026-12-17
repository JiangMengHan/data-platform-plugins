# 插件仓库开发约定

- 开始任务先阅读 `README.md`、检查 `git status --short` 和受影响目录中更具体的 `AGENTS.md`。保留用户与其他任务的未提交修改；不得自动重置、清理、暂存或改写历史。
- `plugins/data-platform/` 是共享插件源码；测试与线上目录由 `python3 scripts/sync-data-platform-plugins.py` 生成，不单独编辑。平台 MCP 功能、参数、错误或业务语义发生变化时，同一任务更新对应技能、参考资料与环境包；不改变平台服务的授权、审计及未知结果恢复边界。
- 每次修改插件源码、图标或环境配置时推进共享清单版本、同步生成环境包，并运行 `make check`。新增或调整 MCP 能力按实际影响验证工具、权限、失败与恢复，不以静态校验冒充真实连接验证。
- 测试和线上插件分别指向各自环境；默认不得连接生产，只有用户对当前任务明确要求时才连接。测试服可按需使用，且不影响其他项目。不得将密码、token、私钥、完整连接串或用户数据写入插件、日志、测试快照或仓库。
- 用户确认插件更新时测试服和线上插件统一升级到同一版本；共享市场刷新可能同时更新已安装插件。更新客户端插件不代表授权连接或操作线上平台。
- 客户端插件统一从 GitHub 插件仓库 `main` 的已发布提交更新。用户要求或已授权更新时，先核对目标版本已推送 GitHub，确认本机 `data-platform-private` 市场的来源与分支，再执行 `codex plugin marketplace upgrade data-platform-private`；按需分别使用 `codex plugin add dev-data-platform@data-platform-private` 和 `codex plugin add prod-data-platform@data-platform-private` 安装或更新。使用 `codex plugin list --marketplace data-platform-private` 核对两套插件的安装状态与目标版本，并核对市场快照提交及已安装内容与 GitHub 发布版本一致；更新后开启新聊天重新发现工具。不得将未发布的本地工作区提交合入或复制到市场快照、安装缓存中冒充 GitHub 更新；来源、提交或版本不一致时先排查并报告。
- 两个环境的钩子共用 `cmd/data-platform-hook/` 的 Go 源码。执行 `make sync` 重建六个目标并同步发布包，保留 Unix 可执行权限，发布文件包含 `hooks/bin/` 和 Go 许可。运行 `make check` 比对源码构建和包内程序，并按实际宿主分别报告编译和运行情况。客户端运行钩子不依赖 Python。
- 平台 MCP 工具或 Query/Command 分类变化时，同步 `plugins/data-platform/hooks/command-tools.json` 并生成两个环境的钩子；用 `scripts/sync-mcp-command-tools.py --registry <平台 registry.go>` 核对。同步审查共享的 `hooks/lineage-tools.json` 是否需调整，只有可能改变字段来源、加工或版本绑定的命令才在同一次提醒中要求血缘复核。复核不授权血缘维护。钩子只保存空标记，不保存对话、调用参数、结果或秘密；环境、授权和结果未知边界沿用业务知识技能。
- GitHub 公开仓库是插件市场的发布源。所有提交历史及插件文件均公开，严禁提交凭据或用户数据。`main` 更新可能被用户客户端获取；仅在用户授权发布且已完成相应验证时推送。插件安装不代表平台服务已更新或业务链路已验证。
- 每个新任务在写入中间文件前运行 `export TASK_DIR="$(./scripts/new-task.sh task-name)"` 并设置 `TMPDIR="$TASK_DIR/work" TMP="$TASK_DIR/work" TEMP="$TASK_DIR/work"`。规划、日志与其他临时产物仅写入本任务目录；不清理其他任务的文件。
- 用户要求提交时只暂存本任务明确相关的文件并核对暂存差异。UI/浏览器验证须用户明确要求；普通插件资源使用结构和适当的行为测试验证。

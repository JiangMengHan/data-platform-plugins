# 连接排查

## 名称相同但参数对不上

先对照当前会话实际暴露的输入结构和本插件随附的模块工具表。工具数量相同也可能是不同版本。检查根字段、嵌套位置、必填条件和返回能力。签名只显示任意对象或多个未展开分支时，不能认定可以任意传参。

| 想用的能力 | 需要辨认的字段或证据 |
|---|---|
| 分库读取和导入 | 临时工作台根层 `readDatabases`，发布查询定义内 `importDatabases`，定时导入任务的 `definition.sourceDatabase` 与 `definition.additionalSources[].sourceDatabase`。不自动退回默认库。 |
| 执行机取时 | 目标检查根字段与任务定义里的 `observedMicrosColumn`。缺失时不能用数据库时间或常数替代。 |
| Kafka、账号和外发 | 发消息和建 Topic 的 `confirmed`、账号变更的 `expected`、公告预览的正文与 `requestId`、发送的 `audienceToken`、重新派发的 `previewToken`。 |
| SQL 与脚本 | 高风险 SQL 的 `impactConfirmed`、工作空间任务定义中的 `connectionScope` 和 `networkMode`。不能因为缺字段就放宽权限。 |
| 查证及分页 | 注意工具是否有 `attemptId` 或自己的专用编号，Kafka 目录续页是否支持 `expectedCatalogVersion`。缺失时不能承诺相同的核对或一致性能力。 |

先重新发现该环境工具并核实已安装插件和服务版本。已有会话沿用旧签名时可在新会话核对。问题持续时报告缺少的具体字段、需要它的步骤和仍可执行的只读工作。不要尝试写入来探测版本。已提交却不确定结果时，刷新签名后也先查证原操作。

## 安装、连接和输入问题

先区分未安装/未启用、连接未就绪、OAuth失效和工具部分加载。优先使用宿主已提供的目录及连接状态，不用插件市场搜索代替工具目录。

默认 MCP 资源为 `https://d5j5mt3a8work.iccgame.com/api/mcp`，依赖当前线上服务器运行及客户端能直接访问该地址。维护者可核对 healthz 和 OAuth discovery 是否可达；普通使用者无需项目源码或启动命令。其他部署须将插件 URL 与服务器配置的 OAuth 资源地址保持一致；连接就绪后重试 `identity_me`。

工具部分缺失时记录客户端版本、实际目录数量和缺失名称，交维护者与当前服务端实际装配的模块及工具列表核对；未装配模块的工具不会列出。工具出现不代表外部系统健康，也不能代替业务权限检查。不假定重新授权或重启总能解决。当前包使用 `.codex-plugin/plugin.json` 与 `.mcp.json` 兼容格式；曾观察旧 portable 路径只暴露前 31 个工具，兼容路径此前验证过完整目录，31 不是 MCP 协议上限。工具范围会随平台版本变化；固定报表需服务端和插件均升级到支持报表的版本，作业及后台服务身份目前仍不作为本插件入口。

远程部署URL由用户或维护者明确提供，issuer/resource与部署配置一致；旧CLI不接受MCP条目auth扩展。不要覆盖个人config.toml或读取宿主凭据文件来修连接。

ETL 调用使用 `transformConfigFile`，或工作空间调用使用 `contentFile`，却返回 `local_file_input_unresolved` 时，说明本地钩子没有展开文件，平台不会读取客户端路径。先确认 Hooks 页面已启用并信任对应的 `PreToolUse` 文件展开钩子。自 0.1.136 起，该钩子运行插件 `hooks/bin/` 内的程序。Windows 需可运行系统 PowerShell 及对应 x64 或 ARM64 的 .exe，macOS 和 Linux 需保留可执行权限。若仍显示 `py -3`，检查已安装版本和会话是否已更新。ETL 创建或更新还必须带 `confirmed:true`，工作空间草稿写入不需要该字段。随后开启新会话重新发现插件。文件必须是当前工作区内的单个普通 UTF-8 文本文件，不接受绝对路径、符号链接、目录、二进制或批量内容：ETL 映射不超过 512 KiB 且不能为空，工作空间文件上限为 10 MiB 并允许空文件，旧部署可能仍限 1 MiB，另受空间和 JSON 请求额度限制。不要改用临时 HTTP 客户端规避授权和审计边界。

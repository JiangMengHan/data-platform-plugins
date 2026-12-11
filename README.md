# 数据开发平台 Codex 插件

本仓库独立维护数据开发平台的 Codex 插件，同时作为私有 Git 插件市场。测试服和线上插件分别连接各自环境；平台服务、插件发布和用户授权相互独立。

| 测试服 | 线上 |
| --- | --- |
| <img src="plugins/dev-data-platform/assets/icon.png" width="80" alt="测试服插件图标"> | <img src="plugins/prod-data-platform/assets/icon.png" width="80" alt="线上插件图标"> |

## 安装与更新

先取得此私有 GitHub 仓库的读取权限，并配置本机 Git 的 GitHub 认证。以下使用 SSH 地址，需先为自己的 GitHub 账号配置 SSH 密钥；也可以使用已配置 Git 凭据的 HTTPS 地址。在 Codex 插件界面添加仓库地址、选择 `main`，或使用：

```bash
codex plugin marketplace add ssh://git@github.com/JiangMengHan/data-platform-plugins.git --ref main
codex plugin add dev-data-platform@data-platform-private
# 需要线上插件时：
codex plugin add prod-data-platform@data-platform-private
```

更新时刷新市场并重新安装所需插件，然后开启新聊天：

```bash
codex plugin marketplace upgrade data-platform-private
codex plugin add dev-data-platform@data-platform-private
```

线上插件使用 `prod-data-platform@data-platform-private`。部分客户端可能在启动时自动刷新，具体时机以实际版本为准。已有同名本地市场的用户应先检查 `codex plugin marketplace list` 中的来源，避免把旧本地来源当成 GitHub 来源。添加仓库不等于获得平台权限；每位用户还需通过宿主的 OAuth 流程使用自己的平台身份。

测试插件连接内网测试服，使用者需具备相应网络访问能力。线上插件只在用户对当前任务明确要求访问线上时使用。

## 维护与发布

- `plugins/data-platform/`：共享技能、参考资料、环境图标及基础清单。
- `plugins/dev-data-platform/`、`plugins/prod-data-platform/`：生成的环境插件，不单独编辑。
- `.agents/plugins/marketplace.json`：Codex 插件市场清单。
- `scripts/sync-data-platform-plugins.py`：生成环境插件；`--check` 只核对是否同步。
- `scripts/verify-data-platform-plugin.py` 与 `scripts/test_platform_plugins.py`：校验资源、环境隔离及技能引用。
- `tests/`：插件示例的运行与模板测试。

修改共享技能或环境配置后，更新共享清单版本，执行：

```bash
python3 scripts/sync-data-platform-plugins.py
pnpm install --frozen-lockfile
make check
```

核对差异、平台服务兼容性及两个环境包后，提交并推送至此仓库的 `main`；已配置该市场的客户端可以刷新到新版本。不要将密码、令牌、私钥或完整连接串提交到仓库。平台能力发生变化时，需在同一任务同步维护对应插件，而不是以插件发布代替平台发布。

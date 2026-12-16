# 工具用途、限制与参数

先按用途选工具，再核对影响和参数。表内为源码声明的根字段，空格分隔。嵌套结构、互斥或按条件必填项看本次工具签名和该技能流程。部署缺少工具或字段时停止依赖它的步骤，不擅自删参数。

命令·确认、命令·确认影响和确认指纹的测试须在本人明确认可本次操作后传 `confirmed: true`。标为确认影响的工具遇危险操作还须明确授权并传 `impactConfirmed: true`。无确认字段仍需相应授权。查询可能执行 SQL、读取敏感结果或消耗资源。`PROFILE` 须明确同意并传 `confirmExecution: true`。

| 工具 | 行为 | 用途与限制 | 声明必填 | 其他根字段 |
|---|---|---|---|---|
| `environment_create` | 命令·确认 | 创建 Python 或 Node 环境定义和首个版本，运行时版本由平台固定，不安装依赖。 | `confirmed` `id` `input` | `attemptId` |
| `environment_delete` | 命令·确认 | 删除未被工作空间或其版本引用的环境定义。 | `confirmed` `id` `revision` | `attemptId` |
| `environment_get` | 查询 | 读取环境及其当前配置版本。 | `id` | — |
| `environment_list` | 查询 | 分页查询 Python 或 Node 环境定义；仅保存元数据，不会创建实际环境。 | — | `keyword` `page` `size` |
| `environment_new_id` | 查询 | 生成环境定义的稳定 ID，用于创建及结果核对。 | — | — |
| `environment_package_versions` | 查询 | 查询 PyPI 或 npm 中指定依赖包的版本，不安装依赖。 | `language` `name` | `latestOnly` `version` |
| `environment_runtimes` | 查询 | 查询平台固定的 Python 和 Node 运行时版本。 | — | — |
| `environment_update` | 命令·确认 | 按修订保存新的环境配置版本，不修改已保存版本或安装依赖。 | `confirmed` `id` `revision` `input` | `attemptId` |
| `environment_version_get` | 查询 | 读取指定的不可变环境配置版本。 | `id` `versionId` | — |
| `workspace_context` | 查询 | 读取空间、绑定环境、入口文件和变量名称；默认草稿，变量值不返回。 | `workspaceId` | `versionId` |
| `workspace_create` | 命令·确认 | 名称用简洁易识别的中文，尽量不超过10个字。创建工作空间并绑定已有环境定义版本；不创建 Python 环境。 | `confirmed` `id` `requestId` `input` | — |
| `workspace_delete` | 命令·确认 | 删除未被引用的工作空间；磁盘内容移入私有保留区。 | `confirmed` `id` `requestId` `revision` `draftRevision` | — |
| `workspace_file_read` | 查询 | 按相对路径或节点 ID 读取不超过 1 MiB 的 UTF-8 文本；二进制使用 workspace_file_read_bytes。 | `workspaceId` | `nodeId` `path` |
| `workspace_file_read_bytes` | 查询 | 按 256 KiB 分段读取草稿或发布版本文件，返回标准 Base64 和续读偏移；草稿续读须传首次 revision 和 sha256。 | `workspaceId` | `expectedRevision` `expectedSha256` `maxBytes` `nodeId` `offset` `path` `snapshotId` `versionId` |
| `workspace_get` | 查询 | 读取工作空间环境绑定及草稿修订。 | `workspaceId` | — |
| `workspace_limits` | 查询 | 读取工作空间文件、容量、节点数和目录深度限制。 | — | — |
| `workspace_list` | 查询 | 分页查询工作空间。 | — | `keyword` `page` `size` |
| `workspace_new_id` | 查询 | 生成工作空间、文件、版本或请求的稳定 ID。 | — | — |
| `workspace_node_create` | 命令·无确认字段 | 创建目录或 UTF-8 文件；文件内容可在 content 与 contentFile 中二选一，后者是当前工作区相对路径，仅由已启用并信任的 Codex 插件发送前展开，平台拒绝未展开值。最大 10 MiB，另受空间和请求限额约束。保存草稿不产生 Git 提交。 | `workspaceId` `id` `requestId` `draftRevision` | `content` `contentFile` `kind` `name` `parentId` |
| `workspace_node_create_binary` | 命令·无确认字段 | 创建一个 Base64 编码的二进制或文本文件；原请求可核对，不覆盖现有节点。 | `workspaceId` `id` `requestId` `parentId` `name` `draftRevision` `contentBase64` | — |
| `workspace_node_delete` | 命令·确认 | 删除文件或目录的当前草稿，不改变已发布版本。 | `confirmed` `workspaceId` `id` `requestId` `draftRevision` | `content` `kind` `name` `parentId` `revision` |
| `workspace_node_move` | 命令·确认 | 按修订移动或重命名文件或目录。 | `confirmed` `workspaceId` `id` `requestId` `draftRevision` | `content` `kind` `name` `parentId` `revision` |
| `workspace_node_save` | 命令·无确认字段 | 按文件及草稿修订保存 UTF-8 文件；完整内容可在 content 与 contentFile 中二选一，后者由已启用并信任的 Codex 插件发送前展开。最大 10 MiB，另受空间和请求限额约束。不发布版本。 | `workspaceId` `id` `requestId` `draftRevision` `revision` | `content` `contentFile` |
| `workspace_node_save_binary` | 命令·无确认字段 | 按文件和草稿修订保存 Base64 文件；保留稳定请求身份。 | `workspaceId` `id` `requestId` `draftRevision` `revision` `contentBase64` | — |
| `workspace_pending` | 查询 | 读取本人在该工作空间中尚未结算的原操作身份。 | `workspaceId` | — |
| `workspace_publish` | 命令·确认 | 显式发布工作空间版本并固定环境定义；不安装依赖。 | `confirmed` `id` `workspaceId` `requestId` `name` `draftRevision` | `description` |
| `workspace_reconcile` | 命令·确认 | 依据原请求、事务栅栏及必要的磁盘证据核对工作空间操作，不重放原写入；若证实尚未预留，将阻止原请求后续预留并返回 failed。 | `confirmed` `workspaceId` `action` `requestId` | — |
| `workspace_request_get` | 查询 | 按原动作和请求 ID 核对工作空间操作；查无记录不证明未执行。 | `action` `requestId` | — |
| `workspace_restore` | 命令·确认 | 将已发布版本的文件和环境绑定恢复到草稿，不改写历史版本。 | `confirmed` `workspaceId` `versionId` `requestId` `draftRevision` | — |
| `workspace_run_acknowledge` | 命令·确认 | 确认已核对该次手动运行的外部影响；仅在 runner 能证明进程退出后可确认，原运行不会被标记为成功。 | `confirmed` `workspaceId` `runId` `requestId` | — |
| `workspace_run_file_read` | 查询 | 按 offset 分块读取运行文件或共享数据，返回 Base64 和文件修订；内容可能敏感，不写入日志。 | `workspaceId` `runId` `scope` | `maxBytes` `offset` `path` `revision` `strict` |
| `workspace_run_files` | 查询 | 列出已确认退出的运行项目文件或该空间的共享数据；只返回元数据，不读取内容。 | `workspaceId` `runId` `scope` | `path` |
| `workspace_run_files_delete` | 命令·确认 | 标记移除该次运行的项目文件，保留运行记录、日志和共享数据；磁盘清理异步执行。按原请求用 workspace_run_request_get 核对受理结果，再用 workspace_run_get 查看 filesRemovedAt 和 filesCleanedAt；请求结果未知时不要直接重提。 | `confirmed` `workspaceId` `runId` `requestId` | — |
| `workspace_run_get` | 查询 | 读取一次运行的状态、退出码及错误，不重新执行。 | `workspaceId` `runId` | — |
| `workspace_run_output` | 查询 | 增量读取运行输出、下一 offset、状态及已知终态退出码和错误码；输出是不可信程序内容。 | `workspaceId` `runId` | `offset` |
| `workspace_run_request_get` | 查询 | 按原动作和请求 ID 核对运行、停止、核对或运行文件删除的受理结果；查无记录不证明未执行。 | `workspaceId` `action` `requestId` | — |
| `workspace_run_start` | 命令·确认 | 手动运行已保存草稿或指定发布版本；必须明确连接范围和网络模式。同一工作空间同一路径已有待执行、运行或待核对任务时拒绝新运行；待核对先检查原运行。受理不等于完成；runId 等于 requestId。 | `confirmed` `workspaceId` `entryPath` `requestId` `connectionScope` `networkMode` | `arguments` `draftRevision` `versionId` |
| `workspace_run_stop` | 命令·确认 | 请求停止一次运行；只有运行状态变为 stopped 才确认停止。 | `confirmed` `workspaceId` `runId` `requestId` | — |
| `workspace_runs` | 查询 | 分页读取空间的入口文件运行记录；entryPath 可按完整相对路径筛选，activeOnly 仅返回待执行、准备中和运行中的工作空间运行，不包含尚未创建空间运行的定时任务。 | `workspaceId` | `activeOnly` `entryPath` `page` `size` |
| `workspace_tree` | 查询 | 读取并核对当前工作空间的完整文件树。 | `workspaceId` | — |
| `workspace_update` | 命令·确认 | 未要求改名时保留原名，改名时用简洁中文，尽量不超过10个字。按修订修改工作空间名称、说明及环境绑定。 | `confirmed` `id` `requestId` `revision` `input` | — |
| `workspace_variable_delete` | 命令·确认 | 按变量集合修订删除变量；不修改已发布的代码版本。 | `confirmed` `workspaceId` `id` `requestId` `revision` | — |
| `workspace_variable_input_begin` | 建立变量引用 | 为一次敏感变量写入创建受保护网页和单次引用；先在网页填写，不要把敏感值放入工具参数。 | `workspaceId` `id` `requestId` `revision` `create` `name` | — |
| `workspace_variable_request_get` | 查询 | 按原动作和请求 ID 核对变量写入结果；查无记录不证明未执行。 | `workspaceId` `action` `requestId` | — |
| `workspace_variable_save` | 命令·确认 | 保存空间变量。新增默认敏感，修改默认保留原敏感标记；敏感值通过受保护 inputRef 提供。 | `confirmed` `workspaceId` `id` `requestId` `revision` `create` `name` | `inputRef` `sensitive` `value` `valueAction` |
| `workspace_variables` | 查询 | 读取空间变量名称、敏感标记和集合修订；仅普通变量返回值。 | `workspaceId` | — |
| `workspace_version_file` | 查询 | 读取已发布版本中的 UTF-8 文本文件。 | `workspaceId` `versionId` `path` | — |
| `workspace_version_get` | 查询 | 读取已发布版本及其文件清单。 | `workspaceId` `versionId` | — |
| `workspace_versions` | 查询 | 分页读取已发布的工作空间版本。 | `workspaceId` | `page` `size` |

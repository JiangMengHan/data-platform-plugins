# 旧版报表的数据结构与查询路径

本页和[报表语义](report-semantics.md)已随插件打包，可以在没有任何项目源码和网络文档的环境中使用。它们记述的是分析过的一版旧实现，供定位和解释配置，不保证与实际部署一致；运行时以 MCP 查得的表结构、配置、业务数据、可获得的旧结果及用户确认共同核对。差异无法消除时明确标记，不自行补造。

## 从哪些表开始

用户可能提供旧业务 MySQL 和旧 Doris；旧平台的配置存放在元数据 MySQL，业务数据及配置引用的数据源未必与这两个连接一一对应。先通过 MCP 发现命名空间、表和列，区分配置库与业务库。配置缺失且当前迁移确需时，请用户提供对应的数据库连接、配置导出或历史结果，不要求提供源码。先查列再查询数据；不要对可能包含秘密的表使用 `SELECT *` 或全列预览。

| 对象 | 已分析版本中的线索 | 迁移时核对 |
| --- | --- | --- |
| `fixed_query` | 报表/查询主体。`id`、`name`、目录 `relation`、`kind`（0 普通、1 组合）、`source`、`template`、`forms`、`fields`、`actions`、`config`、`description` 等 | `template` 普通时通常为 MyBatis SQL/XML，组合时为 JSON；按实际值解析其参数、结果和依赖。`open_key` 是秘密，不读取、不复制、不输出。 |
| `report_tree_node` | `id`、`parent_id`、`label`、`description` 组成报表目录 | `fixed_query.relation` 指向直接所属目录的 `id`，逐级按 `parent_id` 还原路径；目录节点与报表使用各自 ID 命名空间，目录本身不是报表访问授权。详见[权限与目录关系](permissions-and-folders.md)。 |
| `report_chart` | `report_id` 指向报表，`config` 是图表配置 | 保留每张图的字段绑定和展示，不把图表当成独立数据查询。 |
| `fixed_query_log` | `relation_id` 指向报表，其他字段保存历史配置快照 | 当前配置优先；历史仅在追查版本、修订和口径变化时使用。 |
| `query_cache` | `id` 对应报表；策略 1 持续时间、2 固定时间、3 日期分片 | 根据实际配置和可用旧结果判断缓存对时点和一致性的影响，不假定缓存一定生效或照搬。 |
| `dimension` | `id`、`project`、`type`、`name`、`content`；与表单及输出字段关联 | 类型 1 为静态选项 JSON，类型 2 为查询动态选项的 SQL；动态维度也需确定数据源、层级和刷新时点。 |
| `project`、`meta_event`、`meta_field`、`meta_field_relation`、`meta_join_relation` | 项目、事件、字段、实际表字段及表间关联元数据 | 解析分析看板或指标时把字段 ID、关联方向、表达式和业务数据对应起来；不能只凭名称判断含义。 |
| `dashboard_space`、`dashboard_folder`、`dashboard` | 旧看板空间、目录和看板；看板配置包含 `config_json` | 看板与固定报表不是同一种配置；按实际范围判断是否需要迁移，旧空间成员权限不能自动等同新平台授权。 |
| `dashboard_component_ui`、`dashboard_component_query` | 前者保存 `dashboard_id`、`query_id`、`type`、`title`、`position`、`ui_config`；后者通过 `query_id` 保存 `query_type`、`use_database`、`query_config` | 用 `query_id` 建立组件到分析配置的关系，分别解析布局、展示、指标、筛选与库表依赖。 |
| `sys_user`、`sys_role`、`sys_user_role`、`sys_permission`、`sys_role_permission`、`sys_role_fixed_query` | 用户、角色、系统权限及单独的报表授权关系 | `sys_role_fixed_query.permission_id` 在该版本指向 `fixed_query.id`，不是 `sys_permission.id`。需要理解访问范围时按[权限与目录关系](permissions-and-folders.md)盘点；不读取密码或开放密钥。 |

已分析版本的旧建表材料与实际使用字段有差异，例如历史 `fixed_query` 可能有 `group`，而上述实现使用 `relation` 且多出 `kind`、`source`、`config`。两者不能自动等同；具体部署还可能有其他差异。用 `connection_columns` 先确认存在的字段，并只在存在时按主键读取必要字段，例如参数化 `WHERE id = ?`；缺失字段不凭版本猜值。对于含模板、配置或维度 SQL 的列，也只在当前迁移需要时读取，并避免在聊天和日志中泄露其中的秘密或个人数据。

## 两条不同的报表查询路径

- 已分析版本的管理端报表查询会读取 `fixed_query.source`，选择动态数据源，按 SQL 模板和传入参数查询；登录上下文可能附带 `__email`、`__name`。模板中没有 `limit` 时，这条路径的实现可能追加 10000 行限制；`all` 参数在该管理查询实现中未用于改变结果。具体部署可能不同，验证时应识别用户真正使用的入口、默认参数和返回是否截断。
- 该版本的开放报表入口执行另一条逻辑，涉及 Doris、组合报表、汇总和缓存；`unit`、`all` 以及表单中的汇总周期可能影响结果。不能把管理入口和开放入口的结果或限制当成完全相同，也不能假定 `source` 一定是所提供的 Doris。
- 旧模板可能使用 MyBatis 动态 SQL、OGNL 或 `${...}` 文本拼接。新接口只支持自身声明的安全子集，需按实际 `data_api` 能力改写并绑定参数，必要的动态标识符使用明确的有限分支；不能直接假设旧模板可运行。
- 旧开放密钥、用户上下文与角色权限属于独立边界，既不是报表 SQL，也不代表新平台已具备等效普通用户授权。迁移时列出差异，不迁移密钥，不在只读验证中调用写动作。

## 依赖图与缺失项

从指定 `fixed_query` 开始追踪目录、表单/字段维度、图表、行为、组合模板内的子报表 ID、`source` 和实际查询的库表；对看板则追踪看板 → UI 组件 → `query_id` → 分析配置 → 元字段和关联 → 业务表。依赖缺失或循环引用时记录并停止对相应部分宣称等价。先提供标题、ID、依赖、配置类型及证据范围的清单，再逐一实现与验证；大批资源按页和依赖分批，避免覆盖已有配置。

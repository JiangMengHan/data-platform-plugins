# 连接发现

## 能取得哪些结构证据

- 查列优先用 `connection_columns`。返回字段 `name`、`type`、`nullable`、`key`、`comment`。单表看 `truncated`，批量逐项看 `metadata.truncated`。未截断也不能证明默认表达式、完整复合索引、生成列、字符集或更新规则。MySQL 兼容元数据路径对类型文本有长度上限，长枚举等需另核实。样本无法证明全量取值。
- `connection_table_ddl` 在 MySQL、MariaDB、ClickHouse 上不可用。Doris 固定 internal 且只返回可安全展示的定义。SQL Server 基础表为合成的部分定义，`complete=false`，不含全部约束、默认值及索引，视图不支持。读取结果时核对 `complete`、`source` 和 `limitations`，不要直接当成完整迁移脚本。
- SQL Server 查结构可用 `sql_console_metadata`，库、Schema 和对象名单独传。接口、表或权限导致信息不足时，写明缺什么、影响哪个判断，先用其他已授权的结构来源核实。不能把隐藏或缺失信息当成不存在。
- 用于导入或写接口时，继续[对照两端与最终投影](../../development-standards/references/table-mapping.md)。只查字段时不必读业务行。

## 发现数据库、表和字段

只在需要发现库表时读取本页。业务SQL与接口配置见接口技能。

1. `connection_types({})` 取得数据库类型/能力；`connection_list` 或 `connection_candidates` 取得稳定 `id`。
2. `connection_get({"id":"<连接ID>"})` 取得配置及版本，不自行读取凭据。
3. 按下面的最小输入依次发现，使用真实返回值替换占位符：

| 工具 | 最小输入 |
| --- | --- |
| connection_namespaces | `{"id":"<连接ID>"}` |
| connection_tables | `{"id":"<连接ID>","object":{"database":"<namespaces[].database>"}}` |
| connection_columns / 支持该引擎时的 connection_table_ddl | `{"id":"<连接ID>","object":{"database":"<数据库>","table":"<tables[].name>"}}` |
| connection_columns_batch | `{"id":"<连接ID>","database":"<数据库>","tables":["<表一>","<表二>"]}`；最多 8 张已知表 |
| connection_preview | `{"id":"<连接ID>","object":{"database":"<数据库>","table":"<表>","limit":20}}` |

单张表用 `connection_columns`；多张已知表优先用 `connection_columns_batch`。批量结果的 `items[].table` 与 `items[].metadata.columns` 对应，每项 `metadata.truncated` 标记字段是否截断。全部成功才返回结果；任一表失败或合计超过 2 MiB 时整体失败，可缩小表范围再查。`consistency=best_effort` 表示各表依次读取，外部表结构可能变化，并非数据库快照；返回的 runtimeGeneration 仅是连接运行代次。两个工具均不读取样本。

`object` 是嵌套对象，不是JSON字符串；不要将database/table放到根级。SQL Server 连接不固定数据库，使用列表返回的模式限定表名；数据库目录受账号的元数据可见性影响，已知库名也可直接作为 `object.database`，实际访问由 SQL Server 鉴权。列库不要求object。

连接列表用根级 `page` / `pageSize`：page从1开始，pageSize默认20、最多100。表定位/筛选使用 `object` 内实际声明的keyword/page等字段。预览表或视图时，`object.table` 传列表中的名称。`object.limit` 为1～100，默认20，是样本行数，不是通用pageSize。看到truncated时如实说明元数据或样本不完整，不分页拼接样本充当完整业务查询。

`connection_group_list({})` 返回 `items`，每组包含 `id`、`name`、`revision` 和 `connectionCount`。`connection_list` 与 `connection_candidates` 可用根级 `groupId` 按分组筛选，或用 `ungrouped:true` 查未分组连接，两者不能同时使用；都不填返回全部。连接结果中的 `groupId`/`groupName` 为空表示未分组，分组只用于组织，不赋予访问权限。

连接池达到上限时，请求可能等待至本次操作超时；stop_unknown 是原生读取停止状态未知，不再占据独立并发名额。按需用 native_read_leases 核对真实租约，不因池等待或 connection_busy 就推断未知租约是原因；不要盲目重放写入或重建连接。

`connection_get` 的 `poolRuntime.pools` 为当前 API 进程的共享池瞬时观测，`waiting` 是跨池等待数。可选 `poolRuntime.worker` 单列任务 Worker 心跳采样，核对 `observedAt`、`open`、`idle`、`inUse`、`waiting`。缺少采样不代表该连接空闲。独立临时连接不计入。`pools` 为空只表示本进程没有可观察的共享池，字段缺失也不能当作零。`purpose` 中的 metadata 表示元数据及短操作，query 表示查询及较长操作，并非严格按业务类型隔离；write 表示写入池并按库汇总，另有 doris 和 other。`open`、`idle` 是连接数，非 Doris 的 `inUse` 是池中使用数；Doris 的 `open` 包含建连和关闭中，`ordinary` 是普通操作占用或建立中，不能当作活跃 SQL 数。非 Doris 的独立工作台会话不计入，Doris 工作台复用共享池时计入。

`waitCount` 和 `waitDurationMillis` 是可观察池生命周期的累计十进制字符串；时长仅包含已结束的等待，池回收可能使累计值减少，进程重启会重置。Doris 的等待事件包括等待额度或 FE 探测，一次请求可能产生多个事件；`waiters` 是当前等待事件数。指标不代表数据库全局连接或实时可达状态。

SQL Server 的视图或计算列可能包含间接执行，单凭本地会话消失无法证明相关工作都已停止；读取停止状态未知时，核对会保留 `stop_unknown`，不能将其当作已停止或自动重放。

MariaDB 读取停止状态未知时，平台无法可靠识别断线后的原实例，自动核对会保留 `stop_unknown`；原租约及凭据保持占用，可能阻止连接改换或删除。不能仅凭会话列表缺失断定已停止，也不自动重放。

固定数据库的 MySQL、MariaDB 或 Doris 连接，原 `connection_namespaces`、`connection_tables`、`connection_columns` 等元数据工具和 `data_api_workbench_query` 等原受控查询限于该库。独立 SQL 工作台的 `sql_console_query_start` 和 `sql_console_execute` 使用数据库账号权限，可选择账号允许的其他库；前者仍只能执行受限只读查询，后者可执行明确授权的写入和 DDL。连接配置不能替代数据库账号的权限隔离。MySQL、MariaDB、ClickHouse 原始 DDL 可能包含外部连接凭据，当前元数据工具不提供；SQL Server 表只返回不包含默认值的结构摘要，视图 DDL 不提供。Doris 元数据工具仅返回能够证明安全的 DDL。查询分析不返回原始 DDL；不得使用工作台绕开凭据保护。

## 未固定库 MySQL 的一次性跨库查询

先核对用户授权中的实际连接、库和表，读取连接启用状态、`runtimeGeneration` 和未固定库配置。当前工具签名含 `readDatabases` 时，可在 `data_api_workbench_query` 顶层列出本次读取范围。以下示例检查两张订单表的合并结构，ID、代次和库表均须按目标替换。

```json
{
  "connectionId": "<已核对的连接 ID>",
  "expectedRuntimeGeneration": 3,
  "database": "orders00",
  "readDatabases": ["orders00", "orders01"],
  "sql": "SELECT id AS source_id FROM orders00.game_order WHERE 1=0 UNION ALL SELECT id AS source_id FROM orders01.game_order WHERE 1=0 LIMIT 0",
  "argumentsJSON": "[]"
}
```

- 当前库 `database` 必须在清单内。未限定库名的表按当前库解析。最多 256 个精确、不重复库名，不能填通配符、系统库或平台元数据库。直接引用的表或视图须在清单范围内，任一对象越界或不可读时整条请求失败。视图内部引用及访问权限由数据库判定。零行结果也检查这些条件。
- 省略或空数组仍限单库。固定库连接不能借此切换或扩大范围。签名缺少字段或越界时，不自动改用更高权限入口。分析、已发布接口、SQL 导出、写入和定时导入均不继承这个清单。网页上的数据接口只读工作台可选择额外的库，独立 SQL 工作台入口不同。
- 周期同步应对照[分库导入](../../apis/references/import-source.md)，通过已发布的 `importDatabases` 和逐项 `sourceDatabase` 选择来源。先比较所有分库的字段、精度与业务键，再按库对账。导入授权和一次性跨库查询授权相互独立。

版本用途：

| 返回字段 | 用于 |
| --- | --- |
| revision | 连接管理变更的并发修订 |
| semanticRevision | 保存接口定义时固定连接语义 |
| runtimeGeneration | 工作台或分析前核对实际运行代次 |

仅采样用户要求的合适表；字段/DDL发现不需要读取记录。对含密码、密钥等字段的表，不为探测工具而输出记录或秘密。

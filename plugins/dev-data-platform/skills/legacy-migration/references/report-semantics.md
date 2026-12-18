# 旧版报表组成与计算语义

以下是已分析版本的行为，不是对其他旧部署或某条具体报表的保证。先读取[旧版结构与查询路径](legacy-source.md)，用 MCP 获取真实配置及数据，再选择对应章节核对。部署、历史配置和使用入口可能不同；未能用实际数据或旧结果证明的部分标记为证据不足。

## 表单与参数

`fixed_query.forms` 通常为数组；每项包含 `type`、`label`、`props`（实际参数名数组）、`need`（必填）、`number`、`dim_id`、`placeholder` 和组件专属 `config`。字段名以数据库中的真实 JSON 为准，接口转换时也可能出现驼峰写法。表单不仅决定外观，也决定传给查询的参数、默认值及类型。

- 常见类型有 `Input`、`NumRange`、`Radio`、`Select`、`DatePick`、`CompositeDate`、`Cascader`、`CompositeSelector`、`Checkbox`、`InputTag`、`UploadImage`。数字输入、序列配置、多选和标签可能改变参数类型；按具体 `config` 和实际使用值判断。
- 数字区间和日期区间可将两个端点写入不同 `props`；`CompositeDate` 将周期、起始、结束分别绑定多个 `props`；级联和复合选择可能映射多级参数。多选或标签可产生数组，不能为空值、字符串、数字和单选值一概视为等价。
- 已分析的表单组件曾为部分日期范围生成“当天及前六天”的默认值，并按日/周/月/年计算范围；可选周期也影响默认单位。其他初始化路径、浏览器保存的历史参数或部署差异可能覆盖或改变这一行为。不能仅凭表结构认定某个报表的实际默认值，须用配置及可用的旧结果核对，尤其要核对时区、周起点和结束边界。
- `dim_id` 引用维度，输出字段可通过 `dimension` 将原值显示成名称。静态维度内容是选项 JSON；动态维度由旧实现中的 SQL 查询产生，可能含 `label`、`value`、`parent`，再转换为树形 `children`，并受缓存影响。通过业务库与实际配置识别来源、层级和映射；动态数据不能机械固定为一次样本，也不直接执行未经检查的旧 SQL。

例如，下列仅为解释结构的示意，值不是任何实际报表的事实：

```json
[
  {"type":"CompositeDate","label":"时间","props":["unit","from_date","end_date"],"need":true,"config":{"periods":["day","week"]}},
  {"type":"Select","label":"区服","props":["server_id"],"dim_id":12,"config":{"multiple":true}}
]
```

## 字段、展示、合计和图表

- `fields` 的 `prop` 是响应字段，`label` 是标题，`summary` 可为 `sum`、`avg`、`ltv`，还可能有 `dimension`、`prefix`、`suffix`、`component`。实际查询结果中未声明的其他字段也可能由旧界面追加展示；以真实结果及展示需求核对，不能只迁移声明字段。
- 已分析版本中，首列含“合计”的结果行被抽出，优先用第一条合计行作为表尾。没有此类行时才根据字段配置及过滤后的前端数据计算：`sum` 求和，`avg` 对可转换的数值求平均并显示两位小数，`ltv` 字段本身求和；存在 `ltv` 字段时，未配置合计类型的其他列可用该字段加权计算并显示四位小数。空值、非数字和转换表格影响结果，加权还要求有效值数量匹配。`config.summary` 控制合计查询按钮，但管理入口的 `all` 在该版本中未改变查询，不要仅由按钮推定后端合计生效。
- `config.convert` 和 `config.convertConfig` 可触发行列转换；检查 `columnFields`、`valueField` 及其他行标识相关配置。已分析实现把组合列名用 `__` 拼接，同一行/列的重复单元格由后续值覆盖；输出的列可能随数据变化。分别对照转换前、转换后、合计和导出，不能把它视为普通固定列清单。
- 图表从 `report_chart.config` 读取，常见 `chartType` 为 `line`、`bar`、`mixed`、`pie`、`scatter`、`radar`、`funnel`；按图表类型核对 `xField`、`yFields`、`groupField`、`nameField`、`valueField`、`categoryField`、`sizeField`、`seriesConfig`、`radarIndicator`、`radarName`、`sortType` 等实际存在的字段。旧版本折线图按 X 值和可选分组构造序列，同键重复值后者覆盖；不同图表、新平台图表可能使用不同聚合。核对重复键、排序、空值、图例和格式，不能因图形类型相同就视为等价。
- 旧界面还可能在客户端筛选、排序、分页和导出；先确定这些动作相对于查询、合计、转换和图表的顺序。SQL 返回行数与界面可见结果并不一定相同。

## 行操作

`actions` 中的 `view` 可包含多个 `views`，每项有独立 `id`、`template`、`title`、`type`、`fields`；触发时可从当前结果行取参数。`create`、`edit`、`delete` 的 `change` 可含 `id`、`template`、`forms`；状态操作的 `status` 可含 `id`、`template`、`prop`、`map`。不同版本或配置可能缺项。逐项识别依赖、参数与副作用；只读迁移验证不能执行写动作。固定报表不自动提供这些动作，应按新平台实际面板/接口能力和当前任务授权单独规划，无法等价时列明。

## 组合报表

已分析版本 `kind=1` 的 `template` 为组合 JSON，包含 `joinKeys`、`blocks` 和可选 `virtualColumns`。每个 block 的 `id` 引用子报表、`alias` 是前缀、`keep` 指定保留字段，`joinOn` 的键为公共键、值为子结果字段；`paramMap` 的键是子参数、值是父参数，未配置映射时不会自动传递全部参数。递归追踪依赖和实际入口，避免循环。示意：

```json
{
  "joinKeys":["day"],
  "blocks":[
    {"id":"101","alias":"orders","keep":["amount"],"joinOn":{"day":"order_date"},"paramMap":{"start":"from_date"}},
    {"id":"102","alias":"users","keep":["count"],"joinOn":{"day":"active_date"},"paramMap":{"start":"from_date"}}
  ],
  "virtualColumns":[{"prop":"amount_per_user","expr":"div0(orders_amount, users_count)"}]
}
```

该示意中公共键为 `day`，输出列包括 `orders_amount`、`users_count` 和虚拟列；子参数 `start` 取父参数 `from_date`，具体旧模板以实际配置为准。

已分析版本的普通组合结果按 block 顺序进行全外合并，保留两边独有键；相同键的右侧有多行时，匹配的左行取右侧最后一行，而未匹配的右侧重复行可保留。空键可互相匹配；日期类型会转为日期，其他值先尝试解析日期再按去空白字符串比较，日期时区可能影响键。输出投影包括公共键、各 block 明确 `keep` 的 `alias_字段` 和虚拟列；即使中间处理在 `keep` 为空时保留了字段，最终投影也不会自动展示所有字段。默认按首个公共键倒序，模板内的 `filters`、`orderBy`、`joinType` 和 `expose` 在这一实现中没有实际改变上述投影或连接。汇总分支按每个 block 的首行合并并把主键写成“合计”；是否进入该分支取决于查询入口和参数。

虚拟列是表达式而非 SQL 字段：例如 `percent(a)` 乘 100，`percent(a,b)` 在非空且除数非零时先除并按 6 位小数 HALF_UP 再乘 100；`div0(a,b)` 非空且除数非零时按 6 位小数 HALF_UP 相除，否则返回空；`round` 默认 2 位、HALF_UP。新平台函数需通过 `data_api_expression_functions` 等实际能力核对，即使函数同名也要验证空值、类型、精度及异常。全外合并、重复键及空键语义不能简单改成 LEFT JOIN；只能使用验证过等价的实现，否则报告差异。

已分析版本还支持 `abs/add/sub/mul`，`concat/len/upper/lower/trim/substr/like/ilike`，`isnull/coalesce/nvl/nullif`，`today/datefmt`，`greatest/least/max/min`，`gt/gte/lt/lte/eq/neq/and/or/not`，`if/ifzero/case_when/between/in/notin`，以及部分比较和逻辑运算符、嵌套函数、`alias.field` 字段引用。这不是通用 SQL 表达式。可能改变结果的细节包括：数字转换遇空字符串或不可解析文本会变成 0，真正的 null 保持 null；`concat` 将 null 当空串，`len(null)` 为 0；`substr` 起点从 1 计；`coalesce` 还跳过空串和忽略大小写的字符串 `null`，而 `nvl` 不跳过字符串 `null`；`today` 使用旧服务所在时区。宽松相等会比较数值形式，两边 null 可相等；大小比较中 null 小于非 null，而 `between` 为闭区间。这些细节与 SQL 的三值逻辑不同。`ifzero` 选中的分支在该实现中按字面量或字段解析，不能假设嵌套函数会执行。按实际表达式逐项对照这些规则，而不是简单替换同名函数。

## 分析看板和指标

旧看板组件的 `query_config` 是分析配置，并非固定报表 SQL。已分析版本的组件查询读取 `query_type`、`use_database` 与配置，运行时传入的 `unit`、`from_date`、`end_date` 可覆盖配置中的对应值，再根据项目元字段和关联生成查询。可识别的类型有 `EVENT`、`FUNNEL`、`RETENTION`、`DISTRIBUTION`、`LTV`、`PROPERTY`；枚举或配置里出现其他名称不证明该版本能运行。实际部署可能不同。

- `EVENT`：读取 `measures` 的表达式与各自筛选，结合全局 `filter`、`groups`、`unit` 和时间，分别计算后按时间/分组组合；结果常以 `dt`、`g0...`、`index0...` 表示。
- `FUNNEL`：读取 `steps`、`type`、`mode`、窗口 `size`（秒）、分组、筛选和时间；旧实现使用 `window_funnel`，按第一步周期、主体、分组及可选关联字段统计各步去重主体数。步骤的事件、条件和窗口不可忽略。
- `RETENTION`：读取初始及回访事件、主体、周期、窗口、分组、筛选和 `mode`；旧实现以主体及分组关联两次行为，输出初始数 `cnt` 和各窗口 `rN`。该版本执行分支有 `SPECIFIC`、`CONTINUOUS`、`CHURN`；配置注释中出现的其他模式不能据此假定可用。日、周、月的周期差计算不同。
- `DISTRIBUTION`：按周期和主体对指标表达式聚合，再按 `range` 统计去重主体数；首档为小于首边界，中间档为左闭右开，末档为大于等于末边界，输出 `cnt` 和各档字段。不能将边界调整为闭区间而不核对。
- `LTV`：读取 `initAction`、`revenueAction`、主体、窗口、分组与筛选；该实现按初始日期及后续收入日期关联，结果含 `user_cnt`、`pay_user_cnt`、日期差 `diffs` 和金额数组 `measures`。要结合实际组件配置及展示计算确认最终指标，不能仅根据名称推定 ARPU、累计营收或币种口径。
- `PROPERTY`：读取主体、`expression`、分组和筛选；该版本按账号选择 `dim_user`、按角色选择 `dim_role`，结果常含聚合 `agg`。其他环境需确认对应表和定义。

这些分析使用的字段和关联通过 `meta_field`、`meta_field_relation`、`meta_join_relation` 解释。共同的时间过滤在已分析实现中使用 `event_time BETWEEN 起始 AND 结束`，仅在两个端点均存在时添加；分组周期可按分钟、小时、日、周、月、年截断，未指定周期时使用“全部”。部分分析的整数主体映射实际是 1→角色、2→账号，旧配置注释可能相反；以已分析的执行规则为线索，再以实际数据或旧结果核实，不跨分析类型泛化。表达式、筛选操作符、关联方向、同一主体多次事件、时间边界和实际旧版本差异都影响结果。若仅凭数据库和现有资料无法还原某个生成器分支或展示公式，应请用户提供相应业务口径、旧结果或必要配置，并明确该部分暂未验证；不要要求源码或编造结果。

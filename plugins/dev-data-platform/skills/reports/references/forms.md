# 表单组件选择与配置

本文件描述固定报表实际支持的 11 种 `controlType`。每项位于 `formConfig`，格式为 `{"name":"显示名","controlType":"类型","bindFields":["参数名"],"required":false,"placeholder":"提示","typeConfig":{...}}`。`bindFields` 直接引用主查询接口的字段名，报表不支持参数映射；`parameters` 保存对应的类型及默认值元数据。顺序对范围和多层控件有意义；每个字段最多绑定一个表单项，接口必填字段必须被表单覆盖。类型、数组形态不匹配时不能发布。

优先根据业务含义选择：自由文本用 INPUT；多个手工值用 MULTI_INPUT；单个数值或连续整数序列用 NUMBER_INPUT；起止数值用 NUMBER_RANGE；有限选项按单选/多选和层级分别用 SELECT、RADIO、CHECKBOX、CASCADER、COMPOSITE_SELECTOR；时间点或固定粒度范围用 DATE，需要切换统计周期及范围时用 COMPOSITE_DATE。

以下示例展示的是单个 `formConfig` 对象，字段名必须替换为实际报表参数；`STRING[]` 等表示 `fieldType` 加 `array:true`，不是字面上的类型名。

## 1. INPUT：单个自由文本

适用订单号、账号名、关键词、精确编码等。绑定一个 `STRING` 标量。支持 `minLength`、`maxLength`，按字符数校验；可通过公共 `placeholder` 指导输入。

```json
{"name":"订单号","controlType":"INPUT","bindFields":["order_id"],"typeConfig":{"minLength":2,"maxLength":64}}
```

## 2. MULTI_INPUT：多个手工输入值

适用一组账号 ID、渠道编码或标签。绑定一个 `STRING[]`；`number:true` 时绑定 `NUMBER[]`，保持数值精确文本。每项去除首尾空白并丢弃空标签。支持 `minLength`/`maxLength`、`minTagCount`/`maxTagCount`、`trigger`（`Enter` 或 `Space`）、`tagType`（`primary/success/info/warning/danger`）、`tagEffect`（`dark/light/plain`）、`saveOnBlur`、`clearable`、`disabled`。数量最多 10,000 且受请求大小限制；禁用控件不豁免服务端必填规则。`minTagCount` 大于 0 时空列表也不满足数量限制，即使 `required:false`；接口当前默认值满足要求时留空可使用默认值。

```json
{"name":"用户 ID","controlType":"MULTI_INPUT","bindFields":["user_ids"],"typeConfig":{"number":true,"maxTagCount":100,"trigger":"Enter","saveOnBlur":true}}
```

## 3. NUMBER_INPUT：单数值或整数序列

适用单个数量、金额门槛、等级；普通模式绑定一个 `NUMBER` 标量。`min`、`max`、`step`、`endpoint` 是 JSON 数字，`precision` 是允许的小数位，未设置时默认为 0；最小值不能大于最大值，步长须为正数。当前运行时校验上下界和精度，`step` 不构成服务端整步校验；需要严格步长时应在接口契约中另行处理。

`sequence:true` 时绑定一个 `NUMBER[]`：界面输入整数，结合 `endpoint`（默认 1）生成包含两端、连续递增的闭区间，最多 10,000 项且受请求大小限制。MCP 直接查询应传生成后的数组，例如 `[1,2,3]`，不能只传起始数字。

```json
{"name":"等级","controlType":"NUMBER_INPUT","bindFields":["levels"],"typeConfig":{"sequence":true,"endpoint":1,"min":1,"max":100}}
```

## 4. NUMBER_RANGE：数值起止范围

适用金额区间、等级区间等。绑定两个有序 `NUMBER` 标量（开始、结束），或一个 `NUMBER[]`（`[开始,结束]`）；不能超过两项。支持 `min`、`max`、`precision`、`step`；服务端检查精确数值、边界和开始不大于结束。必填范围需要两端完整；`step` 的限制同 NUMBER_INPUT。

```json
{"name":"金额范围","controlType":"NUMBER_RANGE","bindFields":["amount_min","amount_max"],"typeConfig":{"min":0,"precision":2}}
```

## 5. SELECT：下拉单选或多选

适用状态、渠道、地区等有限选项，选项较多时适合搜索。`multiple:false` 绑定一个标量，`multiple:true` 绑定一个数组；类型须与选项值一致。选项来源可用 `CUSTOM` 或 `DATA_API`，具体结构见下文。

```json
{"name":"状态","controlType":"SELECT","bindFields":["status"],"typeConfig":{"sourceType":"CUSTOM","options":[{"label":"成功","value":"success"},{"label":"失败","value":"failed"}]}}
```

## 6. RADIO：少量互斥选项

适用状态、是否启用等需要直接展示所有选项的单选条件。绑定一个标量；`allowDeselect:true` 允许再次点击当前选项清空。不能多选；选项来源同 SELECT。

```json
{"name":"是否启用","controlType":"RADIO","bindFields":["enabled"],"typeConfig":{"sourceType":"CUSTOM","allowDeselect":true,"options":[{"label":"是","value":true},{"label":"否","value":false}]}}
```

## 7. CHECKBOX：少量多选项

适用需要同时选择多个渠道、标签或状态，且希望全部选项直接可见的场景。绑定一个数组字段，例如 `STRING[]` 或 `BOOLEAN[]`；与 SELECT 多选相比，适合选项数量较少。选项来源同 SELECT。

```json
{"name":"渠道","controlType":"CHECKBOX","bindFields":["channels"],"typeConfig":{"sourceType":"CUSTOM","options":[{"label":"网页","value":"web"},{"label":"应用","value":"app"}]}}
```

## 8. CASCADER：树形路径选择

适用国家/省/市、组织层级、商品分类。选项必须是可含 `children` 的树；`strict:true` 允许选择非叶子节点。

- `hierarchical:true`：按路径顺序绑定多个标量字段，不能同时 `multiple:true`；例如分别提交国家、省、市。标记为必填时所有绑定字段都须填写，因此只选择非叶节点可能不满足必填校验。
- `hierarchical:false`：只绑定一个字段，单选提交所选末级值；`multiple:true` 时该字段须为数组，提交多个末级值。可选值在整棵树中必须唯一；`strict:true` 时包含可选的非叶节点。动态来源有重复值时界面提示加载失败。

```json
{"name":"地区","controlType":"CASCADER","bindFields":["country","province"],"typeConfig":{"sourceType":"CUSTOM","hierarchical":true,"strict":true,"options":[{"label":"中国","value":"CN","children":[{"label":"浙江","value":"ZJ"}]}]}}
```

## 9. COMPOSITE_SELECTOR：多个逐级联动下拉

适用将多级筛选平铺展示，例如业务线 → 产品 → 服务器。按顺序绑定 2～10 个标量参数；`levels` 默认 2，须等于 `bindFields` 数量，`maxLevels` 不小于 `levels` 且不大于 10。改变上级会清除失效的下级，不能跳过中间层。数据源为一次加载的树，不支持把上级选择作为参数触发远程级联。

```json
{"name":"产品与区服","controlType":"COMPOSITE_SELECTOR","bindFields":["product","server"],"typeConfig":{"sourceType":"CUSTOM","levels":2,"maxLevels":2,"options":[{"label":"产品 A","value":"A","children":[{"label":"一区","value":"1"}]}]}}
```

## 10. DATE：日期、时间点或固定粒度范围

适用单日、多日、日期时间、周/月/年，及其固定粒度范围。`pickerType` 默认 `date`：

| 类型 | 绑定 |
| --- | --- |
| `date`、`week`、`month`、`year` | 一个 `DATE` 或 `STRING` 标量；`week` 是一个所选日期值，不自动提交两个端点。 |
| `datetime` | 一个 `DATETIME` 或 `STRING` 标量。 |
| `dates`、`months`、`years` | 一个 `DATE[]` 或 `STRING[]`。 |
| `daterange`、`monthrange`、`yearrange` | 两个有序 `DATE`/`STRING` 标量，或一个对应数组。 |
| `datetimerange` | 两个有序 `DATETIME`/`STRING` 标量，或一个对应数组。 |

日期时间输出 `YYYY-MM-DD HH:mm:ss`，其他类型输出 `YYYY-MM-DD`；月/年范围转换为首日与末日。可选范围可以两端都留空，一旦填写须两端完整。范围可配置 `maxRangeValue`：月范围按月、年范围按年，其他范围按日。`minTime`、`maxTime` 可使用 `{"mode":"FIXED","fixedValue":"2026-01-01"}`，或 `{"mode":"RELATIVE","direction":"PAST","amount":30,"unit":"DAY"}`；方向为 `PAST/FUTURE`。日期时间允许 `MINUTE/HOUR/DAY/MONTH/YEAR`，普通日期允许 `DAY/MONTH/YEAR`，月类型允许 `MONTH/YEAR`，年类型仅 `YEAR`。相对时间按报表业务时区计算。

```json
{"name":"日期范围","controlType":"DATE","bindFields":["start_day","end_day"],"required":true,"typeConfig":{"pickerType":"daterange","maxRangeValue":31,"minTime":{"mode":"RELATIVE","direction":"PAST","amount":1,"unit":"YEAR"}}}
```

## 11. COMPOSITE_DATE：统计周期加时间范围

适用同一报表切换小时、日、周、月、年聚合。依次绑定 3 个标量：`STRING` 周期、开始、结束。`periodUnits` 可选 `ALL/HOUR/DAY/WEEK/MONTH/YEAR`，默认 `["DAY"]`；第一个选项是界面默认周期。选择 `HOUR` 时两端应为 `DATETIME`，其他周期为 `DATE`；若同时提供小时和日/月等周期，两端用 `STRING` 才能兼容两种格式。必填控件的 `ALL` 仍需要起止范围；可选控件允许只有周期或全部留空，填写日期时须两端完整。

`strictMode:true` 禁止结束日期晚于当前业务日；`maxRangeDays` 限制跨度天数；`startDate` 限制最早开始日。周须从周一到周日，月须从月初到月末，年须从年初到年末；界面负责归一化，MCP 直接查询也须传归一后的值。切换周期会清空原范围。

```json
{"name":"统计周期","controlType":"COMPOSITE_DATE","bindFields":["period","start_time","end_time"],"required":true,"typeConfig":{"periodUnits":["DAY","WEEK","MONTH"],"maxRangeDays":93,"strictMode":true,"startDate":"2026-01-01"}}
```

## 选项来源

`CUSTOM` 为默认值：`options` 是 `[{"label":"显示名","value":"值"}]`，级联项可带 `children`；每层相同值不能重复，总数最多 10,000、深度最多 10。运行时会校验所选值及级联路径属于固定选项。值必须与对应参数类型兼容，不支持对象或数组值。布尔参数可使用布尔值，常见的 `true/false`、`1/0`、`yes/no`、`是/否` 也可归一化。

`DATA_API`：`typeConfig` 仅填 `sourceType:"DATA_API"` 和 `sourceBindingKey`（以及该控件允许的其他属性），不要再填 `options`。对应 `bindings` 中须有同名、启用的 `OPTION` 绑定，接口无缺省值的必填参数会导致发布失败。接口可为当前已发布查询接口或 FIXED_DATA；常见结果数组可位于根或 `rows/list/items/data`，名称字段可为 `label/name/text/title`、值字段可为 `value/id/key/code`，树形子项用 `children`。选项接口也自动跟随其当前发布版本，不支持远程参数联动。主查询不会重新请求动态选项并将其作为值白名单；选项也不构成授权边界。

```json
{"name":"地区","controlType":"SELECT","bindFields":["region"],"typeConfig":{"sourceType":"DATA_API","sourceBindingKey":"region_options"}}
```

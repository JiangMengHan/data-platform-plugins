# 固定报表定义与展示

## 构造前核对

主查询含 [前置取参](../../apis/references/pre-query.md) 时，按主接口当前发布版 `parameters` 建表单。例如地区直接传入、日期供 MySQL 前置筛选、用户 ID 数组由前置生成，表单只绑定地区和日期。无需额外绑定前置接口，不得把发布版 `mainParameters` 中的内部数组作为隐藏表单字段。前置参数若是无默认值的必填项，该接口不适用于要求空参可调用的选项源。

调用 `data_api_list`/`data_api_get` 定位主接口并确认启用、已发布、类型为 `SQL_QUERY/JOIN_QUERY/UNION_QUERY`；调用 `data_api_published_get` 读取**当前发布定义**中的 `parameters` 和 `responseFields`。`queryEnabled:false` 只表示 SQL 数据库阶段关闭；若已发布查询接口通过脚本产出数据，仍可作为主源。不要读取草稿后假定其代表当前发布契约。

`definitionJSON` 是完整 JSON 对象的文本，保存上限 1 MiB。使用 `schemaVersion:3`、`calendarZone`、`parameters`、`bindings`、`formConfig`、`tableConfig` 和 `chartConfig`；不要插入 `mappings`、行为配置或自定义 HTML。缺省时区为 `Asia/Shanghai`，日期和相对边界按它计算。最多 128 个参数及表单项、1～64 个绑定、200 个表格模板列、32 个图表。

下面是结构示例；`<主查询接口ID>` 和 `<选项接口ID>` 必须替换为从平台读取的实际 ID，字段名/类型也须按真实接口契约调整，不能直接假定示例业务口径：

```json
{
  "schemaVersion": 3,
  "calendarZone": "Asia/Shanghai",
  "parameters": [
    {"property":"start_day","name":"开始日期","fieldType":"DATE","array":false,"required":true},
    {"property":"end_day","name":"结束日期","fieldType":"DATE","array":false,"required":true},
    {"property":"region","name":"地区","fieldType":"STRING","array":false,"required":false}
  ],
  "bindings": [
    {"key":"main","kind":"QUERY","apiId":"<主查询接口ID>"},
    {"key":"regions","kind":"OPTION","apiId":"<选项接口ID>"}
  ],
  "formConfig": [
    {"name":"日期","controlType":"DATE","bindFields":["start_day","end_day"],"required":true,"typeConfig":{"pickerType":"daterange","maxRangeValue":31}},
    {"name":"地区","controlType":"SELECT","bindFields":["region"],"typeConfig":{"sourceType":"DATA_API","sourceBindingKey":"regions"}}
  ],
  "tableConfig": [
    {"property":"day","name":"日期","renderType":"TEXT","sortable":true},
    {"property":"amount","name":"金额","renderType":"TEXT","suffix":"元","sortable":true}
  ],
  "chartConfig":{"version":1,"charts":[{"id":"amount_trend","name":"金额趋势","chartType":"line","xField":"day","yFields":["amount"]}]}
}
```

`parameters` 保存表单字段的类型及默认值元数据，每项使用与主接口相同的 `property`、`name`、`fieldType`、`array`、`required` 和可选 `default`。实际查询以本次准入接口发布版本的必填和默认值为准，留空不会固定旧默认值。`bindings` 恰有一个 `kind:"QUERY"` 主绑定，可有多个 `kind:"OPTION"` 选项绑定；`key` 在报表内唯一。`apiId` 是稳定接口资源 ID，绑定中不能出现 `versionId` 或 `mappings`。

例如，主接口的 `startDate` 必填且没有默认值时，仅在报表定义的 `parameters` 中写入日期 `default` 不会为运行时补上默认值；预览和正式查询仍需显式提供日期。若用户需要默认日期，须先在用户授权范围内评估并配置主接口的发布契约，然后重新核对报表运行时 schema 与查询；不要把该现象直接判断为数据库或报表故障，也不要擅自重发或改动已有接口。

表单 `bindFields` 直接使用主接口字段名，必填字段要有控件，不要一个字段绑定多个控件；控件细节和类型见 [forms.md](forms.md)。旧版非同名、固定值或隐藏参数的历史定义不能继续直接运行或发布：保留原快照，核对影响并保存新的直接字段配置。用户未提供或无权查看业务规则时不要猜测默认值。更换接口前核对受影响的表单、选项、列及图表；保留已有设置，明确说明不兼容项并修复，不静默丢弃。

## 表格

`tableConfig` 每项为 `{"property":"字段","name":"显示名称","renderType":"TEXT","sortable":true}`，可选 `prefix`、`suffix`。字段来自当前发布的主接口 `responseFields`，不凭结果样本虚构字段；`renderType` 为 `TEXT/TAG/LINK/IMAGE`。动态列模板需与接口的 `dynamicColumn:true` 对应，并在报表列设置 `dynamicGroup:true`；普通列为 false 或省略。运行结果按 FINAL 列中的 `dynamicGroup` 展开。

查询返回接口完整 FINAL；表格本地过滤、排序、分页不改变完整结果及接口 `summary`。界面 Excel 使用本次完整结果、不重新查询；`report_export` 本身仅登记审计意图，不生成或交付 Excel 文件。报表表格和导出保留精确文本；链接和图片只允许安全 URL。

## 图表

`chartConfig` 形如 `{"version":1,"charts":[...]}`。每个图表有唯一 `id`、`name`、`chartType`；只能引用主接口声明的非动态字段，数值字段必须是非数组 `NUMBER`。

| `chartType` | 用途 | 必要字段 |
| --- | --- | --- |
| `line` | 观察时间或类别趋势 | `xField`、非空 `yFields`；可选 `groupField` |
| `bar` | 对比类别或分组 | `xField`、非空 `yFields`；可选 `groupField` |
| `mixed` | 同图比较折线和柱状、左右轴 | `xField`、非空 `seriesConfig`；系列项为 `{"field":"指标","type":"line或bar","yAxisIndex":0}`，轴可为 0/1；可选 `groupField` |
| `pie` | 比较非负类别占比 | `nameField`、`valueField` |
| `funnel` | 查看非负阶段数量 | `nameField`、`valueField`；`sortType` 可选 `ascending/descending/none` |
| `scatter` | 看两个数值的分布及相关性 | 数值 `xField`、`yField`；可选数值 `sizeField` 与 `categoryField` |
| `radar` | 对比不同组的多指标 | `radarName`、非空 `radarIndicator` |

折线、柱状、混合图按 X/组汇总；饼图与漏斗同名项求和。图表使用浮点近似：超出安全范围或不受支持的数据会报局部错误，不能声称图形保留任意精度；表格中的原始值不受图表影响。

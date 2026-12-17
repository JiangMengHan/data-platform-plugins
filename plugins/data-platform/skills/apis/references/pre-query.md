# 前置查询取参

先用 `data_api_types` 看主接口类型的 `preQuerySupported`。五种类型保留原用途，每个版本最多配置一个 `preQuery`。前置必须是启用的普通数据库 SQL_QUERY 的固定发布版，排除纯脚本、有前置的版本及当前接口。先读取 `data_api_get`、`data_api_published_get` 核对发布版、参数和稳定字段。不要自动换到最新版。

## 保存与映射

在主接口正常的 definitionJSON 中追加以下字段，使用真实 ID。例中主逻辑已有 day 和 NUMBER 数组 userIds 两个参数，前置接受 mobile、status，返回 NUMBER 的 userId。

```json
{
  "preQuery": {
    "apiId": "<前置接口ID>",
    "versionId": "<前置发布版本ID>",
    "requestMappings": {"mobile":"phone"},
    "staticParams": {"status":1},
    "resultMappings": {"userIds":{"sourceField":"userId","mode":"DISTINCT_LIST"}}
  }
}
```

- 保存版 parameters 只写主逻辑原参数（day、userIds）。服务端删去内部供值的 userIds，再加入前置所需的 phone。主接口对外只传 day、phone。前置入参默认同名自动加入，requestMappings 的键为前置参数，值为外部别名。同名共享须显式映射、类型、数组和默认值兼容。固定值不对外暴露。不得用外部参数覆盖内部目标。
- resultMappings 的键为主参数。SINGLE 要求唯一行，LIST 保留顺序和重复，DISTINCT_LIST 去重并保留首次出现顺序。源字段取完整 FINAL 中稳定的同类型标量列，忽略空值，保留 0 和 false。固定数据不配结果映射，只在前置有记录时返回原 JSON。其他类型须配置结果映射。
- 使用 data_api_create 或 data_api_version_save，系统自动记录 PRE_QUERY 引用。按 data_api_version_get 的 externalParametersJSON 核对合并参数。若缺失，检查前置版本及字段映射，不直接使用主逻辑参数调用。发布版 parameters 为对外参数，mainParameters 是主逻辑执行声明。修改时从保存版开始，不把编译产物当成草稿。
- 查询型主接口用 data_api_saved_query 测试查询，再用 report_api_impact 检查原有报表、调用方和任务。按既有确认发布与启用。data_api_query_checked 固定主版本，结果只含主接口 FINAL。静态调试不隐式执行前置。报表、面板和任务均使用合并后的参数。
- 无匹配时查询返回空表、固定数据条件不满足、写入不发送、导入只跳过该来源。字段错误、超时、超限均失败。单值返回多行时请收紧条件或改成数组。数据库和模板均有限额，导入 SQL 最多 256 个绑定，不能擅自截断或拆批。
- SQL_EXECUTE 的目标行由执行时的前置结果决定。事先核对发起者、版本、输入、预期写入范围及变化风险。不能从一次历史预览断言当前目标集合。无法确认范围时不要执行。仍用原确认、attemptId、审计和核对协议。原结果未知不重查后重放。
- DATA_IMPORT 仅对主 SQL_QUERY 按原规则开放原始行。前置提供 FINAL 参数，无需开放其原始行。主体执行时的查询跳过结果加工，核对实际来源列、分库和目标。data_import_pre_query_empty 表示未打开该来源，不代表其他步骤未生效。

## 跨库示例

MySQL 按日期查一组用户，Doris 按用户和地区查明细。前置和主接口各自只访问自己的库，使用各自的连接和版本。下列是两个保存定义的关键片段，另补各自已核对的连接、语义修订、库名和响应字段。示例不直接提交。

**MySQL 前置的定义片段**

```json
{
  "parameters":[{"property":"cohort","fieldType":"STRING","required":true}],
  "sql":"<select>SELECT user_id AS id FROM user_cohort WHERE event_day = #{cohort}</select>",
  "responseFields":[{"property":"id","fieldType":"NUMBER"}]
}
```

**Doris 主查询的定义片段**

```json
{
  "parameters":[
    {"property":"region","fieldType":"STRING","required":true},
    {"property":"ids","fieldType":"NUMBER","array":true,"required":true}
  ],
  "preQuery":{
    "apiId":"<MySQL 接口 ID>",
    "versionId":"<MySQL 接口发布版本 ID>",
    "requestMappings":{"cohort":"day"},
    "resultMappings":{"ids":{"sourceField":"id","mode":"DISTINCT_LIST"}}
  },
  "sql":"<select>SELECT user_id,amount FROM orders WHERE region = #{region} AND user_id IN <foreach collection=\"ids\" item=\"v\" open=\"(\" close=\")\" separator=\",\">#{v}</foreach></select>"
}
```

这里的 `paramsJSON` 内容为 `{"region":"east","day":"2024-02-29"}`。日期只传给前置，地区只传给主查询。前置返回多行时一次绑定整列，不逐行调用主接口。按渲染后的总绑定数核对预算，普通查询及导入最多 256 个绑定，本例地区占 1 个，最多再绑定 255 个去重 ID。其他限制可能更早生效。规模更大时评估先同步到同一库。

| 使用入口 | 应核对的内容 |
| --- | --- |
| 保存或更新 | 从保存版开始编辑。保留前置 ID 与发布版本，改变或清除绑定时同步处理 `references` 中的 `PRE_QUERY`。前置另行发布不会自动刷新主接口绑定，停用后会阻止主接口调用。 |
| 查询验证 | 查询型主接口用 `data_api_saved_query`、`data_api_query_checked`。前置可能需要真实读库，主接口不使用 `data_api_saved_sql_debug`、`data_api_saved_sql_analysis` 或 `data_api_sql_analysis`。 |
| 报表 | 绑定主接口 ID，表单只使用 `region`、`day`。核对报表版本以及主接口当前发布定义。报表显示主接口 FINAL，包括字典和其他加工。 |
| 定时导入 | 主接口须单独授权原始行导入。取 `scheduled_task_source_contract` 返回的 `parametersJSON` 配置两个外部参数。前置属于接口内部，不能在 `steps` 中另列一步。Worker 在执行时查询前置，以主 SQL 原始列写入。 |
| 核对空结果 | 前置无匹配时，`steps[].errorCode` 为 `data_import_pre_query_empty`，该来源未读取。前置有值而主查询返回 0 行时，按实际读取完成、行数和批次证据核对。 |

## 选择取值方式

- 每个结果映射的源字段须为静态声明、非数组、非 OBJECT 的同类型列。多行即使相同也不符合 SINGLE。LIST 和 DISTINCT_LIST 忽略 NULL 和空白，保留输入顺序。多个数组分别过滤或去重后不能假设行位置一一对应。
- 任何一个映射没有有效值，都会阻止执行主逻辑，不会改用主参数默认值。缺列、类型不符、多行单值、超限或超时均按失败处理。普通查询允许按配置命中 RAW 缓存；写入或导入取参不读取跨请求缓存。跨连接不保证同一事务快照。

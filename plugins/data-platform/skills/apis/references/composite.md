# JOIN与UNION

组合接口可配置一个 [preQuery](pre-query.md)。先把前置返回列映射到组合接口自己的参数，再用各 source 的 requestMappings 传给相应来源。前置不计入参与合并的来源，也不自动参与 JOIN 或 UNION。来源本身带前置时按其固定发布版的对外参数映射。

组合定义不是SQL JOIN字符串，来源为2～32个SQL_QUERY的固定**发布版本**，先确认来源各自可查询。顶层包含parameters、sources、join或union，可含responseFields及结果处理字段。不要同时提交join/union。

每个source为`{"alias":"left","apiId":"<API ID>","versionId":"<Publication ID>","requestMappings":{},"staticParams":{}}`。requestMappings以来源参数为键、当前接口参数property为值；staticParams以来源参数为键、固定JSON值为值。不能同时映射同一目标。

JOIN_QUERY示例（假设两个来源都有NUMBER字段id）：
```json
{
  "parameters":[],
  "sources":[{"alias":"a","apiId":"<API A>","versionId":"<Publication A>"},{"alias":"b","apiId":"<API B>","versionId":"<Publication B>"}],
  "join":{"primary":"a","steps":[{"type":"INNER","rightAlias":"b","conditions":[{"leftAlias":"a","leftField":"id","rightField":"id"}]}],"fields":[{"column":{"property":"id","fieldType":"NUMBER"},"sourceType":"SOURCE_FIELD","sourceAlias":"a","sourceField":"id"}]}
}
```
步骤type为INNER/LEFT/RIGHT，依次引入rightAlias；字段用column描述输出及SOURCE_FIELD定位来源，或VIRTUAL及expression创建表达式字段。表达式先经data_api_expression_check校验，不执行JavaScript。

UNION_QUERY对应union定义：
```json
{"mode":"ALL","fields":[{"property":"id","fieldType":"NUMBER"}],"sources":[{"alias":"a","mappings":[{"property":"id","sourceType":"FIELD","sourceField":"id"}]},{"alias":"b","mappings":[{"property":"id","sourceType":"FIELD","sourceField":"id"}]}]}
```
union.sources的别名与顶层sources对应，mode为ALL或DISTINCT；STATIC的value须为非null JSON值，每个来源至少有一个映射。未映射的目标为空，但每个目标至少有一个来源映射。DISTINCT先投影再按JSON值表示去重：例如数字10与10.0的精度表示不同，不合并；字符串与数字也不同，日期时间按原字符串比较。不能把它当作数据库的数值或时间等价比较，也不能将union.sources当成顶层API来源。

保存、发布、启用及完整FINAL按基本查询流程；依赖版本固定，调用不允许临时换来源。responseFields省略时从join.fields[].column或union.fields生成，显式声明时须与最终表结构一致。

# JOIN与UNION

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
union.sources的别名与顶层sources对应，mode为ALL或DISTINCT；映射也可用sourceType=STATIC及value为JSON值。未映射的目标为空，但每个目标至少有一个来源映射。不能将union.sources当成顶层API来源。

保存、发布、启用及完整FINAL按基本查询流程；依赖版本固定，调用不允许临时换来源。responseFields省略时从join.fields[].column或union.fields生成，显式声明时须与最终表结构一致。

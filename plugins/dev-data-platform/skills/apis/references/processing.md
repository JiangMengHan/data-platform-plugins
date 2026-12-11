# 结果处理与RAW缓存

仅在任务需要加工、字典、汇总或缓存时读取。SQL_QUERY、JOIN_QUERY、UNION_QUERY支持结果处理；FIXED_DATA不支持这些配置。处理是API的FINAL契约，组合来源共享同样结果。

## 字典与汇总

lookups是数组。自定义字典例：
```json
[{"property":"status","sourceType":"CUSTOM","options":[{"value":"A","label":"启用"}]}]
```
DATA_API字典使用property/sourceType/apiId/versionId，不含options；先用data_api_dictionary_candidates指定当前excludeApiId选择固定发布版本，来源按其value/label契约。不能直接填自由SQL或随意JSON结构。

字典候选支持 `keyword`、`page`、`pageSize` 和 `cursor`；返回的 `total` 是本页符合条件的候选数，`hasMore` 表示筛选后的资源仍有后续页。下一页传回 `nextCursor` 作为 `cursor`：按接口 ID 递增读取，不会因前面新增或删除接口而重复；游标之前新增的接口需重新搜索。某页可能没有合格候选但仍有后续页，不应把这一页的 `total` 当作全部候选数。

summary例：`{"mode":"FINAL_AGGREGATE","label":"合计","items":[{"property":"amount","strategy":"SUM"}]}`。RESULT_AGGREGATE在加工前，FINAL_AGGREGATE在后；策略COUNT/SUM/AVG/MIN/MAX，SUM/AVG要求NUMBER且非数组，每个property一次。COUNT只统计该字段非null的行；AVG排除null并按四位小数四舍五入。没有非null值时COUNT和SUM为0，AVG/MIN/MAX为null；MIN/MAX不支持对象或数组。SUMMARY_API需固定apiId/versionId，requestMappings为子参数→本参数，staticParams为子参数→值，responseMappings为本输出→子输出。其余复杂模式先读取既有定义，不能凭名称猜字段。

## 脚本

transform为`{"enabled":true,"source":"function transform(rows,ctx){return {columns:ctx.columns,rows:rows};}","timeoutMillis":2000}`，必须返回columns与rows，不能只返回数组。声明responseFields最终结构；脚本在受限子进程，不具备文件、网络、数据库、环境或进程权限。

纯脚本查询使用SQL_QUERY的queryEnabled=false，并配置启用transform、parameters和responseFields；不要捏造SCRIPT_QUERY类型。需运行环境装配脚本runner；capability_unavailable须明确报告，不通过普通宿主直接执行用户脚本绕过隔离。

JavaScript使用普通Number，unsafe整数会被拒绝。高精度业务值由SQL先显式转为文本并使用STRING字段，在脚本中保持文本；不能转Number再转字符串来补救。summary脚本使用function summarize(rows,ctx)，返回字段值对象。

## RAW缓存

只缓存源结果，不能将旧FINAL作为新的加工结果。SQL_QUERY的cache可用NONE（无其他配置）或`{"strategy":"DURATION","durationSeconds":60}`。缓存命中仍执行当前FINAL处理。

FIXED_TIME的fixedTime使用HH:mm:ss，按平台固定业务时区Asia/Shanghai解释，不提交calendarZone等时区字段；DATE_SPLIT/HISTORICAL_PERMANENT还有参数/输出字段约束，需要针对任务读取实际现有配置及服务端校验，不根据示例杜撰范围。缓存运维先列表/元数据，用户明确需要才读内容；失效、删除、预热等变更按工具要求固定版本与确认。

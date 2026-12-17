# 血缘登记格式

以下为完全虚构的外部示例，只说明格式。真实平台对象必须通过对应模块读取实际 ID、版本和配置。先复用已登记的键。

```json
{
  "reason":"登记订单出站事件的金额和筛选条件",
  "items":[
    {"id":"orders-v1","revision":0,"asset":{"kind":"table","resourceId":"order-system","name":"支付表","version":"v1","binding":"external","system":"支付","path":["trade","payment"]}},
    {"id":"pay-topic-v2","revision":0,"asset":{"kind":"topic","resourceId":"events","name":"支付事件","version":"v2","binding":"external","system":"Kafka","path":["payment.paid.v2"]}},
    {"id":"publish-v2","revision":0,"asset":{"kind":"external","resourceId":"event-service","name":"事件服务","version":"v2","binding":"external","system":"支付","path":["publish"]}},
    {"id":"paid-fen","revision":0,"field":{"asset":"orders-v1","stage":"column","path":["amount_fen"],"unit":"分","name":"支付额","boundary":"source","evidence":"支付字段契约 v1"}},
    {"id":"status","revision":0,"field":{"asset":"orders-v1","stage":"column","path":["status"],"name":"订单状态","boundary":"source","evidence":"支付字段契约 v1"}},
    {"id":"paid-yuan","revision":0,"field":{"asset":"pay-topic-v2","stage":"message","path":["body","paid"],"unit":"元","name":"支付额","boundary":"derived"}},
    {"id":"emit-paid","revision":0,"rule":{"owner":"publish-v2","step":"emit","output":"paid-yuan","inputs":[{"field":"paid-fen","role":"value","operand":"原金额"},{"field":"status","role":"filter"}],"operation":"单位转换","expression":"原金额除以 100","condition":"仅成功支付","evidence":"出站契约 v2 支付分支","status":"verified"}}
  ]
}
```

- asset 的 kind 支持 table、view、topic、api、report、panel、etl、task、workspace、load、external。平台内 table/view 用连接 ID 和语义修订字符串及 current，path 至少分库、表，按实际补 catalog 和 schema。report、panel、api 使用资源 ID、已发布版本 ID 和 current 或 fixed。task 用当前配置版本 ID，etl 用当前修订字符串，均为 current。workspace 用 fixed、已发布版本 ID 和分段入口。确实在平台外的 table、view、topic、load、external 使用 external 和明确路径、契约版本，不能用来绕过版本检查。
- field 的 stage 可用 column、message、parameter、raw、intermediate、final、summary、display、rowset、constant。已发布接口单列 FINAL 使用 `["amount"]`。报表表格列显式登记为 display，路径形如 `["main","table","net_yuan"]`，图表加图表 ID 和轴或系列。路径中含点号的名称保持单独一段。boundary 用 source、generated、outside、gap 或 derived。除 derived 外都要有 evidence。可写 unit 和 dataType。
- rule 的 owner 指处理者资产，step 标识步骤，可选 branch 区分多个写入分支。每条规则只有一个输出，必须为 derived 或 gap。inputs 按顺序提供 1 到 64 个输入，role 可为 value、filter、join、group、order、dedup、branch、parameter、route。计算的操作数用 operand 明确，COUNT(*) 用行集。按需补 condition、grain 和 zone。status 只能用 verified、partial 或 pending。无依据时登记缺口，不能写 verified。

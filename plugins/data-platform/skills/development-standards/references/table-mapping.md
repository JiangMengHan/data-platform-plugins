# 开发导入前怎样核对两张表

用户说「把订单同步到仓库」时，先查清一行代表什么、哪些行要写、同一订单重来如何处理。由 AI 在当前授权内取得元数据、比较字段、报告差异。能从平台读到的内容自己查。只把业务上无法推断的口径、缺失授权和有风险的选择交给用户。只做方案时可以给出假设和待核实项，不创建资源。

## 先选写入方式

| 情形 | 走哪条路径 | 必须对齐什么 |
|---|---|---|
| 一个执行库内能完成筛选、汇总和写入 | [SQL_EXECUTE](../../apis/references/write-commands.md)，定时调用用 API_EXECUTE | 显式列出 INSERT 目标列，按 SELECT 表达式的**位置**逐项对应。核对源和目标、聚合粒度、参数及重复执行结果。UPDATE、DELETE 另核实命中范围。 |
| 平台要把查询的原始行搬到已有表 | [SQL_QUERY 与 DATA_IMPORT](../../apis/references/import-source.md) | 按**原始输出列名**精确匹配可写目标列，大小写一致。可能不同序，不允许同名或仅大小写不同的重复列。程序生成的观察列按专门规则处理。Doris Unique Key 默认整行，分来源写不同字段先核对[部分列更新](../../scheduled-tasks/references/import-checks.md#部分列更新)。 |
| Doris 自己调度周期写入 | [Doris Job](../../doris-scheduled-jobs/SKILL.md) | 从 Doris 侧核实可读来源、内部目标、显式列顺序、会话时区和原生任务限制。 |
| 本地文件或 Kafka 消息入仓 | [Stream Load 或 Routine Load](../../doris-imports/SKILL.md) | 把原始表替换为文件字段、消息格式及映射后的每一种输出。按真实导入参数核对 CSV 列序、JSON 路径、空值和目标。需要转消息时另查 [托管 Kafka](../../resident-tasks/references/kafka.md)。 |
| 只查询、展示或交付文件 | [查询、报表与导出](decision-guide.md) | 核对结果字段、筛选、权限和文件格式，无需为了查询创建落地表。 |

## 对照源表、实际输出和目标表

1. **定位两端。** 分别核实环境、连接 ID 与运行代次、库、Schema、对象类型和名称。用 `connection_columns` 读两边的字段。同一连接同一库可用 `connection_columns_batch` 一次取 1 至 8 张。不同库分别读取，不能只抽第一库。按[引擎差异](../../connections/references/discovery.md#能取得哪些结构证据)检查遗漏和截断。已有同一版本、同一代次且未变化的证据可复用。
2. **确定真正要写的形状。** 检查 JOIN 是否放大行数、分组是否改变粒度，显式写出投影、别名和转换。动态 SQL 分支会改变列时分别处理。已有接口对准对应版本。`data_api_saved_sql_debug` 只渲染 SQL_QUERY 的已保存模板，不适用于 SQL_EXECUTE。核对 INSERT SELECT 时只提取等价的只读 SELECT，不能把写命令传给查询工具。获准时对可等价表达的 SELECT 用 `data_api_workbench_query` 取得零行结果元数据，核对 `resultText` 的 `columns`。不要试跑写命令。空结果不能证明值域、唯一性、时区或业务含义。
3. **对齐目标。** 已有目标核对真实列和模型。没有表时，根据各来源最宽可无损类型、业务键和更新语义给出拟建结构，按已批准范围创建并回读后再绑定。核对整数符号、精度和小数位、字符与字节、时间精度和时区、可空性、默认值、生成列、键及顺序列。逐一说明未映射目标列由谁提供。不能静默舍入、截断、填常数、去列或改变业务键。
4. **只汇报影响决策的差异。** 指出已覆盖的库、版本和参数分支，列明冲突、可能的数据损失、拟调整处和仍缺的证据。缺失结构时可继续其他只读工作，暂缓依赖该假设的写入。目标检查只覆盖目标元数据及所给列名，不能证明源值可写，也不能证明业务口径正确。无需让平台为每次运行新增一轮全库预检。
5. **按范围验收。** 获准运行后核对原步骤和批次、目标可见性，再按同一窗口比较来源行数、去重键数、金额、空值和时间边界。合并更新可能使新增行数小于读入行数。失败时分开说明已提交、未执行及结果未知的范围，先查证再判断能否补写。

定时导入按[实际值与目标容量](../../scheduled-tasks/references/import-checks.md#类型、精度和数据保护)核对。已有目标较窄时，结合业务范围判断。不要为匹配声明宽度而预先缩窄源 SQL。精度问题可能直到后续批次才出现。

## 示例　两个分库写入同一张订单表

假设业务确认按分库与订单号识别订单，目标保留各订单的最新状态。下表演示设计时应该发现的冲突，不代表已读到真实表。

| 源字段与实际输出 | 已有目标 | 判断与处理 |
|---|---|---|
| A 库 id 为 INT，B 库为有符号 BIGINT，均输出 order_id | order_id INT，单列唯一键 | B 库可能溢出，两个库的同号订单可能互相覆盖。建议 BIGINT，按确认的稳定分片标识与 order_id 组成完整键，先查已有键冲突。 |
| total 经表达式输出 amount，两库分别为 DECIMAL(12,2)、DECIMAL(12,4) | amount DECIMAL(12,2) | 分别要容纳 10 位整数和 4 位小数，至少 DECIMAL(14,4)。还要核实币种、元或分和汇总溢出。 |
| buyer_note 可空，含多字节字符 | note VARCHAR(64) NOT NULL | 核对别名、实际字节容量和 NULL 业务语义。不能自行空串填充。 |
| 修改时间精度 6，同一键可能乱序到达 | 秒精度，未确认顺序规则 | 核实使用事件版本还是采集时刻。后到的旧记录可能覆盖新值。不能擅自改成当前时间。 |

有这类差异时，先给出修改投影或目标的方案，不能直接声称可导入。若用户只要一张追加明细表，改为讨论重复记录、去重位置和重跑策略。多库同步的授权、上限、顺序列和类型规则见[逐库核对与定时导入](../../scheduled-tasks/references/import-checks.md)。

## 把分库身份写入目标

仅当目标需要分片标识，且业务已确认各库的稳定编号时使用。优先用来源中可信的原始字段。若编号只存在于配置中，可以在接口声明必填 NUMBER 参数 `shardId`，使用已验证的编号作为值绑定。`sourceDatabase` 负责选库，不会向结果注入任何列，平台也不会验证编号与库名的业务对应关系。

以下只展示两个来源如何关联。示例省略与分片无关的金额、时间窗口等字段，不能直接提交为完整定义。

1. 在 `SQL_QUERY` 的 `definitionJSON` 声明 `allowImportSource=true`，默认库为 `orders00`，`importDatabases` 为 `["orders00","orders01"]`。表名不带库名。例中用 `<select>SELECT CAST(#{shardId} AS SIGNED) AS shard_id, id AS order_id FROM orders</select>`。要按[动态模板规则](../../apis/references/dynamic-sql.md)绑定值，不把参数拼成库名。核实实际原始列类型和名称。
2. 发布后核对 `scheduled_task_source_contract` 的 `versionId`、`parametersJSON` 和 `importDatabases`。以下为任务 `definition` 的局部配置。首个来源的 `sourceVersionId` 在命令根层，附加来源的 `versionId` 在各步骤中。固定值是已经确认的分片编号，不用于填充时间。

```json
{
  "apiId": "<同一接口ID>",
  "sourceDatabase": "orders00",
  "params": {"shardId": {"source": "STATIC", "valueJSON": "100"}},
  "additionalSources": [
    {
      "apiId": "<同一接口ID>",
      "versionId": "<同一发布版本ID>",
      "sourceDatabase": "orders01",
      "params": {"shardId": {"source": "STATIC", "valueJSON": "101"}}
    }
  ]
}
```

3. 逐项核对清单、实际选库与编号。上例订单 42 应保留 (100, 42) 和 (101, 42) 两个键。按 32 库实施时，第一个来源加 31 步覆盖完整清单，任务固定同一发布版。默认库在业务范围外时不可为了凑数扩大授权。手动运行还要检查每步 `paramsJSON` 中的实值与选库对应，避免写错分片。用 `steps[].sourceDatabase` 和按分片对账的结果验证。

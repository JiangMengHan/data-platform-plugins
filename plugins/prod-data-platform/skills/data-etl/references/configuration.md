# Bloblang 转换配置

平台将 Bento Bloblang v1.18.0 的 Go 库嵌入受限子进程。创建或更新任务时，配置必须提供 `transformConfig` 或 `transformConfigFile` 之一。`transformConfig` 是**完整 Bloblang 映射的 UTF-8 文本字符串**，不是 JSON 规则对象，也不是 Bento 整套 YAML 配置；MCP 外层参数使用 JSON 时，映射中的换行和引号按普通 JSON 字符串转义。`transformConfigFile` 用于已安装并信任插件的 Codex 客户端，传当前工作区内相对路径；本地钩子在 MCP 发送前读取普通 UTF-8 文件、填入 `transformConfig` 并删除文件字段。平台会拒绝未展开的文件参数，不支持该钩子的客户端仍须传完整文本。

`this.raw` 是单条 Kafka Value 的 UTF-8 文本；Kafka null 会失败，空字符串与 null 不同。`this.meta.topic`、`this.meta.partition`、`this.meta.offset` 是可信 Kafka 位置，Offset 保持字符串。`root` 可返回一个字符串、UTF-8 字节、最多 64 个字符串或字节组成的数组、空数组，或 `deleted()`。每个数组元素生成一条输出；其他结果类型、非法元素或执行错误阻断整个批次。结果原样发送到输出 Topic，平台不会解析、拼接、注入字段或验证 `表名|JSON`，也不检查 Doris 表是否存在。Key 和 Headers 按任务的元数据模式由平台处理，不提供给映射，但会复制到每条输出。

官方转换语法：[Bloblang 教程](https://warpstreamlabs.github.io/bento/docs/guides/bloblang/walkthrough/)、[语言说明](https://warpstreamlabs.github.io/bento/docs/guides/bloblang/about/)、[方法](https://warpstreamlabs.github.io/bento/docs/guides/bloblang/methods/)、[函数](https://warpstreamlabs.github.io/bento/docs/guides/bloblang/functions/)。官方文档可能描述比平台内嵌版本和允许列表更多的能力，以本文件及实际服务为准。

## 三种输入的完整映射

下例约定 JSON 以 `{` 开头，CSV 以 `csv,` 开头，文本以 `txt ` 开头。实际业务应选择能区分自身输入的条件，不能依靠示例前缀猜测格式。CSV 示例要求一条消息恰好一行，利用 Bloblang 检查行数和解析带引号的字段。文本正则使用 `^`、`$` 约束完整匹配。

```bloblang
let record = match {
  this.raw.has_prefix("{") => this.raw.parse_json(use_number: true)
  this.raw.has_prefix("csv,") => if this.raw.parse_csv(parse_header_row: false).length() == 1 {
    {"event": this.raw.parse_csv(parse_header_row: false).index(0).index(1),
     "id": this.raw.parse_csv(parse_header_row: false).index(0).index(2)}
  } else { throw("expected one csv row") }
  this.raw.has_prefix("txt ") => this.raw.re_find_object("^txt (?P<event>[^ ]+) id=(?P<id>[^ ]+)$")
  _ => throw("unknown input")
}
let table = match $record.event {
  "login" => "evt_login"
  "purchase" => "evt_purchase"
  "skip" => "ignored"
  _ => throw("unknown event")
}
let id = if $record.event == "skip" { "" } else { $record.id.not_null() }
let row = {"id": $id}
root = if $record.event == "skip" { deleted() } else { "%s|%s".format($table, $row.format_json(no_indent: true).string()) }
```

| 输入 Value | 输出 Value |
| --- | --- |
| `{"event":"login","id":"中文"}` | `evt_login|{"id":"中文"}` |
| `csv,purchase,"a,b"` | `evt_purchase|{"id":"a,b"}` |
| `txt login id=text` | `evt_login|{"id":"text"}` |
| `{"event":"skip"}` | 显式过滤，无输出 |

`format_json(no_indent: true)` 对对象进行 JSON 序列化，包括字段中引号、反斜杠和换行的转义；`.string()` 转成可拼接文本。不要手工拼接未经 JSON 编码的字段。JSON 字段顺序不应作为业务契约。

新增事件时，增加 `match` 分支中的事件与目标表；如果字段结构不同，按事件增加 Bloblang 映射。新输入格式需增加明确的解析条件。默认分支应明确 `throw()` 或按业务要求处理：平台不会自动判断未知事件。目标表名必须与 Doris 中的表匹配，映射生成的 JSON 字段需要适配各表。

`parse_json(use_number: true)` 可避免默认解析时直接将数字转为 float64；后续数字运算、类型转换及 Doris 目标类型仍可能改变精度。对大整数和精确小数应按业务约定使用文本或明确的安全策略，并通过实际样本和目标表验证。

## 多输出、Kafka 元数据和固定时区

多输出事件应构造数组，并在每条 Doris JSON 行中补齐可信 Kafka 元数据和零基 `source_output_index`。Bloblang lambda 参数直接使用名称，不添加 `$`：

```bloblang
let src = this
let d = this.raw.parse_json(use_number: true)
let eventTime = $d.ts.number().ts_format("2006-01-02 15:04:05", "Asia/Shanghai")
let rows = [
  {"table": "evt_login", "row": {"id": $d.id, "event_time": $eventTime}},
  {"table": "dim_role", "row": {"id": $d.id, "role": "reader", "event_time": $eventTime}}
]
root = $rows.enumerated().map_each(item -> "%s|%s".format(
  item.value.table,
  item.value.row.assign({
    "source_topic": $src.meta.topic,
    "source_partition": $src.meta.partition,
    "source_offset": $src.meta.offset,
    "source_output_index": item.index
  }).format_json(no_indent: true).string()
))
```

上述输入一次生成两条输出，分别使用 `source_output_index` 0 和 1，并保留原 Key 和 Headers。单输出可使用同样结构或直接返回一个 `表名|JSON` 字符串。

时间转换统一使用 Go 布局 `2006-01-02 15:04:05` 和 IANA 时区 `Asia/Shanghai`。`ts` 约定为 Unix 秒；缺失、非数字或越界应抛出错误，不生成空值、当前时间或进程本地时间。

## 保存和预览

以下仅说明 MCP 参数结构，不代表已授权创建任务。实际调用需先核对用户授权、目标、Topic、起点、交付模式及最新 schema；`requestId` 使用新生成的 32 位小写十六进制随机值。

```json
{
  "requestId": "11111111111111111111111111111111",
  "config": {
    "name": "示例 ETL",
    "inputTopic": "example_input",
    "outputTopic": "example_output",
    "encoding": "UTF8",
    "startPosition": "EARLIEST",
    "metadataMode": "PRESERVE",
    "deliveryMode": "AT_LEAST_ONCE",
    "maxBatchMessages": 128,
    "batchWaitMs": 0,
    "transformConfig": "let data = this.raw.parse_json(use_number: true)\nlet row = {\"id\": $data.id.not_null()}\nroot = if $data.event == \"login\" { \"evt_login|%s\".format($row.format_json(no_indent: true).string()) } else { throw(\"unknown event\") }"
  },
  "confirmed": true
}
```

工作区已有大映射文件时，可把 `transformConfig` 换成相对路径：

```json
{
  "config": {
    "transformConfigFile": "mappings/order-events.bloblang"
  }
}
```

钩子要求调用同时带 `confirmed:true`，只读取当前工作区内的普通 UTF-8 文件，最大 512 KiB，拒绝绝对路径、工作区越界和符号链接；它不在钩子状态或普通输出中保存文件正文。文件被读取一次后，发送的就是该次读取的完整内容。若返回 `local_file_input_unresolved`，检查插件是否已启用，以及 `PreToolUse` 文件展开钩子是否已获信任；仍未生效时开启新会话。该机制不改变平台鉴权、审计或请求核对，也不能把文件正文当作不会离开电脑的秘密。

修改已保存任务时，先读取完整配置，用 `data_etl_task_patch` 提交 `id`、当前 `revision`、新 `requestId`、`confirmed:true` 和 `patch.transformConfig` 中的**完整 Bloblang 文本**，或提交与它互斥的 `patch.transformConfigFile`。保存创建新修订，运行中任务继续使用原修订；应用新版本前先确认旧运行停止。原请求结果未知时按原 `requestId` 核对，不重复提交。

保存后用返回的任务 ID 和修订调用 `data_etl_preview`，传 `messages`（如 `[{"value":"{\"event\":\"login\",\"id\":\"u1\"}"}]`）。逐条核对输出的表名、JSON 和字段；过滤项输出数组为空。预览不会发送到 Kafka 或推进位点，也不证明 Doris 已入库。

## 支持与限制

- 单次映射可读取 `this.raw` 及可信 `this.meta.topic/partition/offset`；不提供或允许改写 Kafka Key、Headers，不支持跨消息状态。平台不提供独立 Bento 服务。
- 允许的函数：`deleted`、`nothing`、`range`、`throw`、`var`。支持 Bloblang 自身的变量、`if`、`match`、命名映射等语言语法。
- 允许的方法：`all`、`any`、`append`、`apply`、`array`、`assign`、`bool`、`bytes`、`capitalize`、`catch`、`ceil`、`collapse`、`contains`、`decode`、`encode`、`enumerated`、`escape_html`、`escape_url_query`、`exists`、`explode`、`filter`、`find`、`find_all`、`find_all_by`、`find_by`、`flatten`、`floor`、`fold`、`format`、`format_json`、`format_yaml`、`get`、`has_prefix`、`has_suffix`、`hash`、`index`、`index_of`、`join`、`key_values`、`keys`、`length`、`log`、`log10`、`lowercase`、`map`、`map_each`、`map_each_key`、`max`、`merge`、`min`、`not`、`not_empty`、`not_null`、`number`、`or`、`parse_csv`、`parse_json`、`parse_url`、`parse_yaml`、`quote`、`re_find_all`、`re_find_all_object`、`re_find_all_submatch`、`re_find_object`、`re_match`、`re_replace`、`re_replace_all`、`repeat`、`replace`、`replace_all`、`replace_all_many`、`replace_many`、`reverse`、`round`、`set`、`slice`、`sort`、`sort_by`、`split`、`split_by`、`string`、`strip_html`、`sum`、`trim`、`trim_prefix`、`trim_suffix`、`ts_format`、`type`、`unescape_html`、`unescape_url_query`、`unique`、`unquote`、`uppercase`、`values`、`without`。
- 不开放文件、环境变量、当前时钟、随机数、消息 Key/Header 上下文、`import` 和动态 `.bloblang()`；`ts_format` 必须同时提供布局和显式 IANA 时区。命名映射递归深度受限。请勿假设官方文档中的所有方法都已开放。
- 映射最多 512 KiB UTF-8；HTTP 创建/更新请求最多 4 MiB。单条输入或输出最多 256 KiB，每条输入最多 64 条输出，每批最多 40,000 条输出；批次受 4 MiB、IPC 帧、子进程内存、并发和超时限制；预览每次 1–128 条、输入合计最多 1 MiB。
- `data_etl_config_invalid`：检查 Bloblang 语法及允许的函数和方法；`data_etl_preview_failed` 或 `data_etl_transform_failed`：检查输入、映射和输出类型；`data_etl_transform_timeout` / `data_etl_transform_limit`：检查大小、复杂度及部署资源。错误不会回显原始内容。
- 已保存的历史自定义 JSON 规则和 ETL JavaScript 不作为 Bloblang 执行，须另存有效映射；历史版本与审计记录保留。数据库的历史脚本字段不表示可以运行旧模式。

Doris 的目标表和字段、动态多表模式和 JSON 作业参数参考 [CREATE ROUTINE LOAD 官方手册](https://doris.apache.org/zh-CN/docs/4.x/sql-manual/sql-statements/data-modification/load-and-export/CREATE-ROUTINE-LOAD/)；动态表不支持列映射。实际环境的 Doris 版本和导入结果应单独核对。

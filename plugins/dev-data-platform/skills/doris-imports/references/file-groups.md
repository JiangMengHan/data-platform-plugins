# 按记录划分独立的 Stream Load 文件

适用于用户已授权读取的本地普通 UTF-8 文件。先说明切分会产生包含原始业务数据的本地副本，核实目标、导入参数、表头、磁盘余量和操作范围。数据必须按当前连接权限读取。没有本地文件访问能力时只给出限制，不把客户端路径交给平台。

## 第一步　识别格式和边界

- 单文件限额取平台配置、Doris 节点、当前格式接收能力的较小值。平台默认最多 128 MiB。待提交文件不能靠增加上传分片数突破单文件额度。
- [离线切分助手](../scripts/split_stream.py) 使用 Python 3 标准库。不联网、不连接平台、不发起导入。输入必须是稳定的普通文件，输出指定全新目录。清单不含原文件绝对路径或记录正文。
- CSV 使用单字符分隔符和标准双引号，支持引号内换行和成对双引号。明确 `--header none`（无表头）或 `--header separate`（首条单独保存为 `header.csv`，不发送该文件，另行核对列映射）。默认逗号。源数据使用其他分隔符时传 `--delimiter`，实际导入也要设置相同 `column_separator`。
- JSONL 限每行一个 JSON 对象，保留原始字节，提交用 `format=json` 和 `read_json_by_line=true`。整个数组、多行对象、其他编码和特殊转义 CSV 先商定转换方式。切分能识别完整记录不证明引擎能按同一方式解析。尤其 CSV 包围符未被当前 Stream Load 参数入口支持时，先验证目标解析能力，必要时经授权无损转为 JSONL。禁止直接按字节、行数或任意换行硬切。
- 示例 64 MiB 仅用于说明。边界需按已核对额度确定。单条记录超过额度时停止，不截断或跳过记录。

```sh
python3 scripts/split_stream.py input.csv parts-csv --format csv --header separate --max-bytes 67108864
python3 scripts/split_stream.py input.jsonl parts-json --format jsonl --max-bytes 67108864
```

## 第二步　冻结清单，逐份独立核对

使用原 `manifest.json` 核对总字节和 SHA-256，每份的 `records`、`expectedBytes`、`expectedSha256`、`idempotencyKey`。同一批恢复时保留原清单，不能重新切分生成另一批键。每份都核对目标、格式和精确选项，再按[导入流程](../SKILL.md)执行。分开记录操作 ID、已确认偏移、平台 label、封存摘要、提交回执及可见状态。不得自动合并多个文件为一次原子业务写入。

| 遇到的情况 | 下一步 |
|---|---|
| begin 响应丢失 | 按原 `idempotencyKey` 查 `doris_stream_load_get`，查不到也不能假定未执行。 |
| append 响应丢失 | 先查同一 `operationId` 的 `confirmedBytes` 和阶段，确认原请求已结算、文件摘要一致、偏移与原计划吻合后才能继续未确认部分。每片最多 512 KiB 原始字节。偏移冲突时暂停。 |
| 已封存 | 核对实际与预期摘要和字节数。按原授权确认提交，不重复创建或上传。 |
| 发送中、已提交或失败 | 保留原文件、摘要与回执。用 `doris_stream_load_get` 查原操作和 label。`effect=applied` 时按 `visibility` 区分可见或未证实，`effect=unknown` 也可能已有写入，不得重复提交。 |
| 前几份已完成，后续失败 | 停止，逐份报告。已完成的文件不重发。先对账，数据已齐就结束。发现缺口先出补数方案，获批后只补仍缺失的记录。 |

对账时分开统计输入记录、实际加载、错误过滤和条件过滤。目标唯一键合并可能使可见行数不同。只有证据充分的文件才可标记完成。

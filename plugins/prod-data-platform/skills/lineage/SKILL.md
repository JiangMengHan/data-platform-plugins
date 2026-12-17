---
name: prod-data-platform-lineage
description: 线上：在数据开发平台查询字段血缘、追溯报表列的原始库表和加工链、反查影响，或按用户明确委托通过插件补录、修订、移除和恢复血缘。网页只读。
---

**当前环境：线上。** 只有用户对当前任务明确要求连接线上时才使用 `prod-data-platform` 对应的 MCP 工具，不混用测试服。环境不明确时先询问。只读授权不含写入。线上删除须先说明目标、影响和恢复限制，取得明确确认。

# 数据血缘

按当前环境及本人管理员身份操作。需要查询时先查[业务知识](../knowledge/SKILL.md)和已有登记。多项操作、覆盖和删除遵循[任务方案与确认](../task-planning/SKILL.md)。参见[工具与参数表](references/tools.md)。

## 结束前复核

收到结束前的血缘复核提醒时，先用本轮已有证据核对实际变化。检查新增、修改、移除的字段及上下游依赖，分清取值与条件、草稿与发布、固定版本与跟随当前发布。仅改描述、只读查询或没有相关变化时直接结束复核。失败、仅受理或结果未知不证明变更已生效，按原操作核对，不重放。

在当前授权范围内核实登记缺口、失效关系及待核对版本。没有明确的血缘维护委托时，只报告有依据的缺口或不确定项，不发起变更预览或写入。已委托时按「通过插件维护」核对完成情况，已提交的批次不重复执行。提醒本身不扩大访问范围，不因此连接线上。

## 回答来源与影响

1. 用户只问来源、影响、差异时仅查询。用 `lineage_resolve` 按 `keyword`、平台 `resourceId`、登记 `assetId`、`kind`（asset、field、rule）和分页定位。核对系统、库、Schema、发布版本、绑定和技术路径。同名不猜。`id` 是血缘登记键，`resourceId` 是平台资源或外部来源标识。搜索命中不代表依赖。
2. 用 `lineage_trace` 指定登记字段或资产 `id`。`direction=up` 查来源，`down` 查影响。需要口径或完整影响时用 `conditions:true`。逐跳按 `hops[].rule` 找 `records` 中规则，`input` 是 inputs 的零起始序号。结合处理者 owner、step、branch、condition、operand、单位和日期粒度解释。conditional 表示该路径含条件依赖。sources 只列取值来源，conditionSources 单列条件来源。consumers 包含下游受影响字段，conditionConsumers 为其中涉及条件的字段。仅列出实际可达的来源或消费者，不能把规则的其他操作数当成下游。查当前省略 batch，指定血缘批次只查看当时的登记。
3. 用 `lineage_review` 核对该登记范围的上游缺口与版本。按登记资产查看 coverage，仅当能读取报表表格列或 API 的 FINAL 声明时返回。registered 只统计对应列已登记，不能推断路径完整。missing 为未登记的声明。动态列按组核对。其他情况与实际发布定义的列清单比对，找出未登记的列。版本相符仅证明身份一致，external 是外部人工依据。报告 gaps、hiddenConditions、truncated 和 continueAt。截断时缩小到具体字段或从断点继续。lineage_trace 返回 nextCursor 时用同一账号及原参数附 cursor 查下一组，五分钟内有效，血缘批次变化后从头查。默认深度 12，最多 32。不能声称已穷尽。无登记不代表无影响，图不能证明一次运行成功。
4. 报告时先列库、表、列及业务口径，再分支列出中间系统、ETL、接口版本和变更批次。分别说明取值、筛选、关联、分组、去重等作用。缺少证据时说明能追到哪里、缺什么，不根据同名字段补齐。

## 通过插件维护

仅在用户明确委托维护血缘时启动。无定时维护或发布回调。网页没有编辑、预览确认或恢复入口。已有其他资源的变更授权不包含血缘维护。

- 先查[报表](../reports/SKILL.md)实际发布配置与主绑定，按[接口](../apis/SKILL.md)版本读定义、前置参数、查询、字典、脚本和汇总。普通报表跟随当前接口，固定子引用保留原发布版。区别 RAW、FINAL、展示及合计。[定时导入](../scheduled-tasks/SKILL.md)取原始 SQL 列，记实际来源库和步骤。[数据 ETL](../data-etl/SKILL.md)的输出只到 Topic，继续核对 [Routine Load](../doris-imports/SKILL.md) 与路由。工作空间按发布和入口查脚本。字段身份和规则由 AI 逐跳判断，不能只据配置列表推断。不得为补图运行写接口、脚本或采集业务结果。
- `lineage_change_preview` 提交 `reason` 及 `items`，最多 240 项、256 KiB。每项指定稳定 `id`（1–96 位字母数字与点、下划线、冒号、短横线）和 `revision`。新增填 0，修改填原修订并提供完整定义。每项只填 asset、field、rule、remove 之一。复用登记 ID，同批可以前向引用。版本、路径或规则身份变化时新建独立键，显式替换关联。移除用 `remove:true`，先核对关联，不能留下悬空引用。
- [字段与规则示例](references/mapping.md)给出支持的类型。分清版本与批次。所有说明使用脱敏纯文本，不写秘密、SQL、脚本或结果原文。权限和证据不足时标缺口或待确认，不能编造版本。核对变更前后 diff、受影响 ID、截断、范围及恢复方式，在对话中展示并按现有授权确认。
- 事先生成并保存 32 位小写十六进制 `attemptId`。确定执行时，用 `lineage_change_apply_checked` 提交原 `token`、`attemptId` 与 `confirmed:true`。预览凭证有效五分钟，绑定本人 OAuth 连接、精确方案和血缘基线，一次使用，进程重启失效。成功后复查两个方向和变更批次。该命令只修改登记，不改变真实资源。
- `lineage_changes_get` 按 id 查记录，按 batch 单独读取历史差异。撤销时以 `reason` 和 `revertBatch` 预览反向变更，不传 items。恢复会新增批次，不能覆盖后续变动。若有冲突，读取当前定义后重新拟定范围。
- 响应丢失或结果未知，按原 `attemptId` 和 `tool:"lineage_change_apply_checked"` 调用 `operation_attempt_get`，查不到唯一证据保持未知，不重放。`lineage_conflict` 复核版本、依赖、重复、凭证和原批次。`lineage_invalid` 核对路径、角色及依据。`lineage_not_found` 核对环境与标识。`lineage_limit` 缩小范围或分批。工具缺失或 `mcp_tool_disabled` 联系超级管理员检查本环境策略，不能另找入口写库。

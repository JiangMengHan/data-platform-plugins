---
name: prod-data-platform-portal-access
description: 线上：管理端超级管理员查询报表客户端用户能看哪些报表或面板、谁能访问及原因，维护报表权限组，批量授权、撤权、复制授权或按目录一次性授权。不维护客户端账号。
---

**当前环境：线上。** 只有用户对当前任务明确要求连接线上时才使用 `prod-data-platform` 对应的 MCP 工具，不混用测试服。环境不明确时先询问。只读授权不含写入。线上删除须先说明目标、影响和恢复限制，取得明确确认。

# 客户端报表权限

先按[连接与登录](../connect/SKILL.md)确认环境，用 `identity_me` 核实本人是管理端 `super_admin`。以下查询、预览和命令都要求该角色。核对[工具表](references/tools.md)和当前签名。权限不足或缺少工具时停止相关步骤。

客户端账号、密码和会话独立。即使邮箱相同，也不能使用管理端用户 ID 或 `user_*` 工具代替。客户端账号、角色、启停状态和密码仅在管理端「系统管理 → 客户端用户」维护。该页也可调整用户的直接授权和所属权限组。维护组名和组内报表请进入同级页面「系统管理 → 报表权限组」。不要索取密码或借用客户端身份。

客户端管理员自动获得全部可用报表和面板。普通用户默认无权限，有效范围取直接授权和所属组授权的并集。可用资源须已启用、已发布且未归档。授权绑定报表或面板资源 ID，允许查看、查询和导出 Excel，不开放编辑、历史预览或面板写入。私有空间只存引用，失权隐藏，恢复授权后可再次显示。插件不操作私有空间。

## 只查现状

- **定位用户。** `portal_access_resolve` 传 1 至 100 个 `emails`，去首尾空白、转小写后精确匹配。`items` 保留输入顺序和重复项。逐项核对 `found`、客户端用户 ID、邮箱、角色和启用状态。批量变更前消除重复 ID，缺失账号不猜测或静默跳过。
- **定位资源。** 按[报表](../reports/SKILL.md)用 `report_tree` 核对路径和目录 ID，用 `report_available` 核对可用资源 ID。不要传发布版本、接口或私有引用 ID。管理端本人能看到的报表不能证明指定用户有权查看。
- **核对组。** `portal_group_list` 可按 `keyword` 搜索名称，`reports` 是报表和面板总数，`relations` 是成员数。用 `portal_group_get` 传 `groupId` 核实组名、修订、资源和成员。
- **双向查权。** `portal_access_get` 每次只传 `userId` 或 `reportId` 其中一项作为目标。按人看所属 `groups`、直接授权 `directReports` 和汇总 `reports`。按报表或面板看包含该资源的 `groups` 和关联 `users`，可用资源还包括客户端管理员。用每行的 `direct`、`groups` 和 `admin` 解释来源，用 `effective` 判断当前能否访问。停用账号或不可用资源可能仍保留授权。

分页默认 `page=1`、`pageSize=20`，每页最多 100。一次响应内各列表共用分页参数，分别按各自总数翻页，跨页可能变化。每行最多返回 100 个来源组。`groupsTruncated=true` 时说明来源不全，按需分别翻完用户和报表的顶层组列表，按组 ID 求交集并对照该行 `groupsTotal`。遇到不一致先刷新核实。

授权查询和预览结果超过 4 MiB 时整体失败。查询可减小 `pageSize`，预览需缩小范围。不能将失败解读为无人获权或没有影响。

## 预览变更

权限变更按[任务方案与高风险操作确认](../task-planning/SKILL.md)处理。删除或批量变更另核对[影响及恢复限制](../task-planning/references/destructive-changes.md)。只查现状时止于查询。拟变更时调用 `portal_access_preview`，在顶层传 `action` 和对应字段，一次一个动作。

| `action` | 预览字段与作用 | 确认后命令 |
|---|---|---|
| `group_create` | 传 1 至 100 字符的 `name`，可用 `addReportIds`、`addFolderIds` 添加资源。创建后如需给用户分组，另用返回的组 ID 预览授权。 | `portal_group_create` |
| `group_patch` | 传 `groupId`。按需传新 `name`、`addReportIds`、`addFolderIds`、`removeReportIds`。核对对所有成员的影响。 | `portal_group_patch` |
| `group_delete` | 只附 `groupId`。仅可删除无成员的组，保留报表。不得自动解绑成员。 | `portal_group_delete` |
| `access_patch` | 传 1 至 100 个客户端普通用户 `userIds`。用 `addReportIds`、`removeReportIds` 调整直接授权，用 `addGroupIds`、`removeGroupIds` 调整成员关系。也可按目录添加或复制授权。 | `portal_access_patch` |

- `addFolderIds` 递归展开当前目录及子目录中的可用报表和面板。按 `expandedReportIds` 核对清单。仅本次添加生效，未来新增、移入或移出资源不会自动修改授权。
- `copyFromUserId` 指向另一客户端普通用户。将来源用户的直接授权和所属组关系追加到目标，保留目标原授权。加入权限组后会受该组后续变更影响。不要把来源组里的报表转换成直接授权。
- 各列表内 ID 去重。同一资源或组不能同时增减，复制和目录展开的结果也计入检查。目录或组 ID 每个列表最多 100 项，报表 ID 每个列表最多 1000 项。复制、展开后仍须满足限制。权限组变更预览最多核对 1000 名成员。确需分批时先列明各批范围及可能部分完成的影响。
- 仅可直接添加可用资源。复制来源含不可用的直接授权时，核对后另拟明确的授权清单，不顺带清理历史授权。给停用用户调整授权不会启用账号，要说明将来启用的影响。

例如，用户要求撤销某人对一张报表的访问，先查全部来源。移除直接授权后，组授权仍可生效。移出组可能同时失去其他报表，修改组内容则影响其他成员。应列出影响并取得相应授权，不能擅自扩大撤权范围。

## 确认、执行与核对

1. 核对目标、组修订、复制来源及目录展开明细。组内容变化看顶层 `addedReportIds`、`removedReportIds`，用户直接授权和组关系增减看 `users` 各行。对照每人的 `beforeCount`、`afterCount` 和实际新增、失去的 `gainedReportIds`、`lostReportIds`。`retainedReportIds` 只列本次涉及且仍可看的资源。即使可见数量不变，授权来源也可能改变。`changed=false` 表示没有配置变化，无需提交。
2. 明确说明环境、目标、实际增减、保留来源及影响。确认用户批准的范围与预览一致，已批准同一方案无需反复询问。预览不会改变授权。`previewToken` 最长有效 5 分钟，绑定本人当前会话、动作、目标和变更，仅可使用一次。核对 `expiresAt`，服务重启或缓存淘汰会使令牌提前失效。不展示或持久保存令牌。
3. 每次写入前生成并保留新的 32 位小写十六进制 `attemptId`。对应命令仅传原 `previewToken`、`confirmed:true` 和该 `attemptId`。单次批量变更在同一事务提交。核对回执的 `action`、`operationId` 及返回的组 ID 和修订。`changedUsers` 在 `access_patch` 中统计实际调整授权关系的人数，在 `group_patch` 中统计实际可见范围变化的人数。再按用户或报表验证来源。后续刷新失败单独报告，保留已确认结果。
4. 明确拒绝时，`portal_preview_conflict` 表示令牌无效或目标有变化，重新核对现状、预览和确认。遇到 `portal_revision_conflict` 或 `portal_not_found` 刷新目标，`portal_duplicate` 核对组名，`portal_in_use` 检查成员，`portal_invalid_input` 或 `data_api_invalid_input` 核对字段、范围和上限。
5. 超时、断连或结果未知时停止后续变更，按[原操作核对](../recovery/references/commands.md)调用 `operation_attempt_get`，传本人原命令的 `tool` 和原 `attemptId`。已知结果资源时可附 `resourceId`。多人批量授权或尚不知新组 ID 时省略，禁止填复制来源 ID 或任意成员 ID。查无唯一证据时保留未知，不能凭当前权限或令牌失效推断原结果。编号只关联审计，禁止重放。

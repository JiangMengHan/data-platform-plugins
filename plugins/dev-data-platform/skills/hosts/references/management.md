# 服务器管理及密钥输入

先调用 `host_list` 或 `host_get` 核对服务器、名称、描述、地址、代理 ID 和最新 `updatedAt`。名称可以重复；只能使用返回的稳定 `id` 定位服务器。关键词匹配名称、描述、主机名、IP 和 ID。名称为 1–255 字符，描述可为空且最多 500 字符，均不能包含控制字符。

## 添加或测试

1. 根据用户指令准备非秘密 `plan`，包括全新随机的 32 位小写十六进制 `requestId`、`name`、`description`、`ip` 和 `port`。添加和测试分别生成独立编号。不要从模型、聊天、日志或工具参数接收代理密钥。
2. 调用 `sensitive_input_begin`，添加时 `action=host_add`，测试时 `action=host_test_draft`；`target` 为该 `requestId`，`context={"host": plan}`。请本人核对页面上的名称、描述和服务器地址，并在页面填写代理密钥。提交页面不执行服务器操作。
3. 用 `sensitive_input_status` 核对引用就绪，然后调用 `host_test_draft` 或 `host_add_verified`（添加同时提供 `confirmed=true`），均提供原样 `plan` 与 `inputRef`。测试不保存服务器；测试与添加各需一个用途对应的单次输入引用。将测试返回的 `agentId` 原样填入添加计划的 `expectedAgentId`，再为这个完整计划申请 `host_add` 的受保护输入；`host_add_verified` 强制提供该 ID，提交时服务器重新探测并拒绝不匹配的代理。旧工具 `host_add` 仍允许直接添加、未填写该字段时页面显示“未预先核验”，不能把地址和密钥验证当成先前身份匹配。添加结果以命令与原请求回执为准。

## 编辑或移除

编辑先读 `host_get`，构造完整计划，保留未要求修改的名称、描述、IP 和端口，填写 `hostId`、新的 `requestId` 及读到的 `expectedUpdatedAt`。调用 `host_update` 并确认：保留密钥使用 `credentialAction=keep`，不提供 `inputRef`；替换密钥使用 `credentialAction=replace`，先调用 `sensitive_input_begin`，`action=host_update`、`target=hostId`、`context={"host": plan}`，请本人在页面核对并填写新密钥，再提交同一计划和引用。保存前代理仍会进行连接与身份检查。

移除前展示平台登记名称、主机身份及诊断入口变化，明确不会停止或卸载代理。取得确认后使用 `host_remove`，传 `hostId`、新 `requestId`、从 `host_get` 取得的 `expectedUpdatedAt` 与 `confirmed=true`。修订冲突时重新读取后由用户决定；不要替换为猜测的修订。

每次写入前保存该次 `requestId`。超时、断连或 `effect=unknown` 时用 `host_command_get({"requestId":"原编号"})` 核对已提交回执；回执包括该次名称和描述快照。查不到不证明未执行，也不能重发同一操作或推断操作失败。`operationId` 是审计编号，不提供幂等或替代业务请求编号。受保护引用绑定本人、OAuth 连接、用途、目标和完整计划，五分钟有效且只能使用一次；计划变化须重新申请。

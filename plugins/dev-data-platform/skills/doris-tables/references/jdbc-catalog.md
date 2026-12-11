# JDBC Catalog 与密码

JDBC Catalog 由 Doris FE/BE 访问外部源；首期重点支持 JDBC，不限 MySQL，可按对应 Doris JDBC 驱动支持 MySQL、PostgreSQL、SQL Server、ClickHouse 等。确认源数据库允许的访问、Doris 与源的网络和权限。平台连接允许列表只约束平台到 Doris FE，并不能约束 FE/BE 到外部数据库及驱动地址的出站网络。

常用属性：`type=jdbc`、`user`、`password`、`jdbc_url`、`driver_url`、`driver_class`。驱动文件可为 Doris 支持的预置文件名、所有节点均有的绝对本地路径或可访问的 HTTP(S) URL；应使用受信任且与源版本兼容的驱动，TLS 依 JDBC 驱动和源数据库配置。不要把密码放在 URL、注释或聊天里，也不要声称 Doris 自身必定加密保存 Catalog 凭据。外部系统和驱动可能记录自己的连接信息。

## 受保护输入

创建或替换 Catalog 的 `password` 时，SQL 中使用唯一、完整的字符串字面量占位符：

```sql
CREATE CATALOG `jdbc_sales` PROPERTIES (
  "type" = "jdbc",
  "user" = "sales_reader",
  "password" = '__DATA_PLATFORM_CATALOG_SECRET__',
  "jdbc_url" = "jdbc:mysql://db.example:3306/sales?sslMode=REQUIRED",
  "driver_url" = "mysql-connector-j-8.3.0.jar",
  "driver_class" = "com.mysql.cj.jdbc.Driver"
);
```

上述地址、用户及驱动只作示意，不应用到实际系统。向用户展示整个模板和目标；`'__DATA_PLATFORM_CATALOG_SECRET__'` 不是可直接执行的真实密码。调用 `sensitive_input_begin` 时，使用用途 `doris_catalog_sql`，`target` 为连接 ID，`context.dorisSql` 包含该连接 ID、运行代次、可选主设置修订、Catalog/库上下文与完全一致的 SQL 模板，例如：

```json
{"action":"doris_catalog_sql","target":"<connectionId>","context":{"dorisSql":{"connectionId":"<connectionId>","runtimeGeneration":2,"primaryRevision":3,"catalog":"internal","database":"","sql":"CREATE CATALOG `jdbc_sales` PROPERTIES (\"type\"=\"jdbc\", \"user\"=\"sales_reader\", \"password\"='__DATA_PLATFORM_CATALOG_SECRET__', \"jdbc_url\"=\"jdbc:mysql://db.example:3306/sales\", \"driver_url\"=\"mysql-connector-j-8.3.0.jar\", \"driver_class\"=\"com.mysql.cj.jdbc.Driver\")"}}}
```

让本人打开返回的受保护网页输入密码；查询 `sensitive_input_status` 只确认是否就绪，不能读取密码。用户确认后，生成并保存新的 32 位小写十六进制 `attemptId`，调用 `doris_sql_execute`，传该编号、同一个 SQL、连接、代次、上下文、`confirmed:true` 及 `inputRef`。服务端单次消费引用，在可信内存中编码并重新审查真实语句；输出仍是占位文本，不能复制成包含真实密码的 SQL。当前为避免不同 SQL 模式下的歧义，密码包含反斜杠时拒绝；不要尝试转义绕过。

仅当用户明确需要替换密码时才申请输入。修改 Catalog 的其他属性时保留原密码，不重复提交密码占位符。修改连接参数可能影响已有连接池，实际生效和失败重试应结合 Doris 版本、源账号锁定策略核对。`SHOW CATALOGS` 只返回经过安全筛选的标识和类型等字段；不请求包含密码的 `SHOW CREATE CATALOG` 或 Catalog 属性绕过保护。删除 Catalog 只由用户在页面完成。

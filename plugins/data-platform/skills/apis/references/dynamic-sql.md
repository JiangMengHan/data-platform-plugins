# 数据接口动态 SQL 完整指南

本文面向不熟悉 MyBatis 的使用者和 Agent。编写或审查 `SQL_QUERY` / `SQL_EXECUTE` 模板前先阅读本文；查询/保存/发布的工具字段见[读取与查询定义](read-query.md)，直接写入见[写命令](write-commands.md)。示例表名、字段和数据都是说明用占位，实际使用前必须从已授权连接确认表结构、方言和业务条件。

## 1. 基本概念与第一个模板

SQL 查询接口的 `definitionJSON.sql` 保存 XML 字符串，以 `<select>...</select>` 包住一条查询。`#{参数名}` 不是把参数文字拼进 SQL，而是生成数据库占位符并按顺序绑定参数。接口的 `parameters` 定义输入字段，`responseFields` 定义结果字段；参数名对应字段 `property`。工作台使用原始 SQL 和 `?`，不要将它的写法混入接口 XML。

<!-- dynamic-sql-example: basic -->
```xml
<select>
  SELECT id, amount FROM orders
  WHERE user_id = #{userId}
</select>
```

例如定义参数 `{"property":"userId","fieldType":"NUMBER","required":true}`，请求使用 `paramsJSON` 文本 `{"userId":42}`。MySQL 和 MariaDB 下模板生成的 SQL 类似 `SELECT id, amount FROM orders WHERE user_id = ?`，绑定参数为 `[42]`。SQL Server 使用 `@p1` 等占位符；同一实例跨库查询使用 `数据库.Schema.表`，接口仍需指定当前数据库，具体库表权限由 SQL Server 账号控制。精确小数在支持的方言中还可能生成显式 `CAST`，应以调试结果为准。

写入接口使用 `<insert>`、`<update>` 或 `<delete>` 包住单条对应 DML，并声明相同的 `statementKind`。选择数据库后按其方言写 SQL；模板标签不替代数据库 SQL 的函数、类型或语义。`SQL_QUERY` 实际渲染结果必须通过单条只读查询守卫，`SQL_EXECUTE` 必须通过对应单条 DML 守卫。

例如 `statementKind: "INSERT"`：

<!-- dynamic-sql-example: insert -->
```xml
<insert>
  INSERT INTO users (id, name) VALUES (#{id}, #{name})
</insert>
```

例如 `statementKind: "DELETE"`，其中 `id` 应声明为必填：

<!-- dynamic-sql-example: delete -->
```xml
<delete>
  DELETE FROM users WHERE id = #{id}
</delete>
```

本平台采用提取自 Juice 的受限 XML 内核，基础契约为 `juice-xml-v3`，声明 DATETIME 参数的新查询版本使用 `juice-xml-v4`，**不是完整 MyBatis 或 OGNL**。下面列出的语法才是当前支持范围。不要添加 `resultType`、`parameterType`、`resultMap`、`useGeneratedKeys` 等 MyBatis 属性，也不要假设其他标签、方法或表达式可用。SQL 模板函数与 JOIN 虚拟字段表达式函数、数据库内置 SQL 函数是三套不同能力；`data_api_expression_functions` 查询的是 JOIN 表达式函数，不是模板函数目录。

## 2. 参数、空值与作用域

- 先声明所有接口参数。`fieldType` 支持 `STRING`、`NUMBER`、`BOOLEAN`、`OBJECT`、`DATE`、`DATETIME`；数组另设 `array: true`。未知请求参数会被拒绝。字段 `property` 建议使用 `userId`、`startDate` 这类普通标识符，避免 `true`、`false`、`nil`、`null`、`_parameter` 及不能用点号路径访问的名称。
- 省略、`null`、空白字符串、空数组按未填写处理；有有效默认值时使用默认值，否则必填字段报错。`0` 和 `false` 是已填写的值。`STRING` 会去首尾空白；`NUMBER` 规范化为精确数值；`OBJECT` 可用点号访问对象字段，例如 `#{filter.region}`。数组不能整体作为一个 `#{ids}` 绑定，须用 `foreach` 逐项绑定。
- **SQL_QUERY** 渲染时为每个已声明但未填写的字段提供 `null`，所以可用 `test="status != null"` 判断是否提供。未声明的名字或不存在的对象子字段仍会报输入错误；判断对象子字段前先确保父对象非空且该字段确实存在。
- **SQL_EXECUTE** 渲染时未填写且没有有效默认值的字段可能完全不存在，直接计算 `test="note != null"` 也可能因找不到 `note` 报错。写模板应使用必填参数、有效默认值，或用始终存在的布尔开关先控制分支，再在分支里访问可选值。`&&` 短路也能避免访问未执行的右侧，但前面的开关本身必须存在。示例见第 7 节。
- 条件中的 `null` 和 `nil` 都代表空值。单独写 `test="enabled"` 时 `false` 不成立，单独写 `test="amount"` 时 `0` 不成立；如果要区分“未填写”和 `false` / `0`，查询接口应使用 `!= null`。
- `<bind>` 按出现顺序计算，当前标签内部后续内容可以使用它；嵌套分支、循环和片段中的局部绑定不向外泄漏，内层同名绑定暂时遮蔽外层。`foreach` 的 `item` / `index` 也只在本次循环内部有效。模板输入可通过 `_parameter` 引用整个参数对象，但接口场景建议直接使用声明的参数名。

### DATETIME 参数绑定

- 无前置的数据库查询可用 `data_api_saved_sql_debug` 核对所选版本的 `templateContract`、`dateTimeZone` 和实际参数。旧服务缺少这些字段时不要推断已升级。SQL 调试使用当前语法守卫，时间绑定跟随所选版本。已发布的 v3 保留 RFC3339 偏移，重新选择同一版本不会升级。迁移时另存新版本，检查报表和定时任务引用、边界样本及缓存兼容后再按授权发布。
- v4 的 `SQL_QUERY` 在平台内按 `Asia/Shanghai` 规范化 DATETIME。绑定占位符时先换算到发布时固定的时区，再输出 `YYYY-MM-DD HH:mm:ss` 和可选小数秒。数组、默认值和导入来源使用同一规则。DATE、普通字符串、模板条件、脚本参数、SQL_EXECUTE 和结果列沿用原规则。不要给占位符加引号，也不要对同一时刻重复换算。
- MySQL、MariaDB、Doris 读取连接显式配置的 `time_zone`，ClickHouse 读取 `session_timezone`。未配时及 SQL Server 按 `Asia/Shanghai` 绑定。平台不自动设置数据库会话时区。核实实际会话、DATETIME 的存储约定及 TIMESTAMP 的换算规则，尤其是 UTC 数据、夏令时回拨和小数秒精度。显式时区无法解析时先核对 IANA 名称或 UTC 偏移，不能从 SYSTEM 猜测时区。
- 例如同一时刻 `2026-12-01T00:00:00+08:00` 在北京时间绑定为 `2026-12-01 00:00:00`，在 `+00:00` 绑定为 `2026-11-30 16:00:00`。v3 与 v4、绑定时区不同的发布版不能复用同一 RAW 缓存。

## 3. XML 和 SQL 中的特殊字符

标签、属性必须是合法 XML；SQL 文本中的 `<` 写为 `&lt;`，`<=` 写为 `&lt;=`，`&` 写为 `&amp;`。表达式 `&&` 在 XML 属性中写作 `&amp;&amp;`。也可用 `<![CDATA[ ... ]]>` 包住包含 `<` 的 SQL 文本，但动态标签须放在 CDATA 外面，例如 `<if test="endDate != null"> AND day <![CDATA[ <= ]]> #{endDate}</if>`。

表达式字符串使用双引号；外层 XML 属性可用单引号，例如 `test='status == "PAID"'`。SQL 字符串仍使用数据库的单引号规则。不要把整个 SQL 和动态标签一起放进 CDATA，否则标签会成为普通文本。XML 声明、DOCTYPE、外部实体和外部片段不支持。

`#{...}` 只接受简单名称或对象点路径，不能写 `#{trim(name)}`、`#{items[0]}`，计算值先用 `<bind>`。`#{...}` 位于 SQL 字符串或 SQL 注释内时不会绑定，例如 `name = '#{name}'` 不是参数绑定，应写 `name = #{name}`。`${...}` 文本替换和标识符插值一律不支持；动态表名、列名或排序需要在模板中选择事先写好的固定 SQL 分支。

模板的 SQL 词法使用成对重复引号转义，例如 `'it''s'`；反斜杠转义、`#` 行注释和嵌套块注释不支持。用户输入应始终作为值绑定，不手工拼接或自行加引号。

## 4. 条件与 WHERE

`<if test="表达式">...</if>`：条件成立才输出内容，可嵌套。`<where>...</where>`：内部非空时添加 `WHERE`，并去掉最前面的 `AND ` 或 `OR `（大小写不敏感）；内部为空时不输出任何内容。`AND` / `OR` 后保持普通空格，避免将换行紧跟在关键字后。

<!-- dynamic-sql-example: optional-query -->
```xml
<select>
  SELECT id, status, amount, active FROM orders
  <where>
    <if test="status != null">AND status = #{status}</if>
    <if test="minAmount != null">AND amount &gt;= #{minAmount}</if>
    <if test="active != null">AND active = #{active}</if>
  </where>
</select>
```

声明 `status: STRING`、`minAmount: NUMBER`、`active: BOOLEAN`，均为可选参数。传 `{"status":"PAID","minAmount":0,"active":false}` 时三个条件都会参与，参数依次为 `"PAID"`、`0`、`false`；全部省略时没有 WHERE。业务不允许全表查询时，应配置必填范围或明确的兜底条件，不能靠模板自动补充。

## 5. 多分支与固定排序

`<choose>` 内只放 `<when test="...">` 和至多一个 `<otherwise>`。按出现顺序只执行第一个成立的 `when`；都不成立时执行 `otherwise`，没有 `otherwise` 则输出空内容。`when` / `otherwise` 只能位于 `choose` 内；不要直接在 `choose` 下写 SQL 文本或 `bind`。

<!-- dynamic-sql-example: choose-sort -->
```xml
<select>
  SELECT id, amount, created_at FROM orders
  <choose>
    <when test='sort == "amount"'>ORDER BY amount DESC</when>
    <when test='sort == "id"'>ORDER BY id DESC</when>
    <otherwise>ORDER BY created_at DESC</otherwise>
  </choose>
</select>
```

`sort` 声明为可选 `STRING`。输入 `"amount"`、`"id"` 选择已写死的 SQL，其他值或未填写走默认分支；参数值不会变成 SQL 标识符。这种枚举分支也适用于已授权的固定表名或列名，但每个分支最终仍须通过 SQL 守卫和数据库权限检查。

## 6. 数组与 foreach

`<foreach collection="路径" item="变量" ...>...</foreach>` 遍历数组。常用属性：

| 属性 | 作用 |
| --- | --- |
| `collection` | 数组参数或已有 `bind` 变量的点路径；不能直接写 `split(...)` 表达式。省略时默认 `_parameter`，但接口参数整体为对象，接口模板应明确填写数组路径 |
| `item` | 必填，当前元素的单个标识符变量名 |
| `index` | 可选，当前元素从 0 开始的序号；须为单个标识符且与 `item` 不同 |
| `open` / `close` | 非空数组整体的前缀 / 后缀，例如 `(` 和 `)` |
| `separator` | 每两个数组元素之间的分隔符，例如 `,` |

<!-- dynamic-sql-example: foreach -->
```xml
<select>
  SELECT id, name FROM users
  <where>
    <choose>
      <when test="ids != null">
        AND id IN
        <foreach collection="ids" item="id" open="(" close=")" separator=",">#{id}</foreach>
      </when>
      <otherwise>AND 1 = 0</otherwise>
    </choose>
  </where>
</select>
```

声明 `ids` 为可选 `NUMBER` 数组；`[101,102]` 生成 `IN (?,?)` 和两个绑定值。省略、`null` 或空数组按未填写处理，走 `1 = 0`；若字段设置为必填则先返回必填错误。这个兜底用于明确“不提供 ID 时不返回数据”的业务场景，其他业务应按其约定决定空值含义。

循环只接受数组，不遍历对象/map；对象数组可在循环体使用 `#{item.id}` 等已存在的子字段。空数组本身不输出 `open`、`close`、分隔符或内容，因此不要在数组可能为空时单独输出 `IN`。每个数组元素都会产生一个分隔位置；不要在循环体仅用 `<if>` 跳过元素来期望自动移除分隔符。绑定数组整体、访问缺失集合或对非数组循环都会失败。

## 7. 更新字段：set、trim 和写入参数

`<set>` 在内部有内容时添加 `SET`，并移除末尾一个逗号；内部为空时不输出任何内容。写入时应在业务校验中保证至少有一个更新字段，并使用固定且充分的 `WHERE`。

<!-- dynamic-sql-example: update -->
```xml
<update>
  UPDATE users
  <set>
    <if test="changeName">name = #{name},</if>
    <if test="changeEnabled">enabled = #{enabled},</if>
  </set>
  WHERE id = #{id}
</update>
```

配置 `id: NUMBER` 必填；`changeName`、`changeEnabled` 为 `BOOLEAN` 且使用有效默认值 `false`；`name: STRING`、`enabled: BOOLEAN` 可选。每个开关为 `true` 时必须提供相应值；`enabled: false` 仍是有效值。比如 `{"id":1,"changeEnabled":true,"enabled":false}` 不会访问缺失的 `name`，并绑定 `[false, 1]`。两个开关都为 `false` 会生成缺少 SET 的无效 SQL，调用方须先拒绝该请求。

`<trim>` 是更通用的组合器：内部结果非空时，可用 `prefix` / `suffix` 添加前后文字；`prefixOverrides` / `suffixOverrides` 用 `|` 分隔要剥离的候选前后缀。

<!-- dynamic-sql-example: trim-node -->
```xml
<select>
  SELECT id, status FROM orders
  <trim prefix="WHERE" prefixOverrides="AND|OR">
    <if test="status != null">AND status = #{status}</if>
  </trim>
</select>
```

`trim` 的前后缀覆盖按**大小写敏感的文本前缀/后缀**匹配，不是 SQL 单词匹配；避免让覆盖项误匹配其他文字。`where` 和 `set` 有各自的专门处理，不应假定与任意 `trim` 配置完全相同。

## 8. bind 和常见字符串场景

`<bind name="变量名" value="表达式"/>` 创建局部变量；`name` 和 `value` 必填，`name` 必须是单个标识符，标签内部不能再包含内容。它不直接输出 SQL，之后可以通过 `#{变量名}` 绑定标量，或将数组变量交给 `foreach`。字符串 `+` 只用于连接字符串，不是数值加法。

<!-- dynamic-sql-example: bind-like -->
```xml
<select>
  SELECT id, name FROM users
  <where>
    <if test="keyword != null">
      <bind name="pattern" value='"%" + keyword + "%"'/>
      AND name LIKE #{pattern}
    </if>
  </where>
</select>
```

`keyword` 为可选 `STRING`；例如 `"cat"` 绑定 `"%cat%"`。这是参数绑定，输入不会变成 SQL 代码，但输入中的 `%` / `_` 仍是 SQL LIKE 通配符；若业务要求字面匹配，须按所选数据库方言处理转义。

逗号分隔字符串可以先 `split` 再循环；`collection` 只能写路径，不能直接写函数调用。

<!-- dynamic-sql-example: split-foreach -->
```xml
<select>
  SELECT id, name FROM users
  <where>
    <if test="namesText != null">
      <bind name="names" value='split(namesText, ",")'/>
      AND name IN
      <foreach collection="names" item="name" open="(" close=")" separator=",">#{name}</foreach>
    </if>
  </where>
</select>
```

`namesText` 为可选 `STRING`，`"Alice,Bob"` 生成两个绑定值。`split` 不会自动去除每一项空白，并保留连续或首尾分隔产生的空项；如果这些项不符合业务要求，须在提交前校验输入。查询接口用 `namesText != null` 先避开未填写值；写接口需遵守第 2、7 节的缺失参数规则。

## 9. mapper、sql 片段与 include

通常直接使用单个 `<select>` / DML 标签即可。需要复用片段时，可以使用一个 `<mapper namespace="名称">`，其中定义带唯一 `id` 的 `<sql>` 片段和**恰好一条** `select`、`insert`、`update` 或 `delete` 语句。语句的 `id` 可省略；`mapper` 的 `namespace` 和 `sql` 的 `id` 必填。

<!-- dynamic-sql-example: include -->
```xml
<mapper namespace="example">
  <sql id="columns">id, name</sql>
  <sql id="statusFilter">
    <if test="status != null">AND status = #{status}</if>
  </sql>
  <select id="query">
    SELECT <include refid="columns"/> FROM users
    <where><include refid="statusFilter"/></where>
  </select>
</mapper>
```

`include` 的 `refid` 必须是固定片段名，可引用同一 mapper 的片段；片段内容可含支持的动态标签。不能引用其他文件或网络资源、不能给 `include` 添加 `<property>`，循环引用或不存在的片段会被拒绝。多条语句、XML 命名空间及未列出的标签或属性也会被拒绝。

## 10. 表达式与全部模板函数

`if` / `when` 的 `test` 和 `bind` 的 `value` 使用受限表达式，可使用名称、对象点路径、括号、数值/双引号字符串/`true`/`false`/`null`/`nil`、`!`、一元 `+`/`-`、比较 `== != < <= > >=`、逻辑 `&& ||`，以及字符串连接 `+`。XML 中 `<` 和 `&&` 分别写 `&lt;` 和 `&amp;&amp;`。逻辑运算短路。空值、`false`、数值零、空字符串、空数组、空对象作为条件均为假；非空值按类型判断。

比较两个字符串采用字典序，例如 `"2" > "10"`；比较精确数值或数值字符串请使用下面的 `num*` 函数。不要对数组/对象做普通大小比较，也不要使用 `and` / `or`、数组下标、方法调用、反射、构造器、赋值、乘除或数值二元加减。函数名大小写敏感，只能调用下表列出的函数；数据库 SQL 函数应写在 SQL 文本中，由所选数据库执行。

| 模板函数 | 参数和结果 | 示例与边界 |
| --- | --- | --- |
| `len(x)` | 1 个字符串、数组或对象；返回长度 | 字符串按 **UTF-8 字节数**，`len("中文") == 6`；数组为元素数，对象为键数；不接受 `null`、数值或布尔值 |
| `contains(text, part)` | 2 个字符串；返回布尔值 | 字面子串、区分大小写，不是正则；空子串返回 `true` |
| `trim(text)` | 1 个字符串；返回字符串 | 去除首尾 Unicode 空白，不改变中间空白 |
| `split(text, separator)` | 2 个字符串；返回数组 | 字面分隔，保留空项，不逐项 trim；无匹配返回单项数组；空分隔符按 Unicode 码点拆分 |
| `numEq(a, b)` | 2 个数值或合法数值字符串；精确比较相等 | `numEq("1.00", 1)` 为 `true` |
| `numNe(a, b)` | 同上；精确比较不相等 | `numNe("1.00", 2)` 为 `true` |
| `numLt(a, b)` | 同上；精确比较小于 | `numLt("2", "10")` 为 `true` |
| `numLe(a, b)` | 同上；精确比较小于等于 | 相等也返回 `true` |
| `numGt(a, b)` | 同上；精确比较大于 | 第一个值大于第二个值时返回 `true` |
| `numGe(a, b)` | 同上；精确比较大于等于 | 相等也返回 `true` |

字符串函数严格要求字符串，`null`、缺失参数及错误类型不会自动转换；`num*` 不接受 `null` 或布尔值，数值字符串须是合法数字文本。函数参数个数不对在编译时失败，类型或缺失在渲染时失败。可用嵌套调用，如 `contains(trim(keyword), "VIP")`、`len(split(namesText, ","))`；先处理可选值。

下面的查询示例在判断数值和调用字符串函数前，先通过短路跳过未填写的已声明参数。`minAmount` 为可选 `NUMBER`，`searchText` 为可选 `STRING`：

<!-- dynamic-sql-example: function-conditions -->
```xml
<select>
  SELECT id, amount, category FROM orders
  <where>
    <if test="minAmount != null &amp;&amp; numGt(minAmount, 0)">
      AND amount &gt;= #{minAmount}
    </if>
    <if test='searchText != null &amp;&amp; contains(trim(searchText), "VIP")'>
      AND category = 'VIP'
    </if>
  </where>
</select>
```

`split("a,,b,", ",")` 为 `["a", "", "b", ""]`；`split("", ",")` 为 `[""]`；`split("", "")` 为 `[]`；`split("中文😀", "")` 为 `["中", "文", "😀"]`。得到的数组不能整体放进 `#{...}`，需要 `bind` 后逐项 `foreach`。

## 11. 限制、调试与交付检查

- 所有模板受资源预算约束。当前默认上限包括模板 64 KiB、解析节点 4096、深度 64、输入节点 20000、集合 10000 项、输入和生成文本各 1 MiB、绑定参数 10000、渲染步骤 100000；具体调用或数据库可能采用更小限制。`trim` / `split` 中间字符串与字符串拼接共享累计字节预算，`split` 生成的集合项共享累计数量预算。
- `DATE_SPLIT` 缓存有额外的日期范围、查询形状和模板约束，不等同于普通查询模板：必须能证明起止参数构成必选闭区间；该策略目前不接 `bind` / `include` / `mapper`。具体配置见[结果处理与缓存](processing.md)及实际服务端校验。
- 保存只追加版本，发布另行切换。含 [preQuery](pre-query.md) 时用 `data_api_saved_query` 按对外参数验证完整查询。无前置的数据库 `SQL_QUERY` 在保存后使用 `data_api_saved_sql_debug` 传明确的 `versionId` 和代表性 `paramsJSON`，检查生成 SQL、绑定顺序和每个分支；然后用已保存版本查询验证完整 `FINAL`。调试不能预览未保存配置，也不支持 `SQL_EXECUTE`。
- SQL 查询性能分析可选择 `EXPLAIN_ONLY`；`PROFILE` 会实际执行查询，须用户明确选择并设置 `confirmExecution`。写接口根据已授权范围及[写入流程](write-commands.md)处理；不要通过直接执行 DML 来绕过命令入口。
- 至少检查必填、可选缺失、`0`、`false`、空数组、每个 `choose` 分支、包含特殊字符的字符串和预期 SQL 方言；确认动态写入的 WHERE 与影响范围。渲染或守卫成功不等于数据库执行成功，未做真实数据库验证时应如实说明。
- 旧 `juice-xml-v2` SQL 发布与当前 v3 契约不匹配：先保存为新版本，再显式发布，固定版本依赖也需更新；不能自动改写旧发布或重放已受理的命令。模板函数由可信后端注册表维护，不能在请求或页面中自行注册。

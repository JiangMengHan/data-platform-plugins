# 面板运行时和 HTML

面板 HTML 在独立 `sandbox="allow-scripts"` iframe 中运行。平台按需提供带模板编译的 Vue、Element Plus 中文组件和 ECharts，不需要 CDN 或 import；使用 `panel.mount('#app', options)` 注册组件并创建应用。普通 HTML、`<style>` 和 `<script>` 可用；DOM 模板中的组件使用小写连字符和完整结束标签。不支持直接编译 `.vue`、`<script setup>`、TypeScript 或任意第三方包。iframe 不接收宿主 Cookie、令牌或数据库凭据，但它不是阻止作者泄露其已获数据或限制脚本 CPU/内存的安全沙箱。

- `panel.query(apiId, params)` 返回已声明查询绑定的 FINAL；`panel.queryText(apiId, paramsJSON)` 返回原始 JSON 文本。表格查询通常有 `rows`，`FIXED_DATA` 保留自己的 JSON 形状。
- `panel.parseJSON(text)` 和 `panel.stringifyJSON(value)` 保留 JSON 数值原文；数值作为无损对象使用，字符串保持字符串。大整数、精确小数或嵌套数值应使用精确 JSON 文本，不能先经过 JS `Number`；图表只按需转成近似浮点数。
- `panel.execute(apiId, paramsOrItems)` 返回解析后的结果；`panel.executeText(apiId, paramsOrItemsJSON)` 返回结果 JSON 文本。对象是单条参数，顶层数组是批次。执行前宿主会显示接口名称、实际操作类型和批次数并要求人确认；只查看预览时不要发起这些调用。`preview` 选择面板版本，即使在预览中，确认后仍会实际写库。用户取消产生 `panel_cancelled`。提交中宿主按接口防止并发写入。响应丢失时按原尝试查询一次回执。若仅恢复了成功证据，返回 `recovered:true` 且影响行数为 null。仍无法证明写入效果时，面板应明确提示操作失败及可能已生效，不能自动重试。
- `panel.canWrite`、`panel.meta()` 提供当前面板的安全元信息；`panel.message` 提供 iframe 内的普通提示。可用 `<dp-chart :option="option" height="320px"></dp-chart>`，或使用 `window.echarts` / `panel.echarts` 自行管理图表。
- `await panel.exportExcel({name, columns, rows, summary})` 将面板已有数据交给浏览器宿主生成并下载 `.xlsx`；`name` 可省略，`columns` 为 `[{property:'字段键',name:'表头'}]`（`name` 可省略），`rows` 为按字段键取值的对象数组，`summary` 可省略或使用 `{label,values}`。可直接使用查询结果的 `columns`、`rows` 和 `summary`，也可提供符合此结构的派生数据；不要传接口 ID 或重新查询。数据不发往后端，面板导出不会产生服务端导出审计。函数成功表示已发起下载，不代表用户已保存。

导出最多 8 MiB JSON、200 列、20,000 行、100 万个单元格（合计行计入），单元格文本最多 32,767 字符；超限或结构无效时拒绝，不截断。单元格按文本写入以保留精确数值并避免公式执行；原先已转成 `Number` 的精度无法恢复。单个表格或图表使用对应数据和表头，默认导出完整筛选结果而非仅当前分页。界面与表单的默认规则见[面板界面](panel-ui.md)。

示例中的接口 ID 是占位值，须替换为已选接口的真实 ID；查询字段、写参数及其含义须先由真实接口契约确定：

```html
<div id="app">
  <el-button :loading="loading" @click="load">刷新</el-button>
  <el-button type="primary" :disabled="!canWrite || writing" :loading="writing" @click="add">新增</el-button>
  <el-table :data="rows">
    <el-table-column prop="day" label="日期"></el-table-column>
    <el-table-column prop="amount" label="金额"></el-table-column>
  </el-table>
  <el-button :disabled="!rows.length || loading || loadFailed || exporting" :loading="exporting" @click="exportRows">导出表格 Excel</el-button>
  <dp-chart :option="chart" height="320px"></dp-chart>
  <el-button :disabled="!rows.length || loading || loadFailed || exporting" :loading="exporting" @click="exportRows">导出趋势图数据 Excel</el-button>
</div>
<script>
panel.mount('#app', {
  data() { return { rows: [], chart: {}, canWrite: panel.canWrite, writing: false, loading: false, loadFailed: false, exporting: false } },
  mounted() { this.load() },
  methods: {
    async load() {
      this.loading = true
      this.loadFailed = false
      try {
        const result = await panel.query('11111111111111111111111111111111', {})
        this.rows = result.rows
        this.chart = { xAxis: { type: 'category', data: this.rows.map(r => r.day) },
          yAxis: { type: 'value' }, series: [{ type: 'line', data: this.rows.map(r => Number(r.amount)) }] }
      } catch { this.loadFailed = true; panel.message.error('查询失败') }
      finally { this.loading = false }
    },
    async exportRows() {
      this.exporting = true
      try {
        await panel.exportExcel({ name: '示例数据', columns: [
          { property: 'day', name: '日期' }, { property: 'amount', name: '金额' }
        ], rows: this.rows })
      } catch (error) { panel.message.error(error.message || '导出失败') }
      finally { this.exporting = false }
    },
    async add() {
      if (!this.canWrite || this.writing) return
      this.writing = true
      try {
        await panel.execute('22222222222222222222222222222222', { name: '示例' })
        panel.message.success('新增成功')
      } catch (error) {
        if (error.code === 'panel_cancelled') return
        if (error.effect === 'unknown') {
          panel.message.error('请求失败，写入可能已生效，请先检查数据，勿重复提交')
          return
        }
        if (error.effect !== 'applied') {
          panel.message.error('新增失败')
          return
        }
        panel.message.warning('写入已完成，响应不完整')
      } finally { this.writing = false }
      await this.load()
    }
  }
})
</script>
```

弹层限制在 iframe 内；关闭面板会取消可取消的查询，不能撤回已提交写入。提交期间防止重复点击。响应丢失时按原面板、版本、接口与尝试号查原回执，关闭弹层或刷新页面都不重发。严格的宿主 CSP 可能阻止模板编译，`srcdoc` 无法放宽继承策略；运行与视觉交互以实际部署和用户验收为准。

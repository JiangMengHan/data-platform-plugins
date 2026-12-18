import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { runInNewContext } from 'node:vm'
import test from 'node:test'
import { compile } from 'vue'

const reference = name => readFileSync(new URL(`../plugins/data-platform/skills/reports/references/${name}`, import.meta.url), 'utf8')
const htmlExample = text => text.match(/```html\n([\s\S]*?)\n```/u)?.[1]

test('plugin panel example queries data and exports the same chart and table data', async () => {
  const html=htmlExample(reference('panel-runtime.md'))
  assert.ok(html)
  const template=html.slice(0,html.indexOf('<script>'))
  assert.equal((template.match(/@click="exportRows"/gu) ?? []).length,2)
  assert.equal(typeof compile(template),'function')
  const script=html.match(/<script>([\s\S]*?)<\/script>/u)?.[1]
  let options, exported
  const rows=[{day:'2026-11-04',amount:'9007199254740993.123456789'}]
  const panel={canWrite:true,mount:(_selector,value) => {options=value},query:async () => ({rows}),exportExcel:async value => {exported=value},message:{error:message => {throw Error(message)}}}
  runInNewContext(script,{panel})
  const state=options.data()
  for(const [name,method] of Object.entries(options.methods))state[name]=method.bind(state)
  await state.load();await state.exportRows()
  assert.equal(exported.rows,rows);assert.equal(exported.columns[0].property,'day');assert.equal(exported.columns[1].property,'amount')
  assert.equal(exported.rows[0].amount,'9007199254740993.123456789');assert.equal(state.loading,false);assert.equal(state.exporting,false)
})

test('plugin date-range example is a valid single datetimerange component', () => {
  const html=htmlExample(reference('panel-ui.md'))
  assert.ok(html)
  assert.equal((html.match(/<el-date-picker\b/gu) ?? []).length,1)
  assert.match(html,/type="datetimerange"/u)
  assert.equal(typeof compile(html),'function')
})

test('a missing write receipt is reported once and never resubmitted by the panel', async () => {
  const html = htmlExample(reference('panel-runtime.md'))
  const script = html.match(/<script>([\s\S]*?)<\/script>/u)?.[1]
  let options, writes = 0, refreshes = 0
  const notices = []
  const panel = {
    canWrite: true,
    mount: (_selector, value) => { options = value },
    execute: async () => { writes++; throw { effect: 'unknown' } },
    message: { error: text => notices.push(text) },
  }
  runInNewContext(script, { panel })
  const state = { ...options.data(), load: async () => { refreshes++ } }
  const add = options.methods.add.bind(state)
  await Promise.all([add(), add()])
  assert.equal(writes, 1)
  assert.equal(refreshes, 0)
  assert.equal(state.writing, false)
  assert.equal(notices.length, 1)
  assert.match(notices[0], /可能已生效/u)
  assert.match(notices[0], /勿重复提交/u)
  panel.execute = async () => { writes++; return { success: true, recovered: true, affectedRows: null } }
  panel.message.success = text => notices.push(text)
  await add()
  assert.equal(writes, 2)
  assert.equal(refreshes, 1)
  assert.equal(notices.length, 2)
})

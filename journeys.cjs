// Tokens arrive on stdin and are scoped to a fresh context per QA user.
const fs = require('node:fs')
const assert = require('node:assert/strict')
const { chromium } = require(process.argv[2])
const args = JSON.parse(fs.readFileSync(0, 'utf8'))
const base = 'http://127.0.0.1:18080'
const button = (scope, name) => scope.getByRole('button', { name, exact: true })

async function run(browser, a) {
  const { action, oid, did, note, width = 1366 } = a
  const order = '/orders/' + oid
  const result = { action }
  async function visit(role, path) {
    const page = await browser.newPage({ viewport: { width, height: 900 }, serviceWorkers: 'block' })
    page.setDefaultTimeout(9000)
    page.on('pageerror', e => console.error(e.message))
    await page.route('**/*', route => {
      if (new URL(route.request().url()).origin !== base) return route.abort()
      return a.mock ? a.mock(route, role) : route.continue()
    })
    await page.addInitScript(token => localStorage.setItem('campushub_access_token', token), a[role] || 'fixture')
    await page.goto(base + path)
    return page
  }
  async function submit(page, label, path, status = 200) {
    const [res] = await Promise.all([
      page.waitForResponse(r => r.url() === base + '/api/v1' + path && r.request().method() === 'POST'),
      button(page, label).click()
    ])
    assert.equal(res.status(), status, path)
    return res
  }
  if (action === 'visibility' && a.mock) {
    const p = await visit('buyer', order)
    await p.getByRole('heading', { name:'Chi tiết đơn hàng', exact:true }).waitFor()
    assert.equal(await button(p, 'Hủy đơn hàng').count(), 0, a.state)
  } else if (action === 'confirm') {
    const p = await visit('seller', order)
    await button(p, 'Đồ nguyên vẹn').click()
    await submit(p, 'Xác nhận quyết toán', order + '/confirm-return-condition')
    await p.getByText(/Đã quyết toán •/).waitFor()
  } else if (action === 'cancel') {
    const p = await visit('buyer', order)
    await button(p, 'Hủy đơn hàng').click()
    result.status = (await (await submit(p, 'Xác nhận hủy', order + '/cancel')).json()).status
    assert.equal(result.status, 'CANCELLED')
  } else if (action === 'completed') {
    const p = await visit('buyer', order)
    await p.getByText('Hoàn tất giao dịch', { exact: true }).waitFor()
    assert.equal(await button(p, 'Hủy đơn hàng').count(), 0)
  } else if (action === 'late') {
    const p = await visit('buyer', order)
    await button(p, 'Báo cáo sự cố / Khiếu nại đơn này').click()
    await p.locator('select:has(option[value="DAMAGED_ITEM"])').selectOption('DAMAGED_ITEM')
    await p.getByPlaceholder(/Mô tả cụ thể/).fill(note)
    const data = await (await submit(p, 'Gửi Khiếu Nại', order + '/disputes', 201)).json()
    assert.equal(data.status, 'RECONCILIATION_REQUIRED')
    result.did = data.id
    result.note = note
  } else if (action === 'reconcile') {
    for (const role of ['maker', 'reviewer']) {
      const p = await visit(role, '/admin/disputes')
      await p.getByLabel('Trạng thái', { exact: true }).selectOption('RECONCILIATION_REQUIRED')
      const row = p.locator('article').filter({ hasText: note })
      const approve = role === 'reviewer'
      await button(row, approve ? 'Kiểm tra đề xuất' : 'Lập đề xuất').click()
      await p.locator('dialog[open] textarea').fill('QA xác minh sau quyết toán')
      const res = await submit(p, approve ? 'Duyệt và áp dụng' : 'Gửi đề xuất duyệt',
        '/admin/disputes/' + did + (approve ? '/decisions' : '/proposals'))
      assert.equal((await res.json()).status, approve ? 'RECONCILED' : 'RECONCILIATION_REQUIRED')
    }
  } else if (action === 'evidence') {
    let png
    for (const role of ['buyer', 'seller', 'reviewer']) {
      const admin = role === 'reviewer'
      const p = await visit(role, admin ? '/admin/disputes' : order)
      const scope = admin ? p.locator('article').filter({ hasText: note }) : p
      await scope.locator('summary').filter({ hasText: 'Trao đổi và bằng chứng' }).click()
      if (role === 'buyer') {
        png = await p.locator('summary').filter({ hasText: 'Trao đổi và bằng chứng' }).screenshot()
        await p.getByLabel('Giải trình', { exact: true }).fill('QA ảnh minh chứng')
        await p.locator('input[name=image]').setInputFiles({ name: 'qa.png', mimeType: 'image/png', buffer: png })
        await submit(p, 'Gửi bổ sung', '/disputes/' + did + '/evidence')
      }
      const [download] = await Promise.all([p.waitForEvent('download'), button(scope, 'Tải ảnh').click()])
      assert.ok(fs.readFileSync(await download.path()).equals(png), 'Ảnh tải về khác ảnh gửi')
    }
  } else throw Error('Unknown action')
  for (const context of browser.contexts()) await context.close()
  return result
}

async function main() {
  const browser = await chromium.launch({ channel: 'chrome' })
  try {
    const result = args.dist ? await require('./journeys-fixture.cjs')(browser, run, args) : await run(browser, args)
    console.log(JSON.stringify(result))
  } finally {
    await browser.close()
  }
}
main().catch(e => { console.error(e); process.exitCode = 1 })

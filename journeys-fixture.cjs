// Fulfill every request locally. No Docker, QA accounts or payment calls.
const path = require('node:path')
const assert = require('node:assert/strict')

module.exports = async function offline(browser, run, {dist, width}) {
  const now = new Date().toISOString()
  const order = {id: 1, orderNumber: 'QA001', productTitle: 'QA', productId: 1, buyerUsername: 'buyer',
    sellerUsername: 'seller', status: 'COMPLETED', paymentStatus: 'PAID', orderType: 'RENTAL',
    createdAt: now, inspectionDeadline: new Date(Date.now()+3600000).toISOString(),
    totalAmount: 110000, depositAmount: 50000, price: 60000, rentalDurationDays: 3}
  const note = 'QA kiểm tra sau quyết toán'
  let dispute, image
  const mock = async (route, role) => {
    const req = route.request()
    const url = new URL(req.url())
    const key = url.pathname.replace(/^\/api\/v1/, '')
    if (!url.pathname.startsWith('/api/')) {
      if (req.resourceType() !== 'document' && !key.startsWith('/assets/')) return route.abort()
      const file = key.startsWith('/assets/') ? key.slice(1) : 'index.html'
      if (file.includes('..')) return route.abort()
      return route.fulfill({path: path.join(dist, file)})
    }
    const reply = (json, status = 200) => route.fulfill({json, status})
    const admin = ['maker','reviewer'].includes(role)
    const userRole = admin ? 'ADMIN' : 'USER'
    if (req.method() === 'POST') {
      if (key === '/orders/1/confirm-return-condition' && role === 'seller') {
        order.inspectionClosedAt = now
        return reply({})
      }
      if (key === '/orders/1/cancel' && role === 'buyer') return reply({...order,status:'CANCELLED'})
      if (key === '/orders/1/disputes' && req.postDataJSON().description === note && req.postDataJSON().reason === 'DAMAGED_ITEM') {
        dispute = {id:2, orderId:1, orderNumber:'QA001', description:note, createdAt:now,
          orderStatus:'COMPLETED', orderType:'RENTAL', status:'RECONCILIATION_REQUIRED', depositAmount:50000}
        return reply(dispute,201)
      }
      if (key === '/admin/disputes/2/proposals' && role === 'maker' && req.postDataJSON().resolution === 'RECONCILED') {
        Object.assign(dispute,{proposalBy:role,proposalVersion:1,proposalResolution:'RECONCILED'})
        return reply(dispute)
      }
      if (key === '/admin/disputes/2/decisions' && role === 'reviewer' && req.postDataJSON().approve && req.postDataJSON().version === 1) {
        dispute.status = 'RECONCILED'
        return reply(dispute)
      }
      if (key === '/disputes/2/evidence' && role === 'buyer' && req.headers()['idempotency-key']) {
        const body = req.postDataBuffer()
        const start = body.indexOf(Buffer.from('89504e470d0a1a0a','hex'))
        const end = body.indexOf(Buffer.from('49454e44ae426082','hex'), start)
        if (start < 0 || end < start) return reply({},422)
        image = body.subarray(start,end+8)
        return reply({id:3})
      }
      return reply({},400)
    }
    if (key === '/auth/me') return reply({username:role,fullName:role,role:userRole,identityVerified:true,
      authorities:[{authority:'ROLE_'+userRole}]})
    if (key === '/orders/1') return reply(order)
    if (key === '/orders/1/disputes') return reply(dispute ? [dispute] : [])
    if (key === '/orders/1/reviews') return reply([])
    if (key === '/admin/disputes') return reply({content:dispute.status === url.searchParams.get('status') ? [dispute] : [],totalPages:1})
    if (key === '/disputes/2/evidence') return reply(image ? [{id:3,mediaType:'image/png',author:'buyer',body:'QA',recordedAt:now}] : [])
    if (key === '/disputes/2/evidence/3') return route.fulfill({body:image,contentType:'image/png'})
    return reply([])
  }
  const passed = []
  for (const action of ['confirm','late','reconcile','evidence','cancel','completed']) {
    if (action === 'evidence') {
      assert.equal(dispute.status,'RECONCILED')
      dispute = {...dispute,status:'OPEN',proposalBy:null}
      delete order.inspectionClosedAt
    }
    if (action === 'cancel') {
      dispute = null
      Object.assign(order,{orderType:'PURCHASE',status:'PENDING_SELLER',depositAmount:0,totalAmount:100000})
    }
    if (action === 'completed') order.status = 'COMPLETED'
    try {
      await run(browser,{action,oid:1,did:2,width,note:action === 'evidence' ? order.orderNumber : note,mock})
    } catch (e) {
      console.error(action, (await browser.contexts().at(-1).pages()[0].locator('body').innerText()).slice(-500))
      throw e
    }
    passed.push(action)
  }
  for (const state of ['AWAITING_DEPOSIT','READY_FOR_PICKUP','RENTING','AWAITING_RETURN_DEPOSIT',
                       'READY_FOR_RETURN_PICKUP','CANCELLED','REJECTED','EXPIRED']) {
    order.status = state
    order.orderType = state.includes('RETURN') || state === 'RENTING' ? 'RENTAL' : 'PURCHASE'
    await run(browser,{action:'visibility',state,oid:1,width,mock})
    passed.push(state)
  }
  return {width,passed}
}

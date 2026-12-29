"""Browser sweep against the isolated QA project. No demo identities."""
import json
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright
from check_qa import BASE, RUN, account, api, rows, sql
from check_rental import expect

def screen(browser, token, paths, results):
    p = browser.new_page(service_workers="block", reduced_motion="reduce")
    p.set_default_timeout(10000)
    p.add_init_script("localStorage.setItem('campushub_access_token',"+json.dumps(token)+")")
    p.route("**/*",lambda r: r.continue_() if r.request.url.startswith(BASE+"/") else r.abort())
    errors = []
    p.on("pageerror", lambda err: errors.append(type(err).__name__))
    for path in paths:
        errors.clear()
        p.goto(BASE+path)
        p.wait_for_timeout(800)
        for width in [375,768,1024,1440]:
            p.set_viewport_size({"width":width,"height":850})
            p.wait_for_timeout(240)
            metrics = p.evaluate("""() => {
              const body = document.body.innerText
              const overflow = document.documentElement.scrollWidth-innerWidth
              const wide = overflow > 1 ? [...document.querySelectorAll('main *')].filter(
                e=>e.getBoundingClientRect().right > innerWidth+1).slice(0,4).map(e=>e.tagName+'.'+String(e.className).slice(0,40)) : []
              return {overflow,wide,failed:body.includes('Đã xảy ra lỗi không mong muốn') || body.trim().length < 15}
            }""")
            ok = (metrics['overflow']<2 and not metrics['failed'] and not errors
                  and urlsplit(p.url).path == path)
            results.append(dict(path=path,width=width,ok=ok,errors=list(errors),**metrics))
            if not ok:
                print("CHECK",results[-1],urlsplit(p.url).path,flush=True)
    return p

def exercise(browser, ids, results):
    assert sql("select current_database()") == "campushub_qa"
    login = {}
    member = account("Screen", login_fixture=login)
    admin = account("Reviewer",qa_admin_ids=ids)
    uid = int(sql(f"select id from users where username='qa{RUN}Screen'"))
    locker = int(sql("select id from lockers where status='ACTIVE' order by id limit 1"))
    category = api("Danh mục","GET","categories")[0]["id"]
    product = api("Đăng tin QA","POST","products",201,member,dict(categoryId=category,price=100000,
                  title="QA Screen "+RUN,listingType="SALE",lockerId=locker))
    pid = int(product["id"])
    path = f"products/{pid}"
    expect("Tin tự xuất bản", "status","ACTIVE",product["status"])
    try:
        screen(browser,member,["/","/marketplace",f"/marketplace/{pid}","/about-guide","/dashboard",
              "/profile","/wallet","/marketplace/new",f"/marketplace/edit/{pid}",
              "/marketplace/my-listings","/offers","/orders/buying","/orders/selling","/verify-identity"],results)
    finally:
        api("Ẩn tin thử","PATCH",path+"/status",200,member,dict(status="HIDDEN",version=product["version"]))
        api("Tin ẩn không công khai","GET",path,404)
    p = screen(browser,admin,["/admin/dashboard","/admin/audit","/admin/payouts","/admin/disputes",
          "/admin/lockers","/admin/lockers/new",f"/admin/lockers/edit/{locker}",f"/admin/lockers/{locker}","/admin/users"],results)
    search = p.locator('input[name=search]')
    search.fill("qa"+RUN+"Screen")
    search.press("Enter")
    row = p.locator("tr").filter(has_text="qa"+RUN+"Screen")
    for label,status,code in [("Khóa tài khoản","LOCKED",401),("Mở khóa","ACTIVE",401)]:
        row.get_by_role("button",name=label,exact=True).click()
        p.locator("textarea:visible").fill("QA kiểm tra trạng thái "+RUN)
        with p.expect_response(lambda r:r.url.endswith(f"/admin/users/{uid}/status") and r.request.method=="PATCH") as event:
            p.get_by_role("button",name="Xác nhận thay đổi").click()
        expect(label,"HTTP",200,event.value.status)
        expect(label,"PostgreSQL",status,sql(f"select status from users where id={uid}"))
        api("Phiên cũ vẫn bị thu hồi","GET","users/me",code,member)
    fresh = api("Đăng nhập lại sau mở khóa","POST","auth/login",200,body=login)["accessToken"]
    api("Phiên mới hoạt động","GET","users/me",200,fresh)

if __name__=="__main__":
    ids,results=[],[]
    try:
        with sync_playwright() as pw:
            browser=pw.chromium.launch(channel="chrome")
            screen(browser,"",["/login","/register","/forgot-password","/reset-password","/verify-email","/kiosk","/smart-locker"],results)
            exercise(browser,ids,results)
            browser.close()
    finally:
        if ids:
            sql(f"update users set role='USER',status='LOCKED' where id={ids[0]} and username='qa{RUN}Reviewer' and current_database()='campushub_qa'")
        Path("qa-screens.log").write_text(json.dumps(dict(metrics=results,steps=rows),ensure_ascii=False,indent=2),encoding="utf8")
        print("Screens:",sum(x["ok"] for x in results),"/",len(results))
    assert all(x["ok"] for x in results)

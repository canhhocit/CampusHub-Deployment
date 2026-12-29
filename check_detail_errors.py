"""Check 403, 404, 503 and successful retry on the actual QA frontend with synthetic API data."""
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright
from check_qa import BASE

def run(browser, width, route, api, item, fixture, success):
    p = browser.new_page(viewport={"width":width,"height":850}, service_workers="block")
    p.set_default_timeout(9500)
    p.add_init_script("localStorage.setItem('campushub_access_token','qa-fixture')")
    calls = []
    def handle(r):
        req = r.request
        if not req.url.startswith(BASE+"/"):
            return r.abort()
        path = urlsplit(req.url).path
        if not path.startswith("/api/"):
            return r.continue_()
        if path == "/api/v1/auth/me":
            role = "ADMIN" if route.startswith("/admin") else "USER"
            return r.fulfill(json=dict(username="buyer",role=role,fullName="QA",identityVerified=True,
                                       authorities=[dict(authority="ROLE_"+role)]))
        if path == "/api/v1/"+api:
            calls.append((req.method,code))
            return r.fulfill(status=code,json=fixture if code==200 else {"message":"fixture error"})
        return r.fulfill(json=[])
    p.route("**/*",handle)
    for code,title in [(403,"Không có quyền truy cập"),(404,"Không tìm thấy "+item),(503,"Chưa tải được "+item)]:
        p.goto(BASE+route)
        p.get_by_role("heading",name=title,exact=True).wait_for()
        retry=p.get_by_role("button",name="Thử lại",exact=True)
        assert retry.count()==int(code==503)
        assert p.evaluate("document.documentElement.scrollWidth - innerWidth") <= 1
    code=200
    retry.click()
    p.get_by_text(success,exact=True).first.wait_for()
    assert calls == [("GET",x) for x in (403,404,503,200)],calls
    print(width,route,"403 404 503 retry 200 OK",flush=True)
    p.close()

if __name__=="__main__":
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel="chrome")
        for width in [375,768,1024,1440]:
            run(browser,width,"/orders/1","orders/1","đơn hàng",dict(id=1,orderNumber="QA001",
                orderType="PURCHASE",productId=1,productTitle="QA",status="COMPLETED",paymentStatus="PAID",
                buyerUsername="buyer",sellerUsername="seller",totalAmount=100000,price=100000,
                createdAt="2026-12-29T01:00:00Z"),"Hoàn tất giao dịch")
            run(browser,width,"/marketplace/1","products/1","sản phẩm",dict(id=1,title="QA Product",
                price=100000,status="ACTIVE",listingType="SALE",owner=dict(id=2,username="seller"),
                category=dict(id=1,name="QA"),createdAt="2026-12-29T01:00:00Z"),"QA Product")
            run(browser,width,"/admin/lockers/1","lockers/1","tủ đồ",dict(id=1,code="QA001",name="QA Locker",
                status="ACTIVE",location="QA",compartments=[],compartmentSummary=dict(total=0,available=0,
                reserved=0,occupied=0,error=0,outOfService=0)),"QA Locker")
        browser.close()

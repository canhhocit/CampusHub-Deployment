"""Fault-injection smoke tests on QA. API responses never leave the browser."""
from urllib.parse import parse_qs, urlsplit
from playwright.sync_api import sync_playwright
from check_qa import BASE

def scenario(browser, case, width):
    page=browser.new_page(viewport={"width":width,"height":850},service_workers="block")
    page.set_default_timeout(6000)
    errors=[]
    page.on("pageerror",lambda e:errors.append(str(e)[:90]))
    def route(r):
        if not r.request.url.startswith(BASE+"/"):return r.abort()
        path=urlsplit(r.request.url).path
        if not path.startswith("/api/"):return r.continue_()
        if path.endswith("/auth/me"):
            return r.fulfill(json=dict(username="qa",authorities=[dict(authority="ROLE_ADMIN")]))
        if path.endswith("/auth/refresh"):return r.fulfill(status=401,json={})
        if path.endswith("/lockers/1"):
            return r.fulfill(json=dict(id=1,code="TEST01",status="ACTIVE",name="QA Locker",
                compartments=[dict(id=1,code="A01",status="AVAILABLE")],
                compartmentSummary=dict(total=1,available=1,occupied=0,error=0,reserved=0,outOfService=0)))
        if path.endswith("/products"):
            if case == "gallery":
                product = dict(id=1, title="QA Gallery", price=100000, listingType="SALE",
                               status="AVAILABLE", images=[], sellerUsername="qa")
                return r.fulfill(json=dict(content=[product],number=0,totalPages=1,totalElements=1))
            index = int(parse_qs(urlsplit(r.request.url).query).get("page", ["0"])[0])
            return r.fulfill(json=dict(content=[],number=index,totalPages=10000,totalElements=160000))
        return r.fulfill(json=[])
    page.route("**/*",route)
    if case=="storage":
        page.add_init_script("Object.defineProperty(window,'localStorage',{get(){throw new DOMException('Blocked','SecurityError')}})")
    if case in ("webgl","gallery"):
        page.add_init_script("""localStorage.setItem('campushub_access_token','fixture');
          const original=HTMLCanvasElement.prototype.getContext;
          HTMLCanvasElement.prototype.getContext=function(type,...args){
            return type.startsWith('webgl')?null:original.call(this,type,...args)
          }""")
    target={"storage":"/login","webgl":"/admin/lockers/1","pages":"/marketplace?page=50",
            "gallery":"/marketplace?view=gallery"}[case]
    try:
        page.goto(BASE+target)
        if case=="storage":page.locator('input[type=password]').first.wait_for()
        if case=="webgl":
            page.get_by_text("QA Locker",exact=True).first.wait_for()
            page.get_by_text("A01",exact=True).first.wait_for()
            page.get_by_text("Không thể hiển thị mô hình 3D",exact=False).first.wait_for()
        if case=="pages":
            page.get_by_role("button",name="Sau",exact=True).wait_for()
            last = page.get_by_role("button",name="10000",exact=True)
            assert last.count()==1
            last.click()
            page.locator('button[aria-current=page]',has_text="10000").wait_for()
            assert page.get_by_role("button",name="Sau",exact=True).is_disabled()
            page.get_by_role("button",name="Trước",exact=True).click()
            page.locator('button[aria-current=page]',has_text="9999").wait_for()
        if case=="gallery":
            page.get_by_role("button",name="Quay lại danh sách",exact=True).click()
            page.get_by_text("QA Gallery",exact=True).first.wait_for()
            assert "view" not in parse_qs(urlsplit(page.url).query)
        assert page.evaluate("document.documentElement.scrollWidth-innerWidth")<=1
        assert not errors
        print("PASS",case,width,flush=True)
        return True
    except Exception as e:
        print("FAIL",case,width,str(e)[:100],errors,page.locator("body").inner_text()[:110],flush=True)
        return False
    finally:page.close()

if __name__=="__main__":
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel="chrome")
        results=[scenario(browser,c,w) for w in (375,768,1024,1440) for c in ("storage","webgl","pages","gallery")]
        browser.close()
        assert all(results)

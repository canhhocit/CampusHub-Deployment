"""Inject one read failure in Chrome and resume the live QA API on retry."""
from urllib.parse import urlsplit, parse_qs
from playwright.sync_api import sync_playwright
from check_qa import BASE, RUN

def check(browser,width):
    p = browser.new_page(viewport={"width":width,"height":860},service_workers="block")
    p.set_default_timeout(20000)
    fail = True
    def route(r):
        url = urlsplit(r.request.url)
        if not r.request.url.startswith(BASE+"/"): return r.abort()
        if fail and url.path == "/api/v1/products":
            return r.fulfill(status=503,json={"message":"QA"})
        r.continue_()
    p.route("**/*",route)
    p.goto(BASE+"/marketplace?search=qa-no-match-"+RUN,wait_until="domcontentloaded")
    p.get_by_text("Đang tải…",exact=True).first.wait_for()
    p.get_by_text("Không thể tải danh sách sản phẩm lúc này.",exact=True).wait_for()
    fail=False
    p.get_by_role("button",name="Thử lại",exact=True).click()
    p.get_by_text("Không tìm thấy sản phẩm phù hợp",exact=True).wait_for()
    with p.expect_response(lambda r: urlsplit(r.url).path=="/api/v1/products" and "search=" not in r.url) as req:
        p.get_by_role("button",name="Xóa toàn bộ bộ lọc",exact=True).last.click()
    data=req.value.json()
    assert len(data["content"])>0
    with p.expect_response(lambda r: urlsplit(r.url).path=="/api/v1/products" and "price" in r.url) as req:
        p.get_by_label("Sắp xếp sản phẩm").select_option("price-asc")
    data=req.value.json()
    prices=[x["price"] for x in data["content"]]
    assert prices==sorted(prices)
    if data["totalPages"]>1:
        for label,index in [("Sau",1),("Trước",0)]:
            with p.expect_response(lambda r: urlsplit(r.url).path=="/api/v1/products" and parse_qs(urlsplit(r.url).query).get("page")==[str(index)]) as req:
                p.get_by_role("button",name=label,exact=True).click()
            assert req.value.json()["number"]==index
    print(width,"loading/error/retry/empty/reset/sort OK",data["totalPages"],"pages",flush=True)
    p.close()

if __name__=="__main__":
    with sync_playwright() as pw:
        b=pw.chromium.launch(channel="chrome")
        for width in [375,768,1024,1440]: check(b,width)
        b.close()

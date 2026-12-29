"""Offline API scenarios for the reviewer, served by the QA frontend."""
from io import BytesIO
from pathlib import Path
from urllib.parse import urlsplit
import json

from PIL import Image
from playwright.sync_api import sync_playwright
from check_qa import BASE, check, rows


def review(browser, width):
    page = browser.new_page(viewport={"width": width, "height": 850}, service_workers="block")
    page.set_default_timeout(8000)
    private_path = "/api/v1/admin/identity-media/10000000-1000-4000-8000-000000000001"
    attempted = []
    buf = BytesIO()
    Image.new("RGB", (180, 120), "navy").save(buf, "PNG")

    def route_request(route):
        req = route.request
        path = urlsplit(req.url).path
        if not req.url.startswith(BASE + "/"):
            return route.abort()
        if not path.startswith("/api/"):
            return route.continue_()
        if path == "/api/v1/auth/me":
            return route.fulfill(json=dict(username="review",fullName="QA",role="ADMIN",
                                           authorities=[dict(authority="ROLE_ADMIN")]))
        if path == "/api/v1/admin/users":
            profile = dict(id=2,username="example",email="example@example.test",fullName="QA",role="USER",
                           status="ACTIVE",citizenId="000000000000",identityVerified=False,
                           identityReviewStatus="PENDING",idCardFrontUrl=private_path,totalOrders=0,totalProducts=0)
            return route.fulfill(json=dict(content=[profile],number=0,totalElements=1,totalPages=1,size=15))
        if path == private_path:
            attempted.append(req.headers.get("authorization") == "Bearer qa-local")
            if len(attempted)==1:
                return route.fulfill(status=403,json={"error":"Forbidden"})
            return route.fulfill(status=200,content_type="image/png",body=buf.getvalue())
        return route.fulfill(json={})

    def verify(label, field, actual):
        check(f"{width}px · {label}",field,"True",str(actual),actual)

    page.route("**/*", route_request)
    page.add_init_script("localStorage.setItem('campushub_access_token','qa-local')")
    try:
        page.goto(BASE + "/admin/users")
        page.get_by_title("Nhấn để xem chi tiết ảnh và số CCCD").click()
        retry = page.get_by_text("Không tải được ảnh. Thử lại")
        retry.wait_for()
        approve = page.get_by_text("Phê duyệt danh tính", exact=True)
        qr = page.get_by_text("Quét mã QR từ ảnh", exact=True)
        verify("Tải ảnh bị từ chối","Khóa duyệt và quét mã",approve.is_disabled() and qr.is_disabled())
        if width == 768:
            page.get_by_label("Đóng hồ sơ CCCD").locator("..").screenshot(
                path=str(Path(__file__).with_name("qa-review-example.png")), animations="disabled")
        retry.click()
        image = page.get_by_alt_text("Mặt trước CCCD")
        image.wait_for()
        image.evaluate("img => img.decode()")
        verify("Thử lại","Hai lần gửi có xác thực",attempted == [True,True])
        verify("Có ảnh","Mở lại duyệt và quét mã",approve.is_enabled() and qr.is_enabled())
        verify("Bố cục","Ảnh nằm trong chiều rộng màn hình",
               image.evaluate("i => i.getBoundingClientRect().left>=0 && i.getBoundingClientRect().right<=innerWidth"))
    finally:
        page.close()


if __name__ == "__main__":
    with sync_playwright() as pw:
        chrome = pw.chromium.launch(channel="chrome", headless=True)
        for size in (375,768,1024,1440):
            review(chrome, size)
        chrome.close()
    Path(__file__).with_name("qa-review-ui.log").write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding="utf8")

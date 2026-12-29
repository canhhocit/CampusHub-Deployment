"""Browser-only wallet rehearsal with synthetic responses, no bank or live API."""
import json
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright
from check_qa import BASE, check, rows


def run(browser, width):
    page = browser.new_page(viewport={"width": width, "height": 860}, service_workers="block")
    page.set_default_timeout(10000)
    sent = []

    def route_request(route):
        req = route.request
        url = urlsplit(req.url)
        if not req.url.startswith(BASE + "/"):
            return route.abort()
        if not url.path.startswith("/api/"):
            return route.continue_()
        data = {"content": [], "totalPages": 0, "number": 0, "totalElements": 0}
        if url.path == "/api/v1/auth/me":
            data = dict(username="qa", fullName="QA", email="qa@example.test", identityVerified=True,
                        authorities=[{"authority": "ROLE_USER"}])
        elif url.path == "/api/v1/wallet/me":
            data = dict(userId=7, username="qa", balance=200000 if sent else 300000,
                        frozenBalance=100000 if sent else 0, totalBalance=300000, version=len(sent))
        elif url.path == "/api/v1/wallet/config":
            data = dict(minWithdrawalAmount=50000)
        elif url.path == "/api/v1/wallet/bank-accounts":
            data = [dict(id=11,bankCode="QA",bankName="QA",accountName="QA",accountNumber="TEST",isDefault=True)]
        elif url.path == "/api/v1/wallet/withdraw":
            sent.append(req.post_data_json)
            if len(sent) == 1:
                return route.abort("connectionreset")
            data = dict(id=42, status="PENDING")
        return route.fulfill(json=data)

    page.route("**/*", route_request)
    page.add_init_script("localStorage.setItem('campushub_access_token','ui-test-only')")
    page.goto(BASE + "/wallet")
    try:
        for step in range(2):
            page.get_by_text("Rút tiền về ngân hàng", exact=True).click()
            page.locator('input[type=number]').fill("100000")
            page.get_by_text("Xác nhận rút tiền", exact=True).click()
            if not step:
                page.get_by_text("Chưa xác nhận được kết quả", exact=False).wait_for()
                if width == 768:
                    page.get_by_text("Xác nhận rút tiền", exact=True).locator("xpath=ancestor::form/..").screenshot(
                        path=str(Path(__file__).with_name("qa-retry-example.png")), animations="disabled")
                page.reload()
            else:
                page.get_by_text("Xác nhận rút tiền", exact=True).wait_for(state="hidden")
        check(f"Tải lại sau mất phản hồi ở {width}px", "Số lần gửi", "2", str(len(sent)), len(sent)==2)
        same = bool(sent[0].get("requestId")) and sent[0] == sent[1] and sent[1].get("bankAccountId")==11
        check(f"Gửi lại ở {width}px", "Mã và nội dung", "Trùng", "Trùng" if same else "Khác", same)
        cleared = page.evaluate("!Object.keys(sessionStorage).some(k => k.startsWith('campushub:withdraw:'))")
        check(f"Đã nhận phản hồi ở {width}px", "Xóa mã tạm", "True", str(cleared), cleared)
    finally:
        page.close()


if __name__ == "__main__":
    with sync_playwright() as pw:
        chrome = pw.chromium.launch(channel="chrome", headless=True)
        for size in (375, 768, 1024, 1440):
            run(chrome, size)
        chrome.close()
    Path(__file__).with_name("qa-withdraw-ui.log").write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf8")

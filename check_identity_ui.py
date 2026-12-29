"""Offline UI regression for review states, using a local build and synthetic API responses."""
import os
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright

from check_layout import ORIGIN, serve_build


def review_state(browser, review, attempt, width, message):
    def route_request(route):
        url = urlsplit(route.request.url)
        cors = {"Access-Control-Allow-Origin": ORIGIN, "Access-Control-Allow-Credentials": "true",
                "Access-Control-Allow-Headers": "authorization, content-type, x-request-id"}
        if route.request.method == "OPTIONS":
            return route.fulfill(status=204, headers=cors)
        if url.path == "/api/v1/auth/me":
            return route.fulfill(headers=cors, json=dict(
                username="qa", fullName="QA Student", email="qa@example.test",
                authorities=[{"authority": "ROLE_USER"}],
                identityReviewStatus=review, identityVerified=review == "APPROVED"))
        if url.path == "/api/v1/identity/attempts/me":
            return route.fulfill(headers=cors, json={"status": attempt, "citizenIdMasked": "001******345"})
        return serve_build(route)

    page = browser.new_page(viewport={"width": width, "height": 844}, service_workers="block")
    page.route("**/*", route_request)
    page.add_init_script("localStorage.setItem('campushub_access_token', 'offline-test')")
    with page.expect_response(lambda r: r.request.method == "GET" and
                              urlsplit(r.url).path == "/api/v1/identity/attempts/me", timeout=8000) as response:
        page.goto(ORIGIN + "/verify-identity")
    response.value.finished()
    page.get_by_text(message, exact=True).wait_for(timeout=5000)
    if review == "REJECTED":
        page.get_by_text("Bước 1", exact=True).first.wait_for(timeout=5000)
        assert not page.get_by_text("Đang kiểm duyệt (PENDING_REVIEW)").count()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
    print(review, attempt, width, "Pass", flush=True)
    page.close()


if __name__ == "__main__":
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM_EXECUTABLE"))
        for width in (375, 768, 1024, 1440):
            review_state(browser, "APPROVED", "APPROVED", width, "Tài khoản đã được định danh và xác thực")
            review_state(browser, "PENDING", "PENDING_REVIEW", width, "Đang kiểm duyệt (PENDING_REVIEW)")
            for old_status in ("PENDING_REVIEW", "REJECTED"):
                review_state(browser, "REJECTED", old_status, width,
                             "Lần xác minh trước chưa thành công hoặc bị từ chối")
        browser.close()

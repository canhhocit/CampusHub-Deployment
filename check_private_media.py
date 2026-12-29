"""Isolated PostgreSQL fixture + browser test. No real identity or demo accounts."""
import json
import uuid
from pathlib import Path

from playwright.sync_api import sync_playwright
from check_qa import account, BASE, check, http, rows, RUN, sql


def verify(label, field, expected, actual):
    check(label, field, str(expected), str(actual), expected == actual)


def browser_test(token, username):
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="chrome", headless=True)
        try:
            page = browser.new_page()
            page.set_default_timeout(12000)
            page.goto(BASE + "/login")
            page.evaluate("token => localStorage.setItem('campushub_access_token', token)", token)
            page.goto(BASE + "/admin/users")
            search = page.locator('input[name="search"]')
            search.fill(username)
            search.press("Enter")
            row = page.locator('tr').filter(has_text=username)
            details = row.get_by_title("Nhấn để xem chi tiết ảnh và số CCCD")
            details.click()
            photo = page.get_by_alt_text("Mặt trước CCCD")
            photo.wait_for()
            photo.evaluate("img => img.decode()")
            blob = photo.get_attribute("src")
            verify("Xem ảnh trong hộp thoại", "Nguồn ảnh tạm", True, blob.startswith("blob:"))
            verify("Xem ảnh gốc", "Dùng cùng ảnh", True,
                   page.get_by_text("Xem ảnh gốc").get_attribute("href") == blob)
            page.get_by_text("Quét mã QR từ ảnh").click()
            page.get_by_text("Không quét được mã QR", exact=False).wait_for()
            verify("Ảnh thử không có QR", "Báo không đọc được", True, True)
            page.get_by_label("Đóng hồ sơ CCCD").click()
            page.wait_for_function("async url => {try {await fetch(url);return false} catch {return true}}", arg=blob)
            verify("Đóng hồ sơ", "Thu hồi URL tạm", True, True)
            details.click()
            photo.wait_for()
            verify("Mở lại hồ sơ", "Số cảnh báo QR cũ", 0,
                   page.get_by_text("Không quét được mã QR", exact=False).count())
        finally:
            browser.close()


def main():
    if sql("select current_database()") != "campushub_qa":
        raise RuntimeError("Expected QA database")
    verify("Flyway V32", "Bảng ảnh riêng", "identity_media", sql("select to_regclass('identity_media')"))
    key = str(uuid.uuid4())
    username = "qa" + RUN + "Media"
    ids = []
    endpoint = BASE + "/api/v1/admin/identity-media/" + key
    # Small PNG with no personal data or QR.
    from PIL import Image
    from io import BytesIO
    buf = BytesIO()
    Image.new("RGB", (320, 180), "navy").save(buf, "PNG")
    data = buf.getvalue()

    def read(token=None):
        return http.get(endpoint, headers={"Authorization": "Bearer " + token} if token else {},
                        timeout=10, allow_redirects=False)

    try:
        student = account("Media", verified_fixture=False)
        admin = account("Reviewer", qa_admin_ids=ids)
        sql(f"insert into identity_media(id,content_type,payload) values ('{key}','image/png',decode('{data.hex()}','hex'))")
        sql(f"update users set citizen_id='{int(RUN,16) % 10**12:012d}',id_card_front_url='/api/v1/admin/identity-media/{key}' "
            f"where username='{username}' and email='{username}@example.test'")
        verify("Khách", "HTTP", 401, read().status_code)
        verify("Sinh viên", "HTTP", 403, read(student).status_code)
        response = read(admin)
        verify("Quản trị viên", "HTTP", 200, response.status_code)
        verify("Kiểu ảnh", "Content-Type", "image/png", response.headers.get("Content-Type"))
        verify("Không lưu đệm", "Cache-Control", "no-store", response.headers.get("Cache-Control"))
        verify("Nội dung ảnh", "Khớp byte", True, response.content == data)
        browser_test(admin, username)
        sql(f"update users set role='USER' where id={ids[0]} and username='qa{RUN}Reviewer'")
        verify("Thu hồi quyền trong phiên", "HTTP", 403, read(admin).status_code)
        sql(f"update users set status='LOCKED' where id={ids[0]} and username='qa{RUN}Reviewer'")
        verify("Khóa tài khoản trong phiên", "HTTP", 401, read(admin).status_code)
    finally:
        if ids:
            sql(f"update users set role='USER',status='LOCKED' where id={ids[0]} and username='qa{RUN}Reviewer'")
        sql(f"update users set citizen_id=null,id_card_front_url=null where username='{username}' "
            f"and id_card_front_url='/api/v1/admin/identity-media/{key}'")
        sql(f"delete from identity_media where id='{key}' and payload=decode('{data.hex()}','hex')")
        verify("Dọn ảnh thử", "Số dòng còn lại", "0", sql(f"select count(*) from identity_media where id='{key}'"))


if __name__ == "__main__":
    main()
    Path(__file__).with_name("qa-private.log").write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf8")

"""Run only against the isolated compose.qa.yml stack. Requires requests and Docker."""
import json
import re
import secrets
import subprocess
import time
from pathlib import Path

import requests


BASE = "http://127.0.0.1:18080"
MAIL = "http://127.0.0.1:18025/api/v1"
RUN = secrets.token_hex(5)
http = requests.Session()
http.trust_env = False
rows = []


def sql(query):
    return subprocess.check_output([
        "docker", "exec", "campushub-qa-postgres", "psql", "-XAtq", "-v", "ON_ERROR_STOP=1",
        "-U", "campushub_qa", "-d", "campushub_qa", "-c", query
    ], text=True).strip()


def check(name, step, expected, observed, ok):
    rows.append([name, step, expected, observed, "Pass" if ok else "Fail"])
    print(name, observed, rows[-1][-1], flush=True)
    if not ok:
        raise RuntimeError(name)


def api(name, method, path, status=200, user=None, body=None):
    headers = {"Authorization": "Bearer " + user} if user else {}
    http.cookies.clear()
    r = http.request(method, BASE + "/api/v1/" + path, headers=headers, json=body,
                     timeout=15, allow_redirects=False)
    check(name, method + " /api/v1/" + path, f"HTTP {status}", f"HTTP {r.status_code}", r.status_code == status)
    return r.json() if r.content and "json" in r.headers.get("Content-Type", "") else None


def account(role, *, qa_admin_ids=None, verified_fixture=True, login_fixture=None):
    username = "qa" + RUN + role
    email = username + "@example.test"
    password = secrets.token_hex(14)
    if login_fixture is not None:
        login_fixture.update(usernameOrEmail=email, password=password)
    api(role + " · Đăng ký", "POST", "auth/register", 201, body=dict(
        username=username, email=email, password=password, fullName="Campus QA " + role,
        dateOfBirth="2002-01-01"))
    for _ in range(30):
        messages = http.get(MAIL + "/messages", timeout=4).json()["messages"]
        mail = next((m for m in messages if any(t["Address"] == email for t in m["To"])), None)
        if mail:
            break
        time.sleep(0.5)
    check(role + " · Nhận thư", "Mailpit", "Đúng người nhận", "Đã nhận" if mail else "Chưa nhận", bool(mail))
    content = http.get(MAIL + "/message/" + mail["ID"], timeout=4).json()["Text"]
    token = re.search(r"verify-email\?token=([a-f0-9-]+)", content).group(1)
    api(role + " · Xác minh email", "POST", "auth/verify-email", body={"token": token})
    if qa_admin_ids is not None:
        if role not in ("Proposer", "Reviewer"):
            raise ValueError("Unexpected QA role")
        uid = sql(f"select id from users where username='{username}' and email='{email}' "
                  "and role='USER' and status='ACTIVE' and current_database()='campushub_qa'")
        if not uid.isdigit():
            raise RuntimeError("Missing QA admin fixture")
        qa_admin_ids.append(int(uid))
        sql(f"update users set role='ADMIN' where id={int(uid)} and username='{username}'")
    access = api(role + " · Đăng nhập", "POST", "auth/login",
                 body={"usernameOrEmail": email, "password": password})["accessToken"]
    me = api(role + " · Hồ sơ", "GET", "users/me", user=access)
    check(role + " · Đối chiếu", "So khớp username", "Đúng tài khoản QA",
          str(me.get("username") == username), me.get("username") == username)
    if qa_admin_ids is not None or not verified_fixture:
        return access
    if role == "Seller":
        api("Chặn đăng bán khi chưa duyệt KYC", "POST", "products", 403, access,
            dict(title="QA pending", price=100000, categoryId=1))
    # KYC fixture scoped to the account created above. Never touch demo users.
    updated = sql(f"UPDATE users SET identity_verified=true, identity_verified_at=now(), identity_reviewed_at=now() "
                  f"WHERE username='{username}' AND email='{email}' AND status='ACTIVE' RETURNING id")
    if not updated.isdigit():
        raise RuntimeError("QA fixture")
    return access


def main():
    count = sql("SELECT count(*) FROM flyway_schema_history WHERE success AND version IS NOT NULL")
    check("Flyway", "Đếm migration thành công", "33", count, count == "33")
    for path in ["/nginx-health", "/", "/login", "/api/v1/ping"]:
        r = http.get(BASE + path, timeout=10)
        check("Nginx", "GET " + path, "HTTP 200", f"HTTP {r.status_code}", r.status_code == 200)
    seller = account("Seller")
    buyer = account("Buyer")
    category = api("Danh mục", "GET", "categories")[0]["id"]
    search = api("Lưu tìm kiếm", "POST", "saved-searches", 201, buyer,
                 dict(name="QA", search=RUN, alertsEnabled=True))
    path = "saved-searches/" + str(search["id"])
    disabled = api("Tắt thông báo", "PATCH", path + "/alerts", 200, buyer, {"alertsEnabled": False})
    check("Trạng thái", "Đọc alertsEnabled", "False", str(disabled["alertsEnabled"]), disabled["alertsEnabled"] is False)
    api("Xóa tìm kiếm thử", "DELETE", path, 204, buyer)
    item = dict(title="QA " + RUN, categoryId=category, price=100000, description="QA fixture")
    pid = api("Đăng bán", "POST", "products", 201, seller, item)["id"]
    found = api("Tìm theo tên", "GET", "products?search=" + RUN + "&maxPrice=100000")
    ids = [p["id"] for p in found["content"]]
    check("Lọc kết quả", "Đối chiếu ID sản phẩm", str([pid]), str(ids), ids == [pid])
    api("Chi tiết", "GET", f"products/{pid}")
    api("Gợi ý liên quan", "GET", f"products/{pid}/related")
    offer = api("Trả giá", "POST", f"offers/products/{pid}", 201, buyer, {"amount": 80000})
    url = "offers/" + str(offer["id"])
    api("Đề xuất lại", "POST", url + "/counter", 200, seller, {"amount": 90000})
    order = api("Chấp nhận giá", "POST", url + "/accept", 200, buyer)["acceptedOrderId"]
    detail = api("Đọc đơn mua", "GET", f"orders/{order}", 200, buyer)
    check("Giá đã chốt", "Đối chiếu priceSnapshot", "90000", str(detail["priceSnapshot"]), detail["priceSnapshot"] == 90000)
    api("Hủy mua trước khi duyệt", "POST", f"orders/{order}/cancel", 200, buyer)
    item.update(title="Rental " + RUN, listingType="RENT", rentPricePerDay=20000, depositAmount=50000)
    rental = api("Đăng cho thuê", "POST", "products", 201, seller, item)["id"]
    rent = api("Thuê 3 ngày", "POST", "orders", 201, buyer,
               dict(productId=rental, orderType="RENTAL", rentalDurationDays=3))
    check("Tổng tiền thuê và cọc", "3 × 20.000 + 50.000", "110000", str(rent["totalAmount"]), rent["totalAmount"] == 110000)
    api("Từ chối đơn thuê", "POST", f"orders/{rent['id']}/reject", 200, seller)
    api("Đăng xuất", "POST", "auth/logout", 200, buyer)


if __name__ == "__main__":
    try:
        main()
    finally:
        Path(__file__).with_name("qa-result.log").write_text(
            json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")

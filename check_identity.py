"""Test the negative KYC path on Docker QA using only the synthetic card."""
import json
from pathlib import Path
from time import monotonic

from check_qa import BASE, RUN, account, api, check, http, rows, sql


def main():
    if sql("select current_database()") != "campushub_qa":
        raise RuntimeError("Expected the QA database")
    sample = Path(__file__).resolve().parents[1] / "CampusHub-OCR/tests/fixtures/images/specimen_cccd_front.png"
    image = ("sample.png", sample.read_bytes(), "image/png")
    token = account("Identity", verified_fixture=False)
    headers = {"Authorization": "Bearer " + token}
    path = "identity/attempts/"

    def upload(label, endpoint, files):
        start = monotonic()
        response = http.post(BASE + "/api/v1/" + path + endpoint, headers=headers,
                             files=files, timeout=45, allow_redirects=False)
        check(label, "POST " + endpoint.split("/")[-1], "HTTP 200",
              f"HTTP {response.status_code} · {monotonic() - start:.2f} s", response.status_code == 200)
        return response.json()

    api("Trước xác minh", "GET", path + "me", 204, token)
    result = upload("Đọc thẻ mẫu", "start", {"card_file": image})
    check("Khởi tạo thử thách", "status", "LIVENESS_IN_PROGRESS", result["status"],
          result["status"] == "LIVENESS_IN_PROGRESS" and bool(result["currentChallenge"]))
    attempt = api("Đọc trạng thái hồ sơ", "GET", path + "me", 200, token)
    masked = attempt.get("citizenIdMasked") == "001******345" and "citizenId" not in attempt
    check("Che số thẻ mẫu", "Sáu chữ số giữa", "Đã che",
          "Đã che" if masked else "Không khớp", masked)
    step = upload("Ba khung hình không có mặt", result["attemptId"] + "/liveness-step",
                  [("frames", image)] * 3)
    check("Từ chối khung hình tĩnh", "actionCompleted / livenessPassed", "False / False",
          f"{step['actionCompleted']} / {step['livenessPassed']}",
          step["actionCompleted"] is False and step["livenessPassed"] is False)
    account_state = api("Đọc hồ sơ sau thử thách", "GET", "users/me", 200, token)
    check("Không tự duyệt", "identityVerified", "False", str(account_state["identityVerified"]),
          account_state["identityVerified"] is False)
    api("Chặn đăng tin", "POST", "products", 403, token,
        dict(title="QA KYC", price=100000, categoryId=1))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        Path(__file__).with_name(f"qa-identity-failed-{RUN}.log").write_text(
            json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
        raise
    Path(__file__).with_name("qa-identity.log").write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")

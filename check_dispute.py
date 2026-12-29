"""Run through run-rental-qa.ps1 -Dispute against the isolated Docker QA project."""
import json
from pathlib import Path

from check_qa import BASE, RUN, account, api, http, rows, sql
from check_rental import expect, prepare_return


def scenario(admin_ids, ui=None, users=None):
    oid, seller, buyer, _, _, action, wallet_count = prepare_return(users)
    maker = account("Proposer", qa_admin_ids=admin_ids)
    reviewer = account("Reviewer", qa_admin_ids=admin_ids)
    if ui:
        ui.reconcile(maker, reviewer)
    case = action("Báo hư hại", "disputes", seller, {
        "reason": "DAMAGED_ITEM", "description": "QA: Hư hại khi trả đồ."
    }, 201)
    expect("Mở tranh chấp", "status", "OPEN", case["status"])
    action("Chặn quyết toán khi có tranh chấp", "confirm-return-condition", seller, status=400)
    did = int(case["id"])
    root = f"admin/disputes/{did}/"
    proposal = dict(resolution="RESOLVED_PAYOUT_SELLER", adminNote="QA: Phân bổ theo thiệt hại",
                    compensation=15000, verifiedDamage=20000)

    def propose(label, code=200, **changes):
        return api(label, "POST", root + "proposals", code, maker, {**proposal, **changes})

    def approve(label, actor, version, code):
        return api(label, "POST", root + "decisions", code, actor,
                   dict(version=version, approve=True, reason="QA: Đã đối chiếu"))

    propose("Chặn bồi thường vượt cọc", 422, compensation=51000, verifiedDamage=60000)
    propose("Chặn bồi thường vượt thiệt hại", 422, compensation=21000)
    first = propose("Lập đề xuất lần đầu")["proposalVersion"]
    approve("Chặn tự duyệt", maker, first, 403)
    if ui:
        ui.evidence(oid, did, buyer, seller, reviewer)

    def evidence(body, code):
        http.cookies.clear()
        response = http.post(f"{BASE}/api/v1/disputes/{did}/evidence",
                             headers={"Authorization": "Bearer " + buyer, "Idempotency-Key": RUN},
                             data={"body": body}, timeout=15, allow_redirects=False)
        expect("Bổ sung giải trình", "Mã HTTP", code, response.status_code)
        return response.json()["id"] if code == 200 else None

    note = "QA: Người thuê bổ sung thông tin về tình trạng đồ."
    original_id = evidence(note, 200)
    expect("Gửi lại không nhân đôi", "ID giải trình", original_id, evidence(note, 200))
    evidence(note + " Khác nội dung.", 409)
    approve("Bằng chứng mới vô hiệu đề xuất", reviewer, first, 409)
    second = propose("Lập lại sau giải trình")["proposalVersion"]
    expect("Phiên bản tăng", "proposalVersion", first + 1, second)
    approve("Chặn duyệt nhầm phiên bản", reviewer, first, 409)
    expect("Chưa giải ngân trước duyệt", "Giao dịch ví", 0, wallet_count())
    result = approve("Quản trị viên thứ hai duyệt", reviewer, second, 200)
    expect("Kết luận vụ việc", "status", "RESOLVED_PAYOUT_SELLER", result["status"])
    for role, actor in (("Chủ đồ", seller), ("Người thuê", buyer)):
        history = api(role + " đọc kết quả", "GET", f"orders/{oid}/disputes", 200, actor)
        resolved = next(d for d in history if d["id"] == did)
        expect(role + " thấy đúng phân bổ", "statusDescription",
               "Bồi thường từ cọc 15.000 đ · Hoàn cọc 35.000 đ", resolved["statusDescription"])
    approve("Chặn duyệt lại sau quyết toán", reviewer, second, 400)
    expect("Số khoản ghi ví", "Giao dịch ví", 2, wallet_count())
    amounts = sql(f"""select t.type,t.amount::int,w.balance::int,w.user_id=case when t.type='DEPOSIT_REFUND'
        then o.buyer_id else o.seller_id end from wallet_transactions t join wallets w on t.wallet_id=w.id
        join orders o on o.id=t.order_id where o.id={oid} order by t.type""")
    expect("Phân bổ cọc và tiền thuê", "Loại | số tiền | số dư | đúng người",
           ("DEPOSIT_REFUND|35000|185000|t\nORDER_PAYOUT|69000|218000|t" if users else
            "DEPOSIT_REFUND|35000|35000|t\nORDER_PAYOUT|69000|69000|t"), amounts)
    ledger = sql(f"select debit,credit,amount::int from finance_entries where order_id={oid} order by 1,2,3")
    expect("Đối chiếu sáu bút toán", "Nợ | Có | VND",
           "CASH|DEPOSIT|50000\nCASH|PRICE|60000\nDEPOSIT|USER_WALLET|15000\n"
           "DEPOSIT|USER_WALLET|35000\nPRICE|REVENUE|6000\nPRICE|USER_WALLET|54000", ledger)


def main(ui=None, users=None):
    ids = []
    try:
        scenario(ids, ui, users)
    finally:
        if ids:
            condition = (f"id in ({','.join(map(str, ids))}) and username in "
                         f"('qa{RUN}Proposer','qa{RUN}Reviewer') and current_database()='campushub_qa'")
            sql(f"update users set role='USER',status='LOCKED' where {condition}")
            count = sql(f"select count(*) from users where {condition} and role='USER' and status='LOCKED'")
            expect("Thu hồi quyền và khóa tài khoản QA", "Tài khoản", len(ids), int(count))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        Path(__file__).with_name(f"qa-dispute-failed-{RUN}.log").write_text(
            json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
        raise
    Path(__file__).with_name("qa-dispute.log").write_text(
        json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")

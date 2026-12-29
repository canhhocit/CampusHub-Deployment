"""Only QA, synthetic balance, manual mode, rejection only. No bank calls."""
import json
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests
from check_qa import BASE, RUN, account, api, check, rows, sql


def expect(label, field, expected, actual):
    check(label, field, str(expected), str(actual), expected == actual)


def post(token, path, body):
    with requests.Session() as session:
        session.trust_env = False
        return session.post(BASE + "/api/v1/" + path, json=body, headers={"Authorization": "Bearer " + token},
                            timeout=20, allow_redirects=False)


def main():
    if sql("select current_database()") != "campushub_qa":
        raise RuntimeError("Expected isolated QA database")
    ids = []
    uid = None
    try:
        admins = [account(name, qa_admin_ids=ids) for name in ("Reviewer", "Proposer")]
        expect("Không dùng PayOS", "Tự động", False, api("Chế độ rút", "GET", "admin/payouts/mode", user=admins[0]))
        owner = account("Wallet")
        name = f"qa{RUN}Wallet"
        uid = int(sql(f"select id from users where username='{name}' and email='{name}@example.test' and role='USER'"))
        sql(f"insert into wallets(user_id,balance) values ({uid},300000) on conflict (user_id) "
            "do update set balance=300000 where wallets.balance=0 and wallets.frozen_balance=0")
        sql(f"insert into user_bank_accounts(user_id,bank_code,account_number,account_name) "
            f"values ({uid},'QA','TEST-{RUN}','QA ONLY')")
        state = f"select balance::int,frozen_balance::int from wallets where user_id={uid}"
        expect("Ví thử", "Khả dụng | giữ", "300000|0", sql(state))
        path = "wallet/withdraw"
        payload = dict(amount=100000, requestId=str(uuid.uuid4()))
        expect("Vượt số dư", "HTTP", 400, post(owner, path, dict(amount=400000,requestId=str(uuid.uuid4()))).status_code)
        with ThreadPoolExecutor(2) as pool:
            responses = list(pool.map(lambda _: post(owner, path, payload), range(2)))
        expect("Gửi đồng thời", "HTTP", [200,200], [r.status_code for r in responses])
        payout = int(responses[0].json()["id"])
        expect("Trả lại cùng yêu cầu", "Mã trùng", True, responses[1].json()["id"] == payout)
        expect("Một khoản giữ", "Khả dụng | giữ", "200000|100000", sql(state))
        expect("Đổi số tiền cùng mã", "HTTP", 409, post(owner,path,{**payload,"amount":120000}).status_code)
        expect("Đổi người nhận cùng mã", "HTTP", 409, post(owner,path,{**payload,"bankAccountId":0}).status_code)
        reject = f"admin/payouts/{payout}/reject"
        expect("Sinh viên không được xử lý", "HTTP", 403, post(owner,reject,{}).status_code)
        with ThreadPoolExecutor(2) as pool:
            statuses = list(pool.map(lambda token: post(token,reject,{"note":"QA only"}).status_code, admins))
        expect("Hai quản trị viên từ chối đồng thời", "HTTP", [200,400], sorted(statuses))
        expect("Hoàn đúng một lần", "Khả dụng | giữ", "300000|0", sql(state))
        replay = post(owner,path,payload)
        expect("Thử lại sau khi từ chối", "Trạng thái", "REJECTED", replay.json().get("status"))
        expect("Không phát sinh lệnh mới", "Số yêu cầu", "1",
               sql(f"select count(*) from payout_requests where user_id={uid}"))
        expect("Lịch sử giao dịch", "Giữ và hoàn", "2",
               sql(f"select count(*) from wallet_transactions where payout_request_id={payout}"))
    finally:
        if ids:
            sql(f"update users set role='USER',status='LOCKED' where id in ({','.join(map(str,ids))}) "
                f"and username in ('qa{RUN}Reviewer','qa{RUN}Proposer')")
        if uid:
            sql(f"update users set status='LOCKED' where id={uid} and username='qa{RUN}Wallet'")
            sql(f"update wallets set balance=0 where user_id={uid} and balance=300000 and frozen_balance=0 "
                f"and exists (select 1 from users where id={uid} and username='qa{RUN}Wallet')")


if __name__ == "__main__":
    main()
    Path(__file__).with_name("qa-withdrawal.log").write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf8")

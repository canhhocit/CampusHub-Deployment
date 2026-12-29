"""Run via run-rental-qa.ps1 -Browser, or pass --offline DIST for synthetic UI only."""
import json
import subprocess
import sys
from pathlib import Path

import playwright
import check_dispute
import check_rental
from check_qa import RUN, api, rows, sql
from check_rental import expect


def browser(**args):
    driver = Path(playwright.__file__).parent / "driver" / "package"
    result = subprocess.run(["node", str(Path(__file__).with_name("journeys.cjs")), str(driver)],
                            input=json.dumps(args), capture_output=True, encoding="utf-8", timeout=150)
    if result.returncode:
        rows.append(["Chrome QA", args.get("action", "offline"), "Pass", "Chrome error", "Fail"])
        raise RuntimeError(result.stderr)
    return json.loads(result.stdout)


def snapshot(oid):
    return sql(f"""select w.id,w.balance,w.frozen_balance,t.type,t.amount from wallets w
        join wallet_transactions t on t.wallet_id=w.id where t.order_id={oid} order by w.id,t.id;
        select debit,credit,amount from finance_entries where order_id={oid} order by 1,2,3""")


class Journeys:
    def run(self, action, oid, **params):
        result = browser(action=action, oid=oid, **params)
        expect("Chrome QA · " + action, "Thao tác", action, result["action"])
        return result

    def confirm(self, oid, seller):
        self.run("confirm", oid, seller=seller)

    def cancel(self, oid, buyer):
        return self.run("cancel", oid, buyer=buyer)

    def completed(self, oid, buyer):
        self.run("completed", oid, buyer=buyer)

    def late_report(self, oid, buyer):
        before = snapshot(oid)
        self.oid = oid
        self.case = self.run("late", oid, buyer=buyer, note="QA sau quyết toán " + RUN)
        expect("Phản ánh muộn không ghi tiền", "Ví và sổ cái", before, snapshot(oid))

    def reconcile(self, maker, reviewer):
        before = snapshot(self.oid)
        self.run("reconcile", self.oid, maker=maker, reviewer=reviewer,
                 did=self.case["did"], note=self.case["note"])
        expect("Đối soát không ghi tiền", "Ví và sổ cái", before, snapshot(self.oid))

    def evidence(self, oid, did, buyer, seller, reviewer):
        self.run("evidence", oid, did=did, buyer=buyer, seller=seller, reviewer=reviewer,
                 note=api("Mã đơn tranh chấp", "GET", f"orders/{oid}", 200, buyer)["orderNumber"])


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--offline":
        for width in (375, 768, 1024, 1440):
            print(browser(dist=str(Path(sys.argv[2]).resolve(strict=True)), width=width))
    elif len(sys.argv) == 1:
        ui = Journeys()
        name = f"qa-journeys-failed-{RUN}.log"
        try:
            users = check_rental.main(ui)
            check_dispute.main(ui, users)
            name = "qa-journeys.log"
        finally:
            Path(__file__).with_name(name).write_text(json.dumps(rows, ensure_ascii=False, indent=2),
                                                     encoding="utf-8")
    else:
        sys.exit("Usage: check_journeys.py [--offline DIST]")

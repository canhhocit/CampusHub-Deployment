"""Isolated QA only. Use run-rental-qa.ps1 to select and restore the profile."""
import json
from pathlib import Path

from check_qa import RUN, account, api, check, rows, sql


def expect(name, field, expected, observed):
    check(name, field, str(expected), str(observed), expected == observed)


def prepare_return(users=None):
    expect("Cơ sở dữ liệu QA", "current_database()", "campushub_qa", sql("select current_database()"))
    lockers = sql("select distinct l.id from lockers l join compartments c on c.locker_id=l.id "
                  "where l.status='ACTIVE' and c.status='AVAILABLE' order by l.id limit 2")
    station, other = map(int, lockers.splitlines())
    seller, buyer = users or (account("Seller"), account("Buyer"))
    category = api("Danh mục", "GET", "categories")[0]["id"]
    item = api("Đăng cho thuê", "POST", "products", 201, seller, dict(
        title="Rental QA " + RUN, categoryId=category, price=100000, listingType="RENT",
        rentPricePerDay=20000, depositAmount=50000, lockerId=station))
    order = api("Đặt thuê", "POST", "orders", 201, buyer, dict(
        productId=item["id"], orderType="RENTAL", rentalDurationDays=3))
    oid = int(order["id"])
    path = f"orders/{oid}"
    expect("Tổng thanh toán", "3 × 20.000 + 50.000", 110000, order["totalAmount"])

    def action(label, suffix, user, body=None, status=200, state=None):
        data = api(label, "POST", path + "/" + suffix, status, user, body)
        if state:
            expect(label, "Trạng thái đơn", state, data["status"])
        return data

    def wallet_count():
        return int(sql(f"select count(*) from wallet_transactions where order_id={oid}"))

    accepted = action("Duyệt thuê", "accept", seller, {"lockerId": station}, state="AWAITING_DEPOSIT")
    action("Chặn gửi trước thanh toán", "deposit", seller, status=400)
    mock = {"paymentMethod": "MOCK"}
    payment = action("Thanh toán mô phỏng", "pay", buyer, mock)
    expect("Thanh toán", "paymentStatus", "PAID", payment["paymentStatus"])
    action("Từ chối thanh toán lặp", "pay", buyer, mock, 400)
    action("Gửi đồ", "deposit", seller, state="READY_FOR_PICKUP")
    detail = api("Người thuê đọc đơn", "GET", path, 200, buyer)
    action("Nhận đồ", "pickup", buyer, {"pickupCode": detail["pickupCode"]}, state="RENTING")
    # The return may reuse the same compartment. Check each handoff at its own boundary.
    outbound = int(accepted["compartmentId"])
    expect("Giải phóng ngăn sau khi người thuê nhận", f"Ngăn {outbound}", "AVAILABLE",
           sql(f"select status from compartments where id={outbound}"))
    action("Từ chối sai trạm", "initiate-return", buyer, {"lockerId": other}, 400)
    ret = action("Trả đúng trạm", "initiate-return", buyer, {"lockerId": station},
                 state="AWAITING_RETURN_DEPOSIT")
    action("Gửi trả", "deposit-return", buyer, state="READY_FOR_RETURN_PICKUP")
    detail = api("Chủ đồ đọc đơn", "GET", path, 200, seller)
    action("Chủ nhận lại", "pickup-return", seller, {"pickupCode": detail["pickupCode"]}, state="COMPLETED")
    inbound = int(ret["returnCompartmentId"])
    expect("Giải phóng ngăn sau khi chủ nhận lại", f"Ngăn {inbound}", "AVAILABLE",
           sql(f"select status from compartments where id={inbound}"))
    expect("Giữ tiền khi chờ kiểm tra", "Số giao dịch ví", 0, wallet_count())
    return oid, seller, buyer, category, station, action, wallet_count


def main(ui=None):
    oid, seller, buyer, category, station, action, wallet_count = prepare_return()
    confirm = "confirm-return-condition"
    if ui:
        ui.confirm(oid, seller)
    else:
        action("Chủ xác nhận nguyên vẹn", confirm, seller)
    action("Xác nhận lại", confirm, seller)
    expect("Không ghi ví trùng", "Số giao dịch", 2, wallet_count())
    amounts = sql(f"select type,amount,w.balance,w.user_id=case when t.type='DEPOSIT_REFUND' then "
                  f"o.buyer_id else o.seller_id end from wallet_transactions t join wallets w on "
                  f"w.id=t.wallet_id join orders o on o.id=t.order_id where t.order_id={oid} order by type")
    fee = int(sql(f"select platform_fee::int from orders where id={oid}"))
    expect("Phí thuê mặc định", "10% × 60.000", 6000, fee)
    expect("Đối chiếu đúng người và số dư", "Loại | số tiền | số dư | đúng người",
           f"DEPOSIT_REFUND|50000.00|50000.00|t\nORDER_PAYOUT|{60000-fee}.00|{60000-fee}.00|t", amounts)
    ledger = sql(f"select debit,credit,amount::int from finance_entries where order_id={oid} order by 1,2")
    expected = ["CASH|DEPOSIT|50000", "CASH|PRICE|60000", "DEPOSIT|USER_WALLET|50000",
                f"PRICE|USER_WALLET|{60000-fee}"]
    if fee:
        expected.append(f"PRICE|REVENUE|{fee}")
    expect("Sổ cái sau xác nhận lặp", "Nợ | Có | VND", "\n".join(sorted(expected)), ledger)
    if ui:
        ui.late_report(oid, buyer)
    check_purchase(seller, buyer, category, station, ui)
    return seller, buyer


def check_purchase(seller, buyer, category, station, ui=None):
    product = api("Đăng bán", "POST", "products", 201, seller, dict(
        title="Sale QA " + RUN, categoryId=category, price=100000, listingType="SALE", lockerId=station))
    for cancel in (True, False):
        order = api("Đặt mua", "POST", "orders", 201, buyer,
                    dict(productId=product["id"], orderType="PURCHASE"))
        oid = int(order["id"])
        path = f"orders/{oid}"
        paid = api("Thanh toán mua", "POST", path + "/pay", 200, buyer, {"paymentMethod": "MOCK"})
        expect("Ghi nhận thanh toán", "paymentStatus", "PAID", paid["paymentStatus"])
        if cancel:
            result = ui.cancel(oid, buyer) if ui else api("Hủy đơn đã trả tiền", "POST", path + "/cancel", 200, buyer)
            expect("Trạng thái sau hủy", "status", "CANCELLED", result["status"])
            api("Chặn hủy lần hai", "POST", path + "/cancel", 400, buyer)
            expected = "ORDER_REFUND|100000|150000|t"
            expected_entries = "CASH|PRICE|100000\nPRICE|USER_WALLET|100000"
        else:
            api("Chấp nhận đơn mua", "POST", path + "/accept", 200, seller, {"lockerId": station})
            api("Gửi hàng bán", "POST", path + "/deposit", 200, seller)
            detail = api("Đọc đơn mua", "GET", path, 200, buyer)
            result = api("Nhận hàng", "POST", path + "/pickup", 200, buyer, {"pickupCode": detail["pickupCode"]})
            expect("Hoàn tất mua", "status", "COMPLETED", result["status"])
            if ui:
                ui.completed(oid, buyer)
            expected = "ORDER_PAYOUT|95000|149000|t"
            expected_entries = "CASH|PRICE|100000\nPRICE|REVENUE|5000\nPRICE|USER_WALLET|95000"
        tx = sql(f"select t.type,t.amount::int,w.balance::int,w.user_id=case when t.type='ORDER_REFUND' "
                 f"then o.buyer_id else o.seller_id end from wallet_transactions t join wallets w on "
                 f"t.wallet_id=w.id join orders o on o.id=t.order_id where o.id={oid}")
        expect("Đối chiếu ví mua bán", "Loại | số tiền | số dư tích lũy | đúng người", expected, tx)
        entries = sql(f"select debit,credit,amount::int from finance_entries where order_id={oid} order by 1,2")
        expect("Sổ cái đơn mua", "Nợ | Có | VND", expected_entries, entries)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        Path(__file__).with_name(f"qa-rental-failed-{RUN}.log").write_text(
            json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
        raise
    Path(__file__).with_name("qa-rental.log").write_text(
        json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")

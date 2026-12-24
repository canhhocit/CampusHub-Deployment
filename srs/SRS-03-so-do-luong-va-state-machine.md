# SRS-03 — Sơ đồ Luồng Nghiệp vụ & Máy Trạng thái

> [SRS 3.0](README.md) · 24/12/2026 · Hiện trạng. Các thay đổi dự kiến được mô tả riêng trong [SRS-06](SRS-06-quan-ly-tai-chinh-va-doanh-thu.md), [SRS-07](SRS-07-ky-quy-va-boi-thuong-tien-coc.md) và [SRS-08](SRS-08-quy-trinh-xu-ly-tranh-chap.md).

> Tài liệu sử dụng **Mermaid** — xem trực tiếp trên GitHub, VS Code Markdown Preview hoặc trình đọc tài liệu hỗ trợ Mermaid.

---

## 1. Dòng tiền thật vs Sổ cái nội bộ (Escrow Ledger & Phí sàn)

```mermaid
flowchart TB
    Buyer["Người mua / thuê (User 1)"] -->|"Quét VietQR PayOS (vd: 5.000đ bán hoặc thuê + cọc)"| PayOS["Cổng PayOS"]
    PayOS -->|"Thu tiền"| Bank["Tài khoản ngân hàng của sàn"]
    PayOS -->|"Webhook POST (đã ký SDK)"| BE["CampusHub Backend"]
    BE -->|"Xác nhận PAID"| OrderDB[("Đơn chờ giải ngân")]

    OrderDB -->|"COMPLETED, chưa hoàn tiền, không có vụ mở, xử lý một lần"| Settle{"Loại đơn"}
    Settle -->|"PURCHASE"| SellerSale["Ví User 2: +(Giá − 5% phí sàn)\nvd: +4.750đ"]
    Settle -->|"PURCHASE"| FeeSale["Phí sàn (5% = 250đ)\nNằm sẵn ở TK Ngân hàng Sàn"]
    Settle -->|"RENTAL"| SellerRent["Ví User 2: +(Tiền thuê − 10% phí thuê)"]
    Settle -->|"RENTAL"| BuyerDep["Ví User 1: +100% Tiền cọc (DEPOSIT_REFUND)"]
    Settle -->|"RENTAL"| FeeRent["Phí sàn thuê (10%)\nNằm sẵn ở TK Ngân hàng Sàn"]

    SellerSale -->|"Rút từ mức MIN_WITHDRAWAL_AMOUNT"| Withdraw["Đóng băng số dư (PENDING)"]
    Withdraw -->|"Admin duyệt thủ công"| Manual["Admin CK thật → nhập ref → COMPLETED"]
    Withdraw -->|"Admin duyệt PayOS Payout"| Auto["Ví Bảo Kim / PayOS chi hộ → PROCESSING → COMPLETED"]
```

---

## 2. Sơ đồ Tuần tự — Luồng Mua bán đầy đủ qua Smart Locker & PayOS

```mermaid
sequenceDiagram
    actor Seller as Người bán (User 2)
    actor Buyer as Người mua (User 1)
    participant FE as Web / PWA
    participant BE as Spring Boot API
    participant PayOS as PayOS
    participant Locker as Kiosk / Tủ ESP32
    participant Wallet as Ví nội bộ (DB)

    Seller->>FE: Đăng tin SALE (CurrencyInput + ImageUpload %)
    FE->>BE: POST /api/v1/products
    Buyer->>FE: Đặt mua sản phẩm
    FE->>BE: Tạo Order (PENDING_SELLER)
    Seller->>FE: Xác nhận đơn
    FE->>BE: POST /orders/{id}/accept → AWAITING_DEPOSIT
    Buyer->>FE: Bấm Thanh toán
    FE->>BE: POST /orders/{id}/pay
    BE->>PayOS: Tạo link/QR VietQR động
    PayOS-->>Buyer: Hiển thị mã QR thanh toán
    Buyer->>PayOS: Quét QR chuyển khoản thật
    PayOS->>BE: POST /payments/payos/webhook (signed)
    BE->>BE: verifyWebhook + Idempotency + đối soát số tiền
    BE-->>PayOS: HTTP 200 {"code":"00","desc":"success"}
    Note over BE: order.paymentStatus = PAID
    Seller->>Locker: Gửi hàng bằng mã Deposit
    Locker->>BE: POST /kiosk/.../sessions/deposit → confirm
    Note over BE: READY_FOR_PICKUP (pickupDeadline = +48h)
    Buyer->>Locker: Nhận hàng bằng mã Pickup OTP
    Locker->>BE: POST /kiosk/.../sessions/pickup → confirm
    Note over BE: COMPLETED
    opt Đủ điều kiện BR-25
        BE->>Wallet: creditOrderPayout (giá trừ phí)
    end
```

---

## 3. Sơ đồ Tuần tự — Luồng Cho thuê & Hoàn cọc

```mermaid
sequenceDiagram
    actor Owner as Chủ đồ (User 2)
    actor Renter as Người thuê (User 1)
    participant BE as Spring Boot API
    participant PayOS as PayOS
    participant Locker as Smart Locker
    participant Wallet as Ví nội bộ

    Owner->>BE: Đăng tin RENT / BOTH (giá/ngày + tiền cọc)
    Renter->>BE: Đặt thuê (số ngày N) → PENDING_SELLER
    Owner->>BE: Accept → AWAITING_DEPOSIT
    Renter->>PayOS: Thanh toán (tiền thuê + tiền cọc)
    PayOS->>BE: Webhook xác nhận PAID
    Owner->>Locker: Gửi đồ thuê vào tủ → READY_FOR_PICKUP
    Renter->>Locker: Nhận đồ → RENTING (dueReturnAt = +N ngày)
    Renter->>BE: POST /orders/{id}/initiate-return → AWAITING_RETURN_DEPOSIT
    Renter->>Locker: Gửi trả đồ vào tủ → READY_FOR_RETURN_PICKUP
    Owner->>Locker: Lấy lại đồ
    Locker->>BE: Xác nhận nhận lại đồ, đơn COMPLETED
    alt Đủ điều kiện BR-25
        BE->>Wallet: Cộng tiền thuê sau phí cho chủ đồ
        BE->>Wallet: Hoàn đủ cọc cho người thuê
    else Còn tranh chấp OPEN
        Note over BE: Giữ tiền thuê và cọc chờ xử lý
    end
```

---

## 4. Sơ đồ Tuần tự — Tra cứu tên TK (BankGateway) & Rút tiền / Đối soát Payout

```mermaid
sequenceDiagram
    actor User as Người dùng
    actor Admin as Quản trị viên
    participant FE as WalletPage / AdminPayouts
    participant BE as Backend API
    participant BG as BankGateway (Napas 24/7)
    participant PayOS as PayOS Payout

    User->>FE: Chọn ngân hàng + nhập STK, bấm "Kiểm tra tên"
    FE->>BE: POST /api/v1/wallet/bank-accounts/lookup
    BE->>BG: POST https://api.bankgateway.vn/api/v1/lookup (X-API-Key + Idempotency-Key)
    alt HTTP 200 (còn lượt free Telegram / đủ số dư)
        BG-->>BE: Tên chủ TK in hoa không dấu
        BE-->>FE: verified=true, tự điền tên + dấu ✓
    else HTTP 402 / lỗi mạng / API tắt
        BG-->>BE: Lỗi
        BE-->>FE: verified=false + thông báo cho phép nhập tay
    end
    User->>FE: Lưu TK (FE & BE tự chuẩn hóa bỏ dấu + IN HOA)
    User->>FE: Tạo lệnh rút từ mức MIN_WITHDRAWAL_AMOUNT
    FE->>BE: POST /api/v1/wallet/withdraw
    Note over BE: Đóng băng tiền khả dụng → status = PENDING

    alt Chế độ thủ công (PAYOS_PAYOUT_ENABLED=false)
        Admin->>BE: Chuyển khoản thật → POST /{id}/approve + referenceCode
        BE-->>Admin: status = COMPLETED (trừ tiền đóng băng)
    else Chế độ tự động (PAYOS_PAYOUT_ENABLED=true)
        Admin->>BE: POST /admin/payouts/{id}/payos
        BE->>PayOS: Gửi lệnh chi mã CH-{UUID} → status = PROCESSING
        loop Mỗi 30 giây (tối đa 20 lệnh/lượt)
            BE->>PayOS: Tra cứu trạng thái lệnh CH-{UUID}
            alt Thành công
                Note over BE: COMPLETED (trừ tiền đóng băng)
            else Thất bại / hủy / đảo
                Note over BE: REJECTED (hoàn tiền về số dư khả dụng)
            end
        end
    else Admin từ chối
        Admin->>BE: POST /admin/payouts/{id}/reject (lý do)
        Note over BE: REJECTED (hoàn tiền về số dư khả dụng)
    end
```

---

## 5. Sơ đồ Tuần tự — eKYC (OCR + Anti-Spoofing + Face Verify)

```mermaid
sequenceDiagram
    actor User as Sinh viên
    participant FE as VerifyIdentity.tsx
    participant BE as Backend Identity
    participant OCR as FastAPI OCR (7860)

    User->>FE: Upload ảnh CCCD
    FE->>BE: POST /identity/attempts/start (multipart)
    BE->>OCR: POST /api/v1/ocr (X-API-Key: OCR_API_KEY)
    OCR-->>BE: Trường CCCD + độ tin cậy
    BE-->>FE: attemptId (LIVENESS_IN_PROGRESS, TTL 15p)
    User->>FE: Chụp bước Liveness
    FE->>BE: POST /attempts/{id}/liveness-step
    BE->>OCR: Kiểm tra MiniFASNetV1SE ONNX
    OCR-->>BE: Liveness PASS
    User->>FE: Chụp selfie đối chiếu
    FE->>BE: POST /attempts/{id}/verify-face
    BE->>OCR: So khớp khuôn mặt với ảnh CCCD
    OCR-->>BE: Kết quả → PENDING_REVIEW / xác thực
```

---

## 6. Sơ đồ Tuần tự — Smart Locker Kiosk, MQTT TLS & Cảnh báo Tamper

```mermaid
sequenceDiagram
    actor User as Người gửi / nhận
    participant Kiosk as Màn Kiosk Web
    participant BE as LockerMqttGateway + KioskService
    participant MQTT as Mosquitto (TLS 8883)
    participant ESP as Tủ ESP32

    User->>Kiosk: Nhập mã OTP (sai ≥ 5 lần → khóa 10 phút)
    Kiosk->>BE: POST /kiosk/lockers/{id}/sessions/pickup
    BE->>MQTT: Publish campushub/lockers/{id}/cmd (mở ngăn)
    MQTT->>ESP: Gửi lệnh mở Servo
    ESP-->>MQTT: Publish /status (online, fw, cảm biến)
    MQTT-->>BE: Cập nhật trạng thái tủ online
    User->>Kiosk: Đóng cửa & bấm Xác nhận
    Kiosk->>BE: POST /sessions/{token}/confirm
    opt Mở cửa trái phép (Tamper)
        ESP->>MQTT: Publish /events (TAMPER_DOOR_OPEN)
        MQTT->>BE: Tự động tạo LockerIncident (SECURITY_CONCERN)
    end
```

---

## 7. Các Máy Trạng thái (State Machines)

### 7.1 `OrderStatus`
```mermaid
stateDiagram-v2
    [*] --> PENDING_SELLER
    PENDING_SELLER --> AWAITING_DEPOSIT: Seller accept
    PENDING_SELLER --> REJECTED: Seller reject
    PENDING_SELLER --> CANCELLED: Buyer cancel
    AWAITING_DEPOSIT --> READY_FOR_PICKUP: Seller deposit (PAID)
    AWAITING_DEPOSIT --> CANCELLED: Cancel / Dispute refund
    READY_FOR_PICKUP --> COMPLETED: Buyer pickup (PURCHASE)
    READY_FOR_PICKUP --> RENTALING: Buyer pickup (RENTAL)
    READY_FOR_PICKUP --> EXPIRED: Quá 48h (Scheduler)
    RENTING --> AWAITING_RETURN_DEPOSIT: Buyer initiate-return
    AWAITING_RETURN_DEPOSIT --> READY_FOR_RETURN_PICKUP: Buyer deposit-return
    READY_FOR_RETURN_PICKUP --> COMPLETED: Seller pickup-return
    READY_FOR_PICKUP --> CANCELLED: Dispute refund buyer
    RENTING --> CANCELLED: Dispute refund buyer
```

### 7.2 `PayoutStatus`
```mermaid
stateDiagram-v2
    [*] --> PENDING: User rút tiền (đóng băng số dư)
    PENDING --> COMPLETED: Admin duyệt thủ công (+ ref)
    PENDING --> PROCESSING: Admin gửi lệnh PayOS Payout (CH-...)
    PENDING --> REJECTED: Admin từ chối (hoàn khả dụng)
    PROCESSING --> COMPLETED: Đối soát PayOS thành công
    PROCESSING --> REJECTED: Đối soát thất bại/hủy/đảo (hoàn khả dụng)
```

### 7.3 `ProductStatus` · `ProductOfferStatus` · `DisputeStatus` · `CompartmentStatus`

```mermaid
stateDiagram-v2
    state "ProductStatus" as PS {
        [*] --> ACTIVE
        ACTIVE --> HIDDEN: Ẩn tin
        HIDDEN --> ACTIVE: Mở lại
        ACTIVE --> SOLD: Bán xong / đánh dấu đã bán
        ACTIVE --> RENTED: Đang cho thuê
        RENTED --> ACTIVE: Trả đồ xong
    }
    state "DisputeStatus" as DS {
        [*] --> OPEN
        OPEN --> RESOLVED_REFUND_BUYER: Hoàn 100% buyer
        OPEN --> RESOLVED_PAYOUT_SELLER: Bác khiếu nại
        OPEN --> CANCELLED: Buyer rút khiếu nại
    }
    state "CompartmentStatus" as CS {
        [*] --> AVAILABLE
        AVAILABLE --> RESERVED: Gắn đơn
        RESERVED --> OCCUPIED: Đã gửi hàng
        OCCUPIED --> AVAILABLE: Đã lấy hàng
        AVAILABLE --> OUT_OF_SERVICE: Bảo trì
        OCCUPIED --> ERROR: Lỗi cảm biến/kẹt
    }
```

### 7.4 `VerificationAttemptStatus` (eKYC)
```mermaid
stateDiagram-v2
    [*] --> STARTED
    STARTED --> LIVENESS_IN_PROGRESS
    LIVENESS_IN_PROGRESS --> LIVENESS_PASSED
    LIVENESS_IN_PROGRESS --> EXPIRED
    LIVENESS_PASSED --> FACE_VERIFICATION_PASSED
    FACE_VERIFICATION_PASSED --> PENDING_REVIEW
    STARTED --> REJECTED
    LIVENESS_IN_PROGRESS --> REJECTED
    LIVENESS_PASSED --> REJECTED
```

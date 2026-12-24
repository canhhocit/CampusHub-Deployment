# SRS-04 — Đặc tả Cơ sở dữ liệu, API & Yêu cầu Phi chức năng (NFR)

> [SRS 3.0](README.md) · 24/12/2026 · Hiện trạng. Các thay đổi dự kiến được mô tả riêng trong [SRS-06](SRS-06-quan-ly-tai-chinh-va-doanh-thu.md), [SRS-07](SRS-07-ky-quy-va-boi-thuong-tien-coc.md) và [SRS-08](SRS-08-quy-trinh-xu-ly-tranh-chap.md).

---

## 1. Mô hình Dữ liệu Tổng thể (ERD — PostgreSQL 16, Flyway V1–V30)

```mermaid
erDiagram
    users ||--o{ products : owns
    users ||--o{ orders : buys_or_sells
    users ||--o| wallets : has
    users ||--o{ user_bank_accounts : links
    users ||--o{ payout_requests : requests
    users ||--o{ product_offers : makes
    users ||--o{ identity_verification_attempts : verifies
    users ||--o{ saved_searches : saves
    users ||--o{ notifications : receives
    users ||--o{ audit_logs : performs

    categories ||--o{ products : classifies
    products ||--o{ product_images : has
    products ||--o{ product_offers : receives
    products ||--o{ orders : ordered_in
    products ||--o{ reviews : reviewed_by

    lockers ||--o{ compartments : contains
    lockers ||--o{ products : assigned_to
    lockers ||--o{ locker_incidents : reports
    lockers ||--o{ locker_offline_events : syncs

    orders ||--o{ order_messages : discusses
    orders ||--o{ order_disputes : disputed_by
    orders ||--o{ reviews : rated_in
    orders }o--|| compartments : uses

    wallets ||--o{ wallet_transactions : records
    payout_requests ||--o{ wallet_transactions : freezes_or_settles
```

### 1.1 Danh mục đủ 25 bảng trong schema `public`

| Nhóm | Bảng | Vai trò chính |
| --- | --- | --- |
| **Auth & User** | `users`, `refresh_tokens`, `verification_tokens`, `identity_verification_attempts` | Tài khoản, vai trò, Google OAuth, token làm mới/xác minh email, phiên eKYC |
| **Marketplace** | `categories`, `products`, `product_images`, `product_offers`, `saved_searches` | Danh mục, sản phẩm (`SALE`/`RENT`/`BOTH`), media Cloudinary, trả giá, lưu tìm kiếm |
| **Order & Social** | `orders`, `order_messages`, `order_disputes`, `reviews`, `notifications` | Đơn hàng, snapshot giá/phí/cọc, chat đơn, khiếu nại, đánh giá, thông báo |
| **Wallet & Payout** | `wallets`, `wallet_transactions`, `user_bank_accounts`, `payout_requests` | Số dư khả dụng/đóng băng, sổ cái biến động, STK liên kết, lệnh rút tiền (`CH-...`) |
| **Smart Locker IoT** | `lockers`, `compartments`, `locker_incidents`, `locker_offline_events` | Tủ locker, tọa độ bản đồ MapLibre, ngăn tủ, sự cố bảo mật/kẹt cửa, đồng bộ offline |
| **Platform & Infra** | `system_settings`, `audit_logs`, `flyway_schema_history` | Tham số phí/rút/media động, vết kiểm toán thao tác, lịch sử migration (`V1`–`V30`) |

### 1.2 Các trường tài chính quan trọng trên bảng `orders`
- `price_snapshot`: giá hàng hoặc tổng tiền thuê tại thời điểm chốt đơn.
- `deposit_amount` lưu cọc của đơn `RENTAL`. `RENT` và `BOTH` là loại tin đăng.
- `platform_fee`: phí sàn tính theo `system_settings` (`5%` bán, `10%` thuê).
- `seller_payout`: số tiền thực nhận vào ví người bán (`price_snapshot − platform_fee`).
- `total_amount` *(computed)*: `price_snapshot + deposit_amount` (khớp 1-1 với số tiền PayOS webhook).
- `payos_order_code`, `payos_transaction_reference`, `payment_status` (`UNPAID`/`PAID`/`REFUNDED`), `payment_paid_at`, `refunded_at`.

---

## 2. Danh mục API & Giao tiếp Dịch vụ

### 2.1 Backend REST API (`/api/v1`)

| Phân hệ | Prefix | Endpoints chính | Quyền |
| --- | --- | --- | --- |
| **Health** | `/api/v1` | `GET /ping`, `GET /health` | Public |
| **Auth** | `/api/v1/auth` | `POST /register`, `/verify-email`, `/login`, `/google`, `/refresh`, `/logout`, `/forgot-password`, `/reset-password`; `GET /me`, `POST /change-password` | Public (riêng `/me`, `/change-password`: Auth) |
| **User** | `/api/v1/users` | `GET/PUT /me`, `POST /verify-identity` | Auth |
| **eKYC** | `/api/v1/identity/attempts` | `POST /start`, `POST /{id}/liveness-step`, `POST /{id}/verify-face`, `GET /{id}`, `GET /me` | Auth |
| **Marketplace** | `/api/v1` | `GET /categories`, `/products`, `/products/{id}`, `/related`, `/marketplace/media-settings`; `GET /products/me`, `POST/PUT /products`, `PATCH /products/{id}/status` | GET Public; Ghi Auth |
| **Offers** | `/api/v1/offers` | `POST /products/{productId}`, `GET /mine`, `/received`, `POST /{id}/counter\|accept\|reject\|cancel` | Auth |
| **Saved Search** | `/api/v1/saved-searches` | `GET/POST`, `PATCH /{id}/alerts`, `DELETE /{id}` | Auth |
| **Orders** | `/api/v1/orders` | `GET /buying`, `/selling`, `/selling/pending-count`, `/{id}`; `POST /{id}/accept\|reject\|cancel\|deposit\|pickup\|initiate-return\|deposit-return\|pickup-return\|clear-expired\|offline-otp` | Auth (buyer/seller) |
| **Order Chat** | `/api/v1/orders/{orderId}/messages` | `GET`, `POST`, `PATCH /read` | Auth (buyer/seller) |
| **Payments** | `/api/v1` | `POST /orders/{id}/pay`, `GET /orders/{id}/payment-status`, `POST /orders/{id}/pay/simulate-success` *(dev only)*; **`POST /payments/payos/webhook`** | Auth / PayOS Signed |
| **Wallet & Lookup** | `/api/v1/wallet` | `GET /config`, `/me`, `/transactions`, `/bank-accounts`, `/withdrawals`; `POST /bank-accounts`, **`POST /bank-accounts/lookup`**, `DELETE /bank-accounts/{id}`, `POST /withdraw` | Auth |
| **Disputes** | `/api/v1/orders/{orderId}/disputes` | `GET`, `POST` | Auth (buyer/seller) |
| **Reviews** | `/api/v1` | `POST/GET /orders/{id}/reviews`, `GET /users/{id}/reviews`, `/rating-summary`, `/products/{id}/reviews` | POST Auth; GET Public |
| **Upload** | `/api/v1/upload` | `POST /image`, `POST /video`, `GET /status` | Auth |
| **Notifications** | `/api/v1/notifications` | `GET`, `GET /unread-count`, `PATCH /{id}/read`, `/read-all` | Auth |
| **Kiosk & IoT** | `/api/v1/kiosk` | `GET /lockers`, `/{id}/status`, `/compartments`, `/device/commands`, `/sessions/{token}/status`; `POST /pickup`, `/deposit`, `/sessions/deposit\|pickup`, `/{token}/confirm\|reopen\|cancel`, `/events/sync` | Public / Device Secret |
| **Admin** | `/api/v1/admin` | `/dashboard`, `/users`, `PATCH /users/{id}/status\|identity`, `GET/PUT /settings/fees\|withdrawal\|media`, `POST /disputes/{id}/resolve`, `GET /payouts/mode`, `POST /payouts/{id}/approve\|payos\|reject`, `PATCH /locker-incidents/{id}/resolve` | `ROLE_ADMIN` |
| **Locker Admin** | `/api/v1/lockers` | CRUD locker & compartment, `PATCH /status`, `POST /{id}/device-secret/rotate` | GET Public; Ghi `ROLE_ADMIN` |
| **Audit** | `/api/v1/audit` | `GET /entity/{type}/{id}`, `GET /user/{userId}` | `ROLE_ADMIN` |

### 2.2 Dịch vụ OCR Nội bộ (`CampusHub-OCR`, cổng `7860`)
- `GET /api/v1/health` — kiểm tra engine (`PaddleOCR`, CPU) và version.
- `POST /api/v1/ocr` — xác thực bằng header `X-API-Key: ${OCR_API_KEY}` (chỉ cho phép gọi trong mạng Docker `internal`).

### 2.3 Giao tiếp MQTT TLS (`Mosquitto`, cổng `8883` ngoài / `1883` nội bộ)
- **Backend subscribe (QoS 1):**
  - `campushub/lockers/+/status` — heartbeat `online`, firmware version, tình trạng cảm biến.
  - `campushub/lockers/+/events` — sự kiện phần cứng (bao gồm `TAMPER_DOOR_OPEN` → tự sinh `LockerIncident`).
- **Backend publish:**
  - `campushub/lockers/{lockerId}/cmd` — lệnh mở ngăn tủ, đồng bộ trạng thái.

---

## 3. Yêu cầu Phi chức năng (NFR)

| Mã | Nhóm | Yêu cầu & Cơ chế đáp ứng hiện hành |
| --- | --- | --- |
| `NFR-SEC-01` | Bảo mật xác thực | JWT lưu HTTP-only cookie (`cookie-secure=true` trên `prod`); BCrypt password; RBAC ở cả `SecurityConfig` lẫn `@PreAuthorize`. |
| `NFR-SEC-02` | Bảo mật khóa bí mật | Toàn bộ secret (`JWT_SECRET`, `PICKUP_ENCRYPTION_KEY`, `PAYOS_*`, `BANK_LOOKUP_API_KEY`, `CLOUDINARY_*`, `OCR_API_KEY`) chỉ nằm trong `.env` backend, không xuất hiện ở bundle `VITE_*` hay log. |
| `NFR-SEC-03` | Chống giả mạo & Brute-force | Webhook PayOS bắt buộc xác thực chữ ký SDK; Kiosk khóa tạm `10 phút` sau `5 lần` sai OTP; mã nhận hàng mã hóa AES trong DB; `deviceSecret` hex 64 ký tự hỗ trợ xoay khóa. |
| `NFR-REL-01` | Toàn vẹn tài chính | Pessimistic Lock (`findByIdWithLock`, `findByPayosOrderCodeWithLock`, `findByUserIdWithLock`) + Idempotency Lock chống cộng/trừ trùng tiền; đối soát số tiền webhook chính xác 1-1; Payout đối soát tự động 30s/lượt. |
| `NFR-REL-02` | Vận hành ngoại tuyến | Kiosk hỗ trợ Offline OTP & đồng bộ bù `events/sync` khi có mạng trở lại; Redis có chế độ fallback in-memory khi `REDIS_ENABLED=false`. |
| `NFR-PERF-01` | Hiệu năng Frontend | Code-splitting toàn bộ trang phụ + lazy-load `CurvedGallery3D` (`~6.6 kB` gzip) và `SmartLockerSimulator` (`~2.1 kB` gzip); PWA precache gọn (`74 entries`, **`~1.49 MiB`**); build Vite chỉ ~`1.2s`. |
| `NFR-PERF-02` | Kiểm soát tài nguyên | Container `backend` giới hạn JVM heap `-Xms128m -Xmx256m`; container `ocr` giới hạn RAM `1 GB`; `nginx` nén & cache tĩnh. |
| `NFR-UX-01` | Trải nghiệm & Responsive | `Navbar` 4 link chính chống tràn ngang trên laptop; `CurrencyInput` format nghìn không số `0` đầu; `ImageUpload` hiển thị progress `%` thực; `MyListings` phân biệt rõ `SALE`/`RENT`/`BOTH`; hỗ trợ `prefers-reduced-motion` ở `Gallery 3D`. |
| `NFR-OBS-01` | Giám sát & Truy vết | `RequestCorrelationFilter` gắn `requestId` + `durationMs` cho mọi request; `AuditLog` lưu toàn bộ thao tác nhạy cảm; healthcheck đầy đủ cho cả 6 container. |

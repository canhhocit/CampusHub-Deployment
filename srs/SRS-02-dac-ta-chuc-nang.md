# SRS-02 — Đặc tả Yêu cầu Chức năng Chi tiết (FR)

> [SRS 3.0](README.md) · 24/12/2026 · Hiện trạng. Các thay đổi dự kiến được mô tả riêng trong [SRS-06](SRS-06-quan-ly-tai-chinh-va-doanh-thu.md), [SRS-07](SRS-07-ky-quy-va-boi-thuong-tien-coc.md) và [SRS-08](SRS-08-quy-trinh-xu-ly-tranh-chap.md).

> Phạm vi rà soát lần này gồm đơn hàng, giao nhận, ví và tranh chấp.

---

## 3.1 `FR-AUTH` — Xác thực & Quản lý phiên

| Mã | Tên chức năng | Tác nhân | Endpoint / Route |
| --- | --- | --- | --- |
| `FR-AUTH-01` | Đăng ký tài khoản & gửi email xác minh | `GUEST` | `POST /api/v1/auth/register` · `/register` |
| `FR-AUTH-02` | Xác minh email qua token | `GUEST` | `POST /api/v1/auth/verify-email` · `/verify-email` |
| `FR-AUTH-03` | Đăng nhập Email/Username & Mật khẩu | `GUEST` | `POST /api/v1/auth/login` · `/login` |
| `FR-AUTH-04` | Đăng nhập bằng Google OAuth 2.0 | `GUEST` | `POST /api/v1/auth/google` |
| `FR-AUTH-05` | Làm mới token, lấy hồ sơ phiên & đăng xuất | `STUDENT`, `ADMIN` | `POST /refresh`, `POST /logout`, `GET /me` |
| `FR-AUTH-06` | Quên mật khẩu, đặt lại & đổi mật khẩu | `GUEST`, `STUDENT`, `ADMIN` | `POST /forgot-password`, `/reset-password`, `/change-password` |

**Quy tắc nghiệp vụ (`BR`):**
- `BR-01`: Mật khẩu lưu dạng **BCrypt hash**; phiên đăng nhập cấp qua **JWT access token (`900s`) + refresh token (`7 ngày`)** lưu cookie HTTP-only (`cookie-secure=true` trên profile `prod`).
- `BR-02`: Tài khoản bị Admin khóa (`status != ACTIVE`) không được phép thực hiện thao tác nghiệp vụ.
- `BR-03`: Google OAuth đối chiếu `GOOGLE_CLIENT_ID` ở backend (`application.yml`), frontend dùng `VITE_GOOGLE_CLIENT_ID`.

**Tiêu chí nghiệm thu (`AC`):**
- `AC-AUTH-01`: Nhập sai mật khẩu trả `401`, không cấp cookie/token.
- `AC-AUTH-02`: Reload trang vẫn giữ phiên qua `/api/v1/auth/me`; sau `logout` truy cập route protected tự chuyển hướng `/login`.

---

## 3.2 `FR-KYC` — Xác minh Danh tính eKYC & OCR

| Mã | Tên chức năng | Tác nhân | Endpoint / Route |
| --- | --- | --- | --- |
| `FR-KYC-01` | Khởi tạo phiên eKYC & tải ảnh CCCD | `STUDENT` | `POST /api/v1/identity/attempts/start` · `/verify-identity` |
| `FR-KYC-02` | Thực hiện bước Liveness (anti-spoofing) | `STUDENT` | `POST /api/v1/identity/attempts/{id}/liveness-step` |
| `FR-KYC-03` | Xác thực khuôn mặt khớp ảnh CCCD | `STUDENT` | `POST /api/v1/identity/attempts/{id}/verify-face` |
| `FR-KYC-04` | Tra cứu lịch sử / trạng thái xác minh cá nhân | `STUDENT` | `GET /api/v1/identity/attempts/me`, `/{attemptId}` |
| `FR-KYC-05` | Admin duyệt / từ chối KYC thủ công | `ADMIN` | `PATCH /api/v1/admin/users/{userId}/identity` |

**Quy tắc nghiệp vụ (`BR`):**
- `BR-04`: Backend gọi dịch vụ Python `CampusHub-OCR` nội bộ (`http://ocr:7860/api/v1/ocr`) với header khóa nội bộ dùng chung `OCR_API_KEY`.
- `BR-05`: Giới hạn mặc định: tối đa `5` attempt/ngày (`IDENTITY_MAX_DAILY_ATTEMPTS`), TTL mỗi attempt `15 phút`, tối đa `10` bước/attempt.
- `BR-06`: Chỉ trạng thái `LIVENESS_IN_PROGRESS` được thực hiện liveness; chỉ `LIVENESS_PASSED` được gửi `verify-face`.

---

## 3.3 `FR-MKT` — Sàn giao dịch, Tin đăng & Trải nghiệm nhập liệu

| Mã | Tên chức năng | Tác nhân | Endpoint / Route |
| --- | --- | --- | --- |
| `FR-MKT-01` | Duyệt, tìm kiếm, lọc theo danh mục/trạm tủ/loại tin/giá & sắp xếp | `GUEST`, `STUDENT`, `ADMIN` | `GET /api/v1/products`, `/categories` · `/`, `/marketplace` |
| `FR-MKT-02` | Xem chi tiết sản phẩm & sản phẩm liên quan | `GUEST`, `STUDENT`, `ADMIN` | `GET /api/v1/products/{id}`, `/related` · `/marketplace/:id` |
| `FR-MKT-03` | Đăng / sửa tin (`SALE`, `RENT`, `BOTH`) | `STUDENT`, `ADMIN` | `POST/PUT /api/v1/products` · `/marketplace/new`, `/edit/:id` |
| `FR-MKT-04` | Quản lý tin đăng cá nhân (`MyListings`) | `STUDENT` | `GET /api/v1/products/me`, `PATCH /{id}/status` · `/marketplace/my-listings` |
| `FR-MKT-05` | Tải ảnh & video sản phẩm qua Cloudinary | `STUDENT`, `ADMIN` | `POST /api/v1/upload/image`, `/video`, `GET /status` |
| `FR-MKT-06` | Lưu tìm kiếm & bật/tắt cảnh báo (`SavedSearch`) | `STUDENT` | `GET/POST/PATCH/DELETE /api/v1/saved-searches` |

**Cải tiến UX & Quy tắc nghiệp vụ (`BR`):**
- `BR-07` (**Phân biệt loại tin ở `MyListings`**):
  - `SALE`: hiển thị giá bán, badge `Đang bán` (xanh ngọc), cho phép đánh dấu `Đã bán`.
  - `RENT`: hiển thị `{rentPricePerDay}/ngày` (xanh dương) + dòng nhỏ `Cọc: {depositAmount}`, badge `Đang cho thuê` (hoặc `Đang được thuê` khi `RENTED`), **ẩn nút `Đã bán`**.
  - `BOTH`: hiển thị cả giá bán lẫn `Thuê: {rentPricePerDay}/ngày`, badge `Bán & thuê` (indigo).
  - Bộ lọc tab dùng nhãn `Tất cả`, `Đang hiển thị`, `Đang ẩn`, `Đã bán`.
- `BR-08` (**Ô nhập tiền tệ `CurrencyInput`**): dùng cho `Giá bán`, `Giá thuê / ngày`, `Tiền đặt cọc`; `type="text" inputMode="numeric"`, loại bỏ số `0` đầu (`03000` không còn xảy ra), bỏ nút `▲ ▼`, tự format dấu chấm phân cách nghìn (`50.000`, `1.200.000`).
- `BR-09` (**Hiệu ứng tải ảnh `ImageUpload`**): hiển thị preview mờ ngay khi chọn tệp, thanh tiến trình `%` thực qua Axios `onUploadProgress`, hiển thị overlay cả khi tải mới lẫn bấm `Thay ảnh khác`, thu hồi `blob:` URL sau khi hoàn tất.
- `BR-10` (**Thanh điều hướng `Navbar` tối giản**): giữ tối đa 4 link chính (`Khám phá`, `Đơn mua`, `Đơn bán` kèm badge chờ, `Ví tiền`), chuyển `Tin đăng của tôi` & `Hướng dẫn sử dụng` vào menu dropdown Avatar, bỏ nút chữ `Tìm` rời để chống tràn ngang ở mọi độ phân giải laptop (`1280px–1440px`).
- `BR-11` (**Kiểm soát đồng thời Optimistic Lock**): đổi trạng thái tin đăng gửi kèm `version`; xung đột trả `HTTP 409` và tự động tải lại danh sách.

---

## 3.4 `FR-GAL3D` — Không gian Trưng bày 3D (`Gallery 3D`)

| Mã | Tên chức năng | Tác nhân | Route / Component |
| --- | --- | --- | --- |
| `FR-GAL3D-01` | Chuyển đổi chế độ `LIST \| GALLERY 3D` trên Marketplace | `GUEST`, `STUDENT`, `ADMIN` | `/?view=gallery` · `CurvedGallery3D.tsx` |
| `FR-GAL3D-02` | Dạo hành lang cong 3D & xem gần sản phẩm | `GUEST`, `STUDENT`, `ADMIN` | WebGL Three.js |
| `FR-GAL3D-03` | Mở trang chi tiết sản phẩm từ khung 3D | `GUEST`, `STUDENT`, `ADMIN` | `/marketplace/:id` |

**Đặc tả tương tác & hiệu năng:**
- `BR-12`: Lazy-load thành chunk riêng (`~18 kB` / `~6.6 kB` gzip) chỉ khi người dùng bật `GALLERY 3D` — không ảnh hưởng tốc độ tải trang `LIST` mặc định.
- `BR-13`: Hành lang hình nhẫn (`R=18`, `RIN=12.2`, `H=6.2`, nền charcoal `#26232C`, fog tuyến tính `10 → 46`) với `36` khung tường ngoài + `24` khung trụ trong, đèn hào quang ấm uốn cong bám sát tường, nhãn Canvas texture (người bán, tiêu đề nghiêng `Newsreader`, giá & loại tin).
- `BR-14`: Cuộn chuột / kéo thả / phím `←` `→` di chuyển có quán tính mượt (`tau = 0.36s`); click 1 lần camera glide tới khung (`0.95s`); click lần 2 (hoặc pill `Mở sản phẩm`) chuyển `/marketplace/:id`; `Esc` hoặc click vùng trống lùi lại. Hỗ trợ `prefers-reduced-motion` và gọi `.dispose()` toàn bộ tài nguyên WebGL khi unmount.

---

## 3.5 `FR-OFFER` — Trung tâm Đàm phán Giá (`OfferCenter`)

| Mã | Tên chức năng | Tác nhân | Endpoint / Route |
| --- | --- | --- | --- |
| `FR-OFFER-01` | Người mua gửi đề nghị giá | `STUDENT` (Buyer) | `POST /api/v1/offers/products/{productId}` · `/offers` |
| `FR-OFFER-02` | Người bán phản hồi giá mới (`Counter`) | `STUDENT` (Seller) | `POST /api/v1/offers/{id}/counter` |
| `FR-OFFER-03` | Chấp nhận đề nghị (`Accept`) | `STUDENT` | `POST /api/v1/offers/{id}/accept` |
| `FR-OFFER-04` | Từ chối / Hủy đề nghị | `STUDENT` | `POST /api/v1/offers/{id}/reject`, `/cancel` |

**Quy tắc nghiệp vụ:**
- `BR-15`: Người dùng không thể gửi offer cho chính sản phẩm của mình. Khi `ACCEPTED`, hệ thống khóa mức giá thỏa thuận và tạo đơn hàng tương ứng.

---

## 3.6 `FR-ORDER` — Vòng đời Đơn hàng Mua & Cho thuê

| Mã | Tên chức năng | Tác nhân | Endpoint / Route |
| --- | --- | --- | --- |
| `FR-ORDER-01` | Xem đơn mua, đơn bán & chi tiết | `STUDENT` | `GET /buying`, `/selling`, `/selling/pending-count`, `/{id}` |
| `FR-ORDER-02` | Người bán xác nhận / từ chối đơn | `STUDENT` (Seller) | `POST /{id}/accept`, `/reject` |
| `FR-ORDER-03` | Gửi hàng vào tủ (`Deposit`) | `STUDENT` (Seller) | `POST /{id}/deposit` |
| `FR-ORDER-04` | Người mua nhận hàng (`Pickup`) | `STUDENT` (Buyer) | `POST /{id}/pickup` |
| `FR-ORDER-05` | Chu trình trả đồ thuê (3 bước) | `Buyer`, `Seller` | `POST /{id}/initiate-return`, `/deposit-return`, `/pickup-return` |
| `FR-ORDER-06` | Hủy đơn, hết hạn & Offline OTP | `Buyer`, `System` | `POST /{id}/cancel`, `/clear-expired`, `/offline-otp` |
| `FR-ORDER-07` | Nhắn tin trao đổi trong đơn hàng | `Buyer`, `Seller` | `GET/POST /api/v1/orders/{orderId}/messages`, `PATCH /read` |

**Quy tắc nghiệp vụ:**
- `BR-16`: Hạn nhận hàng tại tủ (`pickupDeadline`) là **`48 giờ`** kể từ khi gửi vào tủ. `OrderExpirationScheduler` quét định kỳ mỗi **`60 giây`** (`app.order.expiration-check-interval-ms`) để chuyển đơn quá hạn sang `EXPIRED` và giải phóng ngăn tủ.
- `BR-17`: Nếu `require-payment-for-fulfillment=true` (mặc định trên `prod`), người bán chỉ được gửi hàng vào tủ sau khi `paymentStatus == PAID`.
- `BR-18` Khi lấy đồ thuê, đơn `RENTAL` chuyển sang `RENTING` với `dueReturnAt = pickedUpAt + durationDays`. Chủ đồ lấy lại đồ thì đơn chuyển sang `COMPLETED` kể cả khi còn khiếu nại mở. Xem BR-25.
- `BR-19`: Chỉ `buyer` và `seller` của đơn (hoặc `ADMIN` khi xử lý tranh chấp) được xem chi tiết đơn và tin nhắn.

---

## 3.7 `FR-PAY` — Thanh toán PayOS (Pay-in & Webhook)

| Mã | Tên chức năng | Tác nhân | Endpoint |
| --- | --- | --- | --- |
| `FR-PAY-01` | Khởi tạo link/QR thanh toán PayOS | `STUDENT` (Buyer) | `POST /api/v1/orders/{id}/pay` |
| `FR-PAY-02` | Tra cứu trạng thái thanh toán (polling UI) | `STUDENT` (Buyer) | `GET /api/v1/orders/{id}/payment-status` |
| `FR-PAY-03` | Tiếp nhận Webhook tự động từ PayOS | `PAYOS` | `POST /api/v1/payments/payos/webhook` |
| `FR-PAY-04` | Giả lập thanh toán (chỉ môi trường dev) | `STUDENT` (Buyer) | `POST /api/v1/orders/{id}/pay/simulate-success` |

**Quy tắc nghiệp vụ (`BR`):**
- `BR-20` (**Xác thực chữ ký bắt buộc**): Webhook phải đi qua `payOSService.verifyWebhook(webhook)` bằng PayOS SDK chính thức trước mọi bước xử lý.
- `BR-21` (**Gói tin xác thực Webhook của PayOS**): Sau khi chữ ký hợp lệ và `code="00"`, nếu `orderCode == 123` và `description == "VQRIO123"`, hệ thống trả ngay `HTTP 200 {"code":"00","desc":"success"}` để đăng ký webhook thành công trên dashboard PayOS. Mọi `orderCode` thật không tồn tại vẫn trả `404 ORDER_NOT_FOUND`.
- `BR-22` (**Idempotency & Đối soát số tiền**): Dùng khóa idempotency (`payos:webhook:{orderCode}`, TTL `5–10 phút`) kết hợp Pessimistic Lock (`findByPayosOrderCodeWithLock`); bắt buộc `receivedAmount == order.totalAmount`; bỏ qua an toàn nếu đơn đã `PAID`/`REFUNDED`; từ chối nếu đơn đã `CANCELLED`/`REJECTED`/`EXPIRED`.
- `BR-23`: Trang redirect `PAYOS_RETURN_URL` (`/orders/buying`) **không** tự xác nhận thanh toán — chỉ Webhook hợp lệ mới đổi `paymentStatus = PAID`.
- `BR-24`: `simulate-success` bị vô hiệu hoàn toàn khi `SPRING_PROFILES_ACTIVE=prod` (`SIMULATION_NOT_ALLOWED`).

---

## 3.8 `FR-WALLET` & `FR-LOOKUP` — Ví nội bộ, Phí sàn, BankGateway Lookup & Rút tiền

| Mã | Tên chức năng | Tác nhân | Endpoint / Route |
| --- | --- | --- | --- |
| `FR-WALLET-01` | Xem số dư, cấu hình rút & lịch sử biến động | `STUDENT`, `ADMIN` | `GET /api/v1/wallet/me`, `/config`, `/transactions` · `/wallet` |
| `FR-WALLET-02` | Quản lý tài khoản ngân hàng liên kết | `STUDENT`, `ADMIN` | `GET/POST/DELETE /api/v1/wallet/bank-accounts` |
| `FR-LOOKUP-01` | Tra cứu tên chủ TK ngân hàng (Napas 24/7) | `STUDENT`, `ADMIN` | `POST /api/v1/wallet/bank-accounts/lookup` |
| `FR-WALLET-03` | Tạo yêu cầu rút tiền (đóng băng số dư) | `STUDENT`, `ADMIN` | `POST /api/v1/wallet/withdraw`, `GET /withdrawals` |
| `FR-WALLET-04` | Admin duyệt rút thủ công / PayOS Payout / từ chối | `ADMIN` | `GET /admin/payouts/mode`, `POST /{id}/approve\|payos\|reject` · `/admin/payouts` |

**Quy tắc nghiệp vụ (`BR`):**
- `BR-25` Chỉ giải ngân một lần khi đơn `PAID`, `COMPLETED`, không còn khiếu nại `OPEN` và chưa ghi `ORDER_REFUND`.
  - `sellerPayout = priceSnapshot − platformFee`. Phí chốt lúc tạo đơn. Ví dụ bán 5%, thuê 10% trên tiền thuê hoặc tính theo ngày, tối đa bằng tiền thuê.
  - Mô tả biến động số dư `ORDER_PAYOUT` ghi bóc tách rõ ràng: `Doanh thu đơn hàng {orderNumber} (giá trị {X}đ − phí sàn {Y}đ)`.
  - Phí nằm trong tài khoản thu của sàn. Admin chỉ rút từ ví cá nhân đủ số dư với tài khoản ngân hàng đã liên kết. Chưa có chức năng rút doanh thu sàn.
- `BR-26` Với cùng điều kiện BR-25, hoàn toàn bộ tiền cọc thuê về ví người thuê một lần qua `DEPOSIT_REFUND`. Khi hoàn cả đơn, cọc đã nằm trong `ORDER_REFUND`.
- `BR-27` (**Chuẩn hóa tên chủ TK — 0đ**): Cả frontend (`onBlur` + submit) lẫn backend (`WalletService.normalizeAccountName`) tự động bỏ dấu tiếng Việt, chuyển `đ/Đ → D`, rút gọn khoảng trắng và `UPPERCASE` (`"Phạm Hữu Cảnh"` → `"PHAM HUU CANH"`).
- `BR-28` (**BankGateway Account Lookup**):
  - Backend gọi `POST https://api.bankgateway.vn/api/v1/lookup` (bật `HttpClient.Redirect.NORMAL` để tránh lỗi `308` từ `.org` → `.vn`), truyền `X-API-Key` và `Idempotency-Key` (UUID), **không bao giờ để key lộ ra frontend hoặc log**.
  - Hạn mức phụ thuộc gói dịch vụ. Khi nhận `402`, giao diện cho phép nhập tay.
- `BR-29` (**Rút tiền & Đối soát PayOS Payout**):
  - Rút số tiền nguyên đồng đạt `MIN_WITHDRAWAL_AMOUNT` hiện hành. Khóa chống gửi trùng trong 10 giây và đóng băng tiền khi tạo lệnh `PENDING`.
  - Hỗ trợ liên kết giao dịch hoàn tiền/cọc (`refundTransactionId`).
  - Khi `PAYOS_PAYOUT_ENABLED=false`: Admin chuyển khoản thủ công, nhập `referenceCode` rồi duyệt (`COMPLETED`).
  - Khi `PAYOS_PAYOUT_ENABLED=true`: dùng bộ key chi riêng (`PAYOS_PAYOUT_*`), lần gửi đầu gán mã `CH-{UUID}`, chuyển `PROCESSING`. Tác vụ `@Scheduled(fixedDelay = 30000)` (`PayOsTransfers`) tự động tra cứu đối soát tối đa **20 lệnh/lượt** (chỉ đọc trạng thái, không gửi trùng). Nếu PayOS báo thất bại/hủy/đảo → `REJECTED` và hoàn tiền về số dư khả dụng.

---

## 3.9 `FR-LOCKER` — Smart Locker, Kiosk, Digital Twin 3D & IoT MQTT

| Mã | Tên chức năng | Tác nhân | Endpoint / Route |
| --- | --- | --- | --- |
| `FR-LOCKER-01` | Xem danh sách/trạng thái tủ & ngăn tại Kiosk | `GUEST`, `DEVICE` | `GET /api/v1/kiosk/lockers`, `/{id}/status`, `/compartments` · `/kiosk` |
| `FR-LOCKER-02` | Phiên gửi/nhận hàng (2 pha: mở → xác nhận/mở lại/hủy) | `GUEST`, `DEVICE` | `POST /sessions/deposit\|pickup`, `/{token}/confirm\|reopen\|cancel` |
| `FR-LOCKER-03` | Demo độc lập, chọn ngăn, nhập PIN mẫu 123456, mở cửa, gửi hoặc lấy đồ và đóng cửa. Tải lại để đặt lại mô phỏng. | `GUEST` | `/smart-locker` |
| `FR-LOCKER-04` | Đồng bộ lệnh & sự kiện offline cho ESP32 | `DEVICE` | `GET /device/commands`, `POST /events/sync` |
| `FR-LOCKER-05` | Giám sát MQTT TLS (`status`, `events`, `cmd`) | `DEVICE`, `Backend` | `campushub/lockers/{id}/status\|events\|cmd` |
| `FR-LOCKER-06` | Quản lý tủ/ngăn, xoay `deviceSecret` & xử lý sự cố | `ADMIN` | `/api/v1/lockers/**`, `/device-secret/rotate`, `/admin/locker-incidents/{id}/resolve` |

**Quy tắc nghiệp vụ:**
- `BR-30`: Nhập sai OTP liên tiếp **`5` lần** (`KIOSK_MAX_FAILED_ATTEMPTS`) → khóa tạm Kiosk **`10` phút** (`KIOSK_LOCKOUT_MINUTES`).
- `BR-31`: Mã nhận hàng lưu DB dạng mã hóa AES (`PICKUP_ENCRYPTION_KEY`) kèm hash SHA để xác thực.
- `BR-32`: Khi MQTT nhận sự kiện `TAMPER_DOOR_OPEN` từ topic `/events`, backend tự động tạo sự cố `LockerIncident` loại `SECURITY_CONCERN` để Admin xử lý.
- `BR-33`: Xoay khóa `deviceSecret` sinh chuỗi hex 64 ký tự mới, vô hiệu hóa ngay lập tức secret cũ.

---

## 3.10 `FR-DISPUTE` — Khiếu nại (`Dispute`)

| Mã | Tên chức năng | Tác nhân | Endpoint / Route |
| --- | --- | --- | --- |
| `FR-DISPUTE-01` | Mở khiếu nại trên đơn của mình | `STUDENT` bên mua hoặc thuê | `POST /api/v1/orders/{orderId}/disputes` |
| `FR-DISPUTE-02` | Xem & giải quyết khiếu nại | `ADMIN` | `POST /api/v1/admin/disputes/{id}/resolve` · `/admin/disputes` |

**Quy tắc nghiệp vụ:**
- `BR-34`: Lý do hợp lệ gồm: `EMPTY_COMPARTMENT`, `DAMAGED_ITEM`, `WRONG_ITEM`, `COUNTERFEIT`, `OTHER`.
- `BR-35` Khiếu nại `OPEN` chặn cả giải ngân và hoàn cọc thông thường. Tiền đã cộng ví không tự thu hồi.
- `BR-36`: Admin chỉ có 2 phương án kết thúc:
  1. `RESOLVED_REFUND_BUYER` hoàn toàn bộ giá và cọc của đơn đã trả tiền, hủy đơn và vô hiệu mã giao nhận. Nếu đã giải ngân hoặc hoàn cọc, trả `ORDER_REFUND_REQUIRES_RECONCILIATION` và giữ vụ việc mở.
  2. `RESOLVED_PAYOUT_SELLER` đóng vụ việc. Khi đủ điều kiện BR-25, chủ đồ nhận tiền sau phí và người thuê nhận đủ cọc. Chưa có bồi thường từ cọc.

---

## 3.11 `FR-REVIEW`, `FR-NOTI`, `FR-ADMIN` — Đánh giá, Thông báo & Quản trị

- **`FR-REVIEW`:** Sau khi đơn hoàn tất, các bên đánh giá `1–5` sao kèm nhận xét (`POST /api/v1/orders/{orderId}/reviews`); xem công khai tại `/users/{userId}/reviews`, `/rating-summary`, `/products/{productId}/reviews`. Không cho phép đánh giá trùng trên cùng đơn.
- **`FR-NOTI`:** Chuông thông báo thời gian thực (polling `/unread-count`), đánh dấu đã đọc từng tin (`PATCH /{id}/read`) hoặc tất cả (`PATCH /read-all`).
- **`FR-ADMIN`:**
  - Dashboard tổng hợp (`/admin/dashboard`).
  - Quản lý người dùng & khóa/mở khóa (`/admin/users`), không cho phép tự khóa chính mình.
  - Cấu hình hệ thống động: phí bán/thuê (`PERCENT`/`PER_DAY`), hạn mức rút tối thiểu, giới hạn ảnh/video (`/admin/settings/fees|withdrawal|media`).
  - Quản lý danh mục (`/categories/all`, thêm/sửa/toggle hiển thị).
  - Nhật ký kiểm toán (`AuditLog`) truy vết theo thực thể và người dùng (`/admin/audit`).

# SRS-01 — Tổng quan Hệ thống, Phân quyền & Kiến trúc

> [SRS 3.0](README.md) · 24/12/2026 · Hiện trạng. Các thay đổi dự kiến được mô tả riêng trong [SRS-06](SRS-06-quan-ly-tai-chinh-va-doanh-thu.md), [SRS-07](SRS-07-ky-quy-va-boi-thuong-tien-coc.md) và [SRS-08](SRS-08-quy-trinh-xu-ly-tranh-chap.md).

## 1. Giới thiệu & Phạm vi

### 1.1 Mục đích sản phẩm
**CampusHub** là nền tảng **mua bán, cho thuê đồ dùng học tập và sinh hoạt dành cho sinh viên**, kết hợp:
- **Sổ cái giữ tiền trung gian nội bộ** gắn với cổng thanh toán **PayOS (VietQR động)** và cơ chế **Admin duyệt rút tiền** (thủ công hoặc PayOS Payout tự động).
- **Mạng lưới tủ thông minh Smart Locker (IoT / ESP32 + Kiosk web + Digital Twin 3D)** giúp giao nhận không cần gặp mặt trực tiếp, hạn chế bom hàng và tranh chấp.
- **Xác minh danh tính eKYC tự động** bằng dịch vụ **Python OCR (`PaddleOCR`) + chống giả mạo khuôn mặt (`MiniFASNet ONNX`)**.
- **Trải nghiệm khám phá kép:** chế độ lưới thương mại truyền thống (`LIST`) và không gian hành lang cong **`GALLERY 3D`** (Three.js, lazy-load).

### 1.2 Trong phạm vi (In Scope)
- Quản lý tài khoản, xác minh email, đăng nhập JWT Cookie HTTP-only, Google OAuth 2.0, quên/đổi mật khẩu.
- eKYC tự động qua OCR CCCD + liveness + so khớp khuôn mặt, kèm duyệt/từ chối thủ công bởi Admin.
- Sàn giao dịch: đăng tin Bán (`SALE`), Cho thuê (`RENT`), hoặc Bán & Cho thuê (`BOTH`), đính kèm ảnh/video Cloudinary, tìm kiếm/lọc/lưu tìm kiếm, chế độ `Gallery 3D`.
- Đàm phán giá (`Offer` / `Counter` / `Accept` / `Reject` / `Cancel`).
- Đơn hàng mua & thuê gắn tủ Smart Locker, trò chuyện theo đơn (`OrderMessage`), tự động hết hạn đơn quá hạn (`48h`).
- Thanh toán PayOS (Pay-in VietQR + Webhook HMAC/SDK), chế độ mô phỏng chỉ ở profile `dev`.
- Ví cá nhân, tính phí theo đơn, liên kết ngân hàng, tra cứu tên và rút tiền qua Admin duyệt thủ công hoặc PayOS Payout.
- Khiếu nại (`Dispute`) và đánh giá 2 chiều (`Review`).
- Vận hành tủ Smart Locker: Kiosk công khai, Digital Twin 3D, Offline OTP, giao tiếp MQTT TLS với ESP32, phát hiện sự cố (`LockerIncident`).
- Quản trị hệ thống: Dashboard, quản lý người dùng, danh mục, tủ/ngăn, cấu hình phí/rút tiền/media, Audit Log.

### 1.3 Ngoài phạm vi (Out of Scope ở phiên bản `2.0`)
- Tài khoản ký quỹ ngân hàng độc lập (independent escrow account) theo từng đơn hàng.
- Sổ doanh thu riêng và lệnh rút phí sàn trong ứng dụng.
- Chia tỷ lệ bồi thường / khấu trừ một phần tiền cọc tự động khi xử lý khiếu nại đồ thuê.
- Ứng dụng di động native iOS/Android (hiện dùng Web Responsive + PWA).
- Quản lý vận chuyển bên thứ ba ngoài mạng lưới tủ nội bộ trường học.

### 1.4 Thuật ngữ & Định nghĩa

| Thuật ngữ | Giải nghĩa |
| --- | --- |
| **Tiền chờ giải ngân** | Thu qua PayOS vào tài khoản của sàn. Hệ thống theo dõi nghĩa vụ qua đơn đã thanh toán và giao dịch ví. Chưa có tài khoản ký quỹ ngân hàng độc lập. |
| **Pay-in / Payout** | **Pay-in:** thu tiền khách hàng qua mã VietQR PayOS. **Payout:** chi tiền từ quỹ chi (ví Bảo Kim liên kết PayOS) về tài khoản ngân hàng người dùng. |
| **Tiền cọc thuê** | Thu cùng tiền thuê của đơn `RENTAL`, miễn phí sàn và hoàn toàn bộ cho người thuê khi đủ điều kiện tại BR-25 và BR-26. |
| **Bank Lookup** | Tra cứu tên chủ tài khoản ngân hàng theo thời gian thực qua Napas 24/7 (`BankGateway`). |
| **Pickup / Deposit Code** | Mã OTP 1 lần (được mã hóa AES trong DB + lưu hash để xác thực) dùng mở ngăn tủ gửi hoặc nhận hàng. |
| **Offline OTP** | Mã dự phòng cho phép xác thực giao nhận khi tủ mất kết nối mạng tạm thời, sau đó đồng bộ sự kiện (`events/sync`). |
| **eKYC** | Xác minh danh tính điện tử: đọc CCCD (OCR) → kiểm tra người thật (liveness/anti-spoofing) → so khớp khuôn mặt. |

---

## 2. Tác nhân & Ma trận Phân quyền (RBAC)

### 2.1 Danh sách tác nhân

| Tác nhân | Mã | Mô tả |
| --- | --- | --- |
| **Khách (chưa đăng nhập)** | `GUEST` | Xem chợ công khai, tìm kiếm, xem chi tiết sản phẩm, trải nghiệm `Gallery 3D`, xem đánh giá, dùng màn Kiosk & mô phỏng 3D. |
| **Sinh viên / Thành viên** | `STUDENT` | Đóng cả 2 vai: Người bán/cho thuê (`Seller`) và Người mua/thuê (`Buyer`). Truy cập ví, tin đăng, offer, đơn hàng, chat, khiếu nại, đánh giá, eKYC. |
| **Quản trị viên** | `ADMIN` (`ROLE_ADMIN`) | Toàn quyền quản trị hệ thống: Dashboard, người dùng, KYC thủ công, danh mục, cấu hình phí/rút tiền/media, duyệt rút tiền, xử lý khiếu nại, quản lý tủ/ngăn/sự cố, Audit Logs. |
| **Kiosk / Thiết bị IoT (ESP32)** | `DEVICE` | Giao tiếp với `/api/v1/kiosk/**` và MQTT TLS `8883` (xác thực qua `deviceSecret` sau khi Admin xoay khóa). |
| **Cổng PayOS** | `PAYOS` | Gửi webhook xác nhận thanh toán đã ký tới `POST /api/v1/payments/payos/webhook`; nhận lệnh chi Payout. |
| **BankGateway API** | `BANKGW` | Nhận truy vấn `POST https://api.bankgateway.vn/api/v1/lookup` từ backend kèm `X-API-Key` và `Idempotency-Key`. |

### 2.2 Ma trận phân quyền chính

| Nhóm chức năng | `GUEST` | `STUDENT` | `ADMIN` | `DEVICE` | `PAYOS` |
| --- | :---: | :---: | :---: | :---: | :---: |
| Xem sản phẩm, danh mục, Gallery 3D, reviews | ✔ | ✔ | ✔ | — | — |
| Đăng ký / Đăng nhập / Google OAuth / Quên MK | ✔ | ✔ | ✔ | — | — |
| Đăng tin, sửa/ẩn/đánh dấu đã bán tin của mình | — | ✔ *(chỉ chủ tin)* | ✔ | — | — |
| Gửi/phản hồi/chấp nhận Offer | — | ✔ *(liên quan)* | — | — | — |
| Tạo đơn, thanh toán, mở khiếu nại | — | ✔ (bên mua hoặc thuê) | — | — | — |
| Chat, đánh giá theo điều kiện của đơn | — | ✔ (hai bên) | — | — | — |
| eKYC (`/api/v1/identity/attempts/**`) | — | ✔ | — | — | — |
| Ví cá nhân, liên kết ngân hàng, tra cứu tên, yêu cầu rút | — | ✔ (ví mình) | ✔ (ví mình) | — | — |
| Sử dụng Kiosk gửi/nhận bằng OTP | ✔ | ✔ | ✔ | ✔ | — |
| Đồng bộ sự kiện offline / nhận lệnh MQTT tủ | — | — | — | ✔ | — |
| Webhook thanh toán | — | — | — | — | ✔ *(đã ký)* |
| Dashboard, quản lý User/KYC, Danh mục, Settings | — | — | ✔ | — | — |
| Duyệt/từ chối Payout & Xử lý Dispute | — | — | ✔ | — | — |
| CRUD Tủ/Ngăn, Rotate Device Secret, Resolve Incident | — | — | ✔ | — | — |
| Xem Audit Logs | — | — | ✔ | — | — |

---

## 3. Kiến trúc Hệ thống & Triển khai

### 3.1 Sơ đồ kiến trúc triển khai (Docker Compose)

```mermaid
flowchart LR
    Web["Trình duyệt (Web / PWA)"] -->|HTTP 80 / HTTPS Edge| N["Nginx 1.27 Alpine · 80"]
    UI["Frontend Builder (Node 22)"] -->|Build tĩnh| Vol[("Volume frontend_dist")]
    N --> Vol
    N -->|/api/| B["Spring Boot 3.4.1 (Java 17) · 8080"]
    B --> DB[("PostgreSQL 16 Alpine · 5432")]
    B -->|OCR_API_KEY| OCR["FastAPI OCR (Python 3.11) · 7860"]
    B -->|MQTT tcp:1883| M["Eclipse Mosquitto 2"]
    L["Tủ thông minh ESP32 / Sim"] -->|MQTT TLS · 8883| M
    B -->|HTTPS egress| P["PayOS (Pay-in & Payout)"]
    B -->|HTTPS egress| BG["BankGateway (Napas Lookup)"]
    B -->|HTTPS egress| CL["Cloudinary (Media)"]
    P -->|Webhook HTTPS / ngrok| N
```

### 3.2 Phân tách mạng Docker
- **`internal` (`internal: true`):** cô lập `postgres`, `ocr`, giao tiếp nội bộ giữa `nginx`, `backend`, `mosquitto`. Không mở cổng DB/OCR ra máy host.
- **`backend_egress`:** cho phép riêng `backend` gọi HTTPS ra bên ngoài (PayOS, BankGateway, Cloudinary, Google OAuth, SMTP). Không publish cổng `8080` ra host.
- **`external`:** chỉ mở cổng `80` (`nginx`) và `8883` (`mosquitto` TLS).

### 3.3 Ngăn xếp công nghệ (As-Built)

| Tầng / Repo | Công nghệ & Phiên bản thực tế |
| --- | --- |
| **Backend (`CampusHub-Backend`)** | Java 17, Spring Boot `3.4.1`, Spring Security, Spring Data JPA, Hibernate `6.6.4`, Flyway (`V1`–`V30`), JJWT `0.12.3`, Caffeine Cache, Redis (tùy chọn `REDIS_ENABLED`), Eclipse Paho MQTT, PayOS SDK |
| **Frontend (`CampusHub-Frontend`)** | React `19.2.8`, TypeScript `~6.0.2`, Vite `8.3.x`, Tailwind CSS `4.3.3`, TanStack Query `5.104`, React Router `7.18`, React Hook Form + Zod `4.6`, Three.js `0.187` (Smart Locker 3D & Gallery 3D), MapLibre GL `6.22`, `vite-plugin-pwa` `2.0`, `jsqr`, `qrcode.react`, `oxlint` |
| **OCR / eKYC (`CampusHub-OCR`)** | Python `3.11`, FastAPI `0.156.8`, Uvicorn `0.54`, PaddleOCR `2.8.1`, PaddlePaddle `2.6.2`, OpenCV `4.11`, MiniFASNetV1SE ONNX, RapidFuzz `3.14.6`, Pillow `13` |
| **IoT Simulator (`CampusHub-Locker-Sim`)** | ESP32 (`espressif32`, Arduino), `HX711` (load cell), `LiquidCrystal_I2C`, `ESP32Servo`, `ArduinoJson 7.2`, `PubSubClient 2.8` |
| **Hạ tầng (`CampusHub-Deployment`)** | Docker Compose v2, PostgreSQL `16-alpine`, Nginx `1.27-alpine`, Eclipse Mosquitto `2` (TLS `8883`) |

### 3.4 Khác biệt cấu hình `dev` vs `prod`

| Biến / Cấu hình | Profile `dev` | Profile `prod` *(mặc định trong Docker Compose)* |
| --- | --- | --- |
| `app.payos.simulation-enabled` | Theo `PAYOS_SIMULATION_ENABLED` (`true`) | **Cố định `false`** (tắt giả lập) |
| `app.jwt.cookie-secure` | `false` | **`true`** (chỉ gửi cookie trên HTTPS / `localhost`) |
| `springdoc.swagger-ui.enabled` | `true` | **`false`** (tắt tài liệu API công khai) |
| `app.order.require-payment-for-fulfillment` | Theo env (`true`) | **Cố định `true`** |
| `PAYOS_PAYOUT_ENABLED` | `false` (thủ công) | `false` mặc định; chỉ bật `true` khi có bộ key chi riêng + quỹ chi |
| `BANK_LOOKUP_ENABLED` | `false` mặc định | `true` khi cấu hình `BANK_LOOKUP_BASE_URL=https://api.bankgateway.vn` + `BANK_LOOKUP_API_KEY` |
| `REDIS_ENABLED` | `false` (in-memory fallback) | `false` mặc định (có thể bật Redis ngoài) |

### 3.5 Tài khoản & Tham số nghiệp vụ mặc định (DB Seed)

| Tham số (`system_settings`) | Giá trị mặc định | Mô tả |
| --- | --- | --- |
| `SALE_COMMISSION_PERCENT` | `5.0` | Hoa hồng đơn bán (`5%`) |
| `RENTAL_FEE_MODE` | `PERCENT` | Chế độ tính phí thuê (`PERCENT` hoặc `PER_DAY`) |
| `RENTAL_FEE_VALUE` | `10.0` | Giá trị phí thuê (`10%` tiền thuê nếu `PERCENT`, không thu trên cọc) |
| `MIN_WITHDRAWAL_AMOUNT` | `50000.00` | Giá trị khởi tạo V20. Đọc cấu hình đang áp dụng khi tạo yêu cầu. |
| `MAX_PRODUCT_IMAGES` | `5` | Số ảnh mô tả tối đa mỗi sản phẩm |
| `MAX_PRODUCT_VIDEOS` | `1` | Số video tối đa mỗi sản phẩm |
| `ALLOW_PRODUCT_VIDEO` | `true` | Bật/tắt tải video sản phẩm |
| `MAX_VIDEO_SIZE_MB` | `50` | Dung lượng video tối đa (`MB`) |

# SRS-05 — Đánh giá Hệ thống, Gap Analysis & Lộ trình Cải tiến

> **Ghi chú BA:** Theo đúng nguyên tắc đặc tả tách biệt đánh giá, toàn bộ nội dung nhận định, khoảng trống (*gap*), rủi ro và khuyến nghị dưới đây được tách riêng khỏi phần đặc tả `SRS-01` → `SRS-04`.

---

## 1. Đánh giá Tổng quan (Điểm mạnh hiện tại)

| Khía cạnh | Mức độ | Nhận định thực tế từ mã nguồn |
| --- | --- | --- |
| **Kỷ luật toàn vẹn tài chính** | ⭐⭐⭐⭐⭐ | Rất chắc tay so với mặt bằng đồ án/MVP: khóa Pessimistic Lock, khóa Idempotency, tách biệt key Pay-in vs Payout, mã chống trùng `CH-{UUID}`, đối soát `PROCESSING` định kỳ 30s, cấm `simulate-success` trên `prod`, chấp nhận gói tin xác thực webhook PayOS `orderCode=123` sau khi verify chữ ký. |
| **Kiến trúc & Bảo mật hạ tầng** | ⭐⭐⭐⭐½ | Phân tách mạng Docker (`internal`, `backend_egress`, `external`), cô lập PostgreSQL & OCR, mã hóa AES mã OTP tủ, xoay khóa `deviceSecret`, phát hiện `TAMPER_DOOR_OPEN` qua MQTT TLS `8883`. |
| **Trải nghiệm người dùng & Điểm nhấn demo** | ⭐⭐⭐⭐½ | Tối ưu PWA precache xuống `~1.49 MiB`, `Gallery 3D` lazy-load rất mượt, `BankGateway` tra cứu tên chủ TK miễn phí 100 lượt/tuần qua Telegram kèm chuẩn hóa không dấu 0đ, `MyListings` phân biệt rõ `SALE`/`RENT`/`BOTH`, `CurrencyInput` và `ImageUpload` có progress `%` thật. |
| **Độ sẵn sàng vận hành thực tế** | ⭐⭐⭐½ | Đủ tốt để chạy thử nghiệm nội bộ/pilot quy mô nhỏ trong khuôn viên trường, nhưng còn một số khoảng trống nghiệp vụ & pháp lý cần xử lý trước khi mở rộng tiền thật (chi tiết ở mục 2). |

---

## 2. Phân tích Khoảng trống (Gap Analysis) & Rủi ro

| Mã | Mức độ | Hiện trạng trong code | Tác động / Rủi ro | Khuyến nghị giải quyết |
| --- | --- | --- | --- | --- |
| `GAP-01` | **P1 — Cao** | `DisputeService.resolveDispute` chỉ có 2 nhánh: **Hoàn 100% cho Buyer** hoặc **Bác khiếu nại (vẫn hoàn 100% cọc cho Buyer)**. | Ở luồng **cho thuê**, nếu người thuê làm hỏng nhẹ/mất phụ kiện, Admin **chưa thể khấu trừ một phần hoặc toàn bộ tiền cọc đền bù** cho chủ đồ. | Bổ sung resolution `RESOLVED_PARTIAL_COMPENSATION` (truyền `compensationAmount` ∈ `[0, depositAmount]`, chia sang ví Owner và phần còn lại hoàn Renter) kèm test biên & audit log. |
| `GAP-02` | **P1 — Cao** | Khi dùng `BankGateway Lookup`, kết quả mới chỉ auto-fill vào ô `accountName` trên UI — **chưa lưu cờ `nameVerified` + chưa tự so khớp với `user.fullName` (eKYC)**. | User vẫn có thể sửa lại tên sau khi tra cứu, hoặc rút tiền về STK người khác mà Admin khó phát hiện ngay. | Lưu `bank_account_verified` + `verified_owner_name` trong `user_bank_accounts`; gắn nhãn cảnh báo ở `/admin/payouts` nếu lệch tên với CCCD eKYC. |
| `GAP-03` | **P1 — Cao** | Không có cache ở DB/Redis cho kết quả `BankGateway Lookup` (mỗi lần bấm `Kiểm tra tên` là gọi 1 request mới). | Dễ tiêu hao nhanh hạn mức **100 lượt free/tuần** khi user bấm lặp lại cùng một STK. | Cache kết quả `(bankCode, accountNumber) → accountName` trong DB/Caffeine TTL `24h–7 ngày`. |
| `GAP-04` | **P1 — Cao** | Chưa có báo cáo đối soát tổng nghĩa vụ ví vs số dư thực tế tại PayOS/Bảo Kim (thu, chi, phí, phí sàn `5%/10%`, hoàn cọc). | Khi chạy tiền thật nhiều đơn, Admin khó biết chính xác tổng tiền **của user đang gửi giữ** vs **doanh thu phí sàn được phép rút riêng**. | Thêm màn `/admin/reconciliation` tổng hợp: `Tổng số dư ví user + Tổng đóng băng + Tổng cọc đang giữ = Nghĩa vụ phải có trong TK PayOS/Bảo Kim`. |
| `GAP-05` | **P2 — Trung bình** | `WalletPage`, `ProductForm`, `MyListings` dùng một số góc vuông (`rounded-none`), trong khi `Navbar` và nút chính dùng `rounded-full`. | Ngôn ngữ bo góc hơi thiếu đồng nhất giữa các màn hình. | Chốt 1 hệ design token bo góc thống nhất (`rounded-xl` cho card/modal, `rounded-lg` cho input, `rounded-full` cho CTA/pill). |
| `GAP-06` | **P2 — Trung bình** | `PWA Service Worker` (`generateSW`) cache mạnh nên người dùng thường khó nhận bản cập nhật mới sau khi deploy. | User dễ thấy giao diện cũ / lỗi API lệch version (đã gặp thực tế khi cập nhật nút `Kiểm tra tên`). | Bật `registerType: 'prompt'` + banner toast *"Có phiên bản mới — bấm Tải lại"* khi `sw.js` cập nhật. |
| `GAP-07` | **P2 — Trung bình** | `ProductController` & `OrderService` chưa có kiểm thử tự động (integration test) phủ hết case biên cho: PayOS ping `orderCode=123`, `BankLookupService` (`200`, `308`, `402`), và `WalletService.normalizeAccountName`. | Có nguy cơ regression khi refactor sau này. | Bổ sung unit test JUnit/MockMvc cho 3 luồng vừa thêm (`PaymentWebhookPingTest`, `BankLookupServiceTest`, `WalletNormalizationTest`). |
| `GAP-08` | **P2 — Trung bình** | Chưa tách biệt cảnh báo quá hạn trả đồ thuê (`dueReturnAt` quá hạn) & tính phí phạt trễ tự động. | Đơn thuê quá hạn chỉ dừng ở `RENTING`, phụ thuộc nhắc nhở thủ công. | Thêm scheduler nhắc hạn trước `24h` và đánh dấu `OVERDUE` trên `/orders` & `/admin/dashboard`. |
| `GAP-09` | **P0 — Pháp lý** | Tiền khách hàng đang nằm chung tài khoản ngân hàng PayOS của chủ sàn (không phải tài khoản ký quỹ ngân hàng độc lập). | Nếu mở rộng ra ngoài quy mô thử nghiệm/nội bộ trường học, có thể chạm quy định trung gian thanh toán / quản lý tiền khách hàng. | Xác nhận phương án pháp lý & hợp đồng với PayOS/ngân hàng trước khi mở rộng công khai thu tiền thật quy mô lớn. |
| `GAP-10` | **P2 — Thấp** | Ở chế độ local Docker Compose dùng `SPRING_PROFILES_ACTIVE=prod`, nhưng chưa có profile/override `docker-compose.local.yml` cho Mailpit (SMTP test link verify email / quên mật khẩu). | Tester local khó test full luồng `AUTH-02` và `AUTH-06` qua email thật. | Thêm tệp `docker-compose.dev.yml` tùy chọn chạy kèm `axllent/mailpit` (cổng `1025`/`8025`). |

---

## 3. Lộ trình Đề xuất (Prioritized Roadmap)

| Giai đoạn | Mục tiêu | Hạng mục cụ thể |
| --- | --- | --- |
| **Ngắn hạn (1–2 tuần — Chuẩn bảo vệ / pilot)** | An toàn hồi quy & minh bạch đối soát | `GAP-03` (cache Bank Lookup), `GAP-06` (banner cập nhật PWA), `GAP-07` (unit test cho các thay đổi mới), `GAP-10` (Mailpit local). |
| **Trung hạn (3–6 tuần — Hoàn thiện luồng thuê & rủi ro)** | Xử lý tranh chấp thực tế | `GAP-01` (chia/khấu trừ một phần tiền cọc), `GAP-02` (đối chiếu tên TK vs eKYC + cảnh báo Admin), `GAP-04` (trang đối soát nghĩa vụ ví vs số dư PayOS), `GAP-08` (nhắc hạn trả đồ thuê). |
| **Dài hạn (Trước khi thương mại hóa)** | Pháp lý & nhất quán sản phẩm | `GAP-09` (tư vấn pháp lý & đối tác giữ tiền trung gian), `GAP-05` (đồng bộ hoàn toàn design system bo góc trên toàn frontend). |

---

## 4. Kết luận BA

Ở thời điểm `2026-12-24`, **CampusHub đã vượt xa mức một bản demo CRUD thông thường**: luồng tiền PayOS thật (Pay-in + Webhook + Payout reconciliation), tra cứu tài khoản Napas 24/7, eKYC AI thực thụ, Smart Locker IoT qua MQTT TLS và không gian `Gallery 3D` đều đã vận hành end-to-end trên Docker.

Ưu tiên số một trước khi test mở rộng với người dùng thật là: **giữ tách biệt tuyệt đối DB test và DB thật**, hoàn thiện **đối soát nghĩa vụ ví (`GAP-04`)**, **bồi thường cọc một phần (`GAP-01`)**, và **kiểm thử hồi quy tự động (`GAP-07`)**.

# SRS-05 — Đánh giá Hệ thống, Gap Analysis & Lộ trình Cải tiến

> [SRS 3.0](README.md) · 24/12/2026 · Đánh giá và đề xuất ưu tiên.

> **Ghi chú BA:** Theo đúng nguyên tắc đặc tả tách biệt đánh giá, toàn bộ nội dung nhận định, khoảng trống (*gap*), rủi ro và khuyến nghị dưới đây được tách riêng khỏi phần đặc tả `SRS-01` → `SRS-04`.

---

## 1. Phạm vi đánh giá

Mã hiện tại có khóa giao dịch ví, ghi nhận phí theo đơn và đối soát lệnh chi. Cần kiểm chứng riêng tổng nghĩa vụ, quyền phê duyệt và khả năng phục hồi sau sự cố theo [SRS-09](SRS-09-acceptance-criteria-va-traceability.md).








---

## 2. Phân tích Khoảng trống (Gap Analysis) & Rủi ro

| Mã | Mức độ | Hiện trạng trong code | Tác động / Rủi ro | Khuyến nghị giải quyết |
| --- | --- | --- | --- | --- |
| `GAP-01` | P1 | Chỉ hoàn đủ cọc. | Không thể bồi thường theo thiệt hại. | SRS-07 cho phép từ 0 đến toàn bộ cọc. |
| `GAP-02` | **P1 — Cao** | Khi dùng `BankGateway Lookup`, kết quả mới chỉ auto-fill vào ô `accountName` trên UI — **chưa lưu cờ `nameVerified` + chưa tự so khớp với `user.fullName` (eKYC)**. | User vẫn có thể sửa lại tên sau khi tra cứu, hoặc rút tiền về STK người khác mà Admin khó phát hiện ngay. | Lưu `bank_account_verified` + `verified_owner_name` trong `user_bank_accounts`; gắn nhãn cảnh báo ở `/admin/payouts` nếu lệch tên với CCCD eKYC. |
| `GAP-03` | P1 | Thiếu cache tra cứu tên. | Tốn hạn mức dịch vụ. | Xem xét cache có thời hạn và kiểm soát truy cập. |
| `GAP-04` | P1 | Thiếu đối soát tổng nghĩa vụ. | Có thể chi nhầm tiền khách. | SRS-06 tính cả ví khả dụng, ví bị khóa, giá và cọc chưa phân bổ. |
| `GAP-05` | **P2 — Trung bình** | `WalletPage`, `ProductForm`, `MyListings` dùng một số góc vuông (`rounded-none`), trong khi `Navbar` và nút chính dùng `rounded-full`. | Ngôn ngữ bo góc hơi thiếu đồng nhất giữa các màn hình. | Chốt 1 hệ design token bo góc thống nhất (`rounded-xl` cho card/modal, `rounded-lg` cho input, `rounded-full` cho CTA/pill). |
| `GAP-06` | **P2 — Trung bình** | `PWA Service Worker` (`generateSW`) cache mạnh nên người dùng thường khó nhận bản cập nhật mới sau khi deploy. | User dễ thấy giao diện cũ / lỗi API lệch version (đã gặp thực tế khi cập nhật nút `Kiểm tra tên`). | Bật `registerType: 'prompt'` + banner toast *"Có phiên bản mới — bấm Tải lại"* khi `sw.js` cập nhật. |
| `GAP-07` | **P2 — Trung bình** | `ProductController` & `OrderService` chưa có kiểm thử tự động (integration test) phủ hết case biên cho: PayOS ping `orderCode=123`, `BankLookupService` (`200`, `308`, `402`), và `WalletService.normalizeAccountName`. | Có nguy cơ regression khi refactor sau này. | Bổ sung unit test JUnit/MockMvc cho 3 luồng vừa thêm (`PaymentWebhookPingTest`, `BankLookupServiceTest`, `WalletNormalizationTest`). |
| `GAP-08` | P2 | Có hạn trả, chưa có quy trình xử lý trễ. | Dễ quy trách nhiệm sai. | SRS-07 nhắc hạn và lưu bằng chứng, chưa tự động phạt. |
| `GAP-09` | P0 | Dùng chung tài khoản thu. | Chưa xác định điều kiện triển khai ngoài pilot. | Rà soát pháp lý và thỏa thuận đối tác trước khi mở rộng. |
| `GAP-10` | **P2 — Thấp** | Ở chế độ local Docker Compose dùng `SPRING_PROFILES_ACTIVE=prod`, nhưng chưa có profile/override `docker-compose.local.yml` cho Mailpit (SMTP test link verify email / quên mật khẩu). | Tester local khó test full luồng `AUTH-02` và `AUTH-06` qua email thật. | Thêm tệp `docker-compose.dev.yml` tùy chọn chạy kèm `axllent/mailpit` (cổng `1025`/`8025`). |
| `GAP-11` | P1 | Chưa có thời gian kiểm tra và quyền khiếu nại cho chủ đồ. | Cọc có thể đã hoàn khi phát hiện hỏng. | SRS-07 và SRS-08. |
| `GAP-12` | P1 | Chưa có sổ và lệnh chi doanh thu riêng. | Khó tách quyền tạo và duyệt. | SRS-06. |
| `GAP-13` | P1 | Hoàn sau giải ngân cần đối soát. | Có thể chi hai lần nếu xử lý tay sai. | SRS-08. |

---

## 3. Lộ trình Đề xuất (Prioritized Roadmap)

| Giai đoạn | Mục tiêu | Hạng mục cụ thể |
| --- | --- | --- |
| **Ngắn hạn (1–2 tuần — Chuẩn bảo vệ / pilot)** | An toàn hồi quy & minh bạch đối soát | `GAP-03` (cache Bank Lookup), `GAP-06` (banner cập nhật PWA), `GAP-07` (unit test cho các thay đổi mới), `GAP-10` (Mailpit local). |
| Trung hạn | Kiểm soát dòng tiền và tranh chấp | GAP-01, GAP-02, GAP-04, GAP-08, GAP-11 đến GAP-13. |
| **Dài hạn (Trước khi thương mại hóa)** | Pháp lý & nhất quán sản phẩm | `GAP-09` (tư vấn pháp lý & đối tác giữ tiền trung gian), `GAP-05` (đồng bộ hoàn toàn design system bo góc trên toàn frontend). |

---

## 4. Kết luận BA

Đối soát số dư đầu kỳ và kiểm thử các giao dịch đồng thời trước khi bật rút doanh thu.

Tách dữ liệu thử nghiệm khỏi dữ liệu thật. Các mục tiêu trong SRS-06 đến SRS-09 cần được nghiệm thu riêng.

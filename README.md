# CampusHub · Triển khai và vận hành

CampusHub hỗ trợ mua bán, cho thuê đồ và giao nhận qua tủ thông minh trong trường học. Repo này chứa [Docker Compose](docker-compose.yml), hướng dẫn vận hành và tài liệu thiết kế hệ thống.

**Mọi yêu cầu rút tiền đều cần Admin duyệt.** Mặc định, Admin chuyển khoản thủ công. Khi bật PayOS Payout, hệ thống gửi lệnh chi và theo dõi kết quả sau khi Admin xác nhận.

[Chuẩn bị](#chuẩn-bị) · [Khởi động](#khởi-động) · [Thanh toán](#thanh-toán-và-đối-soát-payos) · [Xử lý sự cố](#xử-lý-sự-cố) · [Tài liệu thiết kế](#tài-liệu-thiết-kế)

![Trình duyệt → Nginx → Spring Boot](docs/media/flow.svg)

Proxy ngoài chuyển yêu cầu tới Nginx. Nginx phục vụ giao diện từ volume frontend_dist và chuyển /api/ tới backend.

[Báo cáo và bảng kiểm thử](srs/docs/README.md)

![Mô phỏng trên web · Chọn ngăn B03, nhập PIN mẫu, đặt đồ rồi đóng cửa](https://raw.githubusercontent.com/canhhocit/CampusHub-Frontend/main/docs/media/locker.gif)

## Kiến trúc triển khai

```mermaid
flowchart LR
    Web["Trình duyệt"] --> Edge["HTTPS tại proxy ngoài"]
    Edge --> N["Nginx · 80"]
    UI["Frontend builder"] --> Vol[("frontend_dist")]
    N --> Vol
    N -->|/api/| B["Spring Boot · 8080"]
    B --> DB[("PostgreSQL · 5432")]
    B --> OCR["OCR · 7860"]
    B -->|MQTT nội bộ| M["Mosquitto"]
    L["Tủ thông minh"] -->|TLS · 8883| M
    B -->|HTTPS| P["PayOS"]
    P -->|Webhook| Edge
```

Compose công bố cổng HTTP 80 và MQTT TLS 8883. Backend dùng mạng riêng `backend_egress` để gọi dịch vụ bên ngoài. PostgreSQL và OCR chỉ tham gia mạng nội bộ. Dịch vụ `frontend` chạy một lần để ghi bản build vào volume dùng chung với Nginx.

## Chuẩn bị

Cài Docker Engine hoặc Docker Desktop với Compose v2. Theo mặc định, `CAMPUSHUB_ROOT=..` lấy thư mục cha của repo này làm thư mục gốc. Chuẩn bị đủ các đường dẫn sau trước khi chạy.

| Đường dẫn từ thư mục gốc | Nội dung |
| --- | --- |
| `CampusHub-Deployment/` | Compose và [mẫu biến môi trường](.env.example) |
| [CampusHub-Backend](https://github.com/canhhocit/CampusHub-Backend) | API, Flyway, xử lý đơn hàng và ví |
| [CampusHub-Frontend](https://github.com/canhhocit/CampusHub-Frontend) | Ứng dụng React và giao diện quản trị |
| [CampusHub-OCR](https://github.com/canhhocit/CampusHub-OCR) | Dịch vụ xác minh danh tính |
| `nginx/nginx.conf`, `nginx/conf.d/` | Cấu hình proxy, SPA và đường dẫn `/nginx-health` |
| `mosquitto/mosquitto.conf`, `mosquitto/config/passwd`, `mosquitto/certs/` | Cấu hình broker, tệp mật khẩu, `ca.crt`, `server.crt` và `server.key` |

Nginx và Mosquitto dùng tệp gắn từ máy chủ. Thư mục [examples](examples/) có ba tệp cấu hình mẫu. Khi cài mới, chép chúng vào thư mục gốc theo cấu trúc trong bảng trên. Nếu máy chủ đã có cấu hình, đối chiếu trước khi thay đổi. Tự cấp chứng chỉ và tạo tệp mật khẩu Mosquitto cho từng môi trường. Giữ khóa và mật khẩu ngoài Git. `MQTT_ENABLED` điều khiển kết nối của backend. Khi chạy toàn bộ stack, Mosquitto vẫn cần chứng chỉ và mật khẩu. [Firmware mô phỏng ESP32](https://github.com/canhhocit/CampusHub-iot) dùng để kiểm thử thiết bị riêng.

### Cấu hình môi trường

Chạy từ `CampusHub-Deployment` trong PowerShell. Các lệnh sau chỉ tạo tệp còn thiếu.

```powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
if (-not (Test-Path ../CampusHub-Backend/.env)) {
    Copy-Item ../CampusHub-Backend/.env.example ../CampusHub-Backend/.env
}
```

| Tệp | Biến cần kiểm tra |
| --- | --- |
| `CampusHub-Deployment/.env` | `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `ADMIN_EMAIL`, `ADMIN_PASSWORD`, `OCR_API_KEY` |
| Cùng tệp, cho web và thiết bị | `FRONTEND_URL`, `CORS_ALLOWED_ORIGINS`, `MQTT_ENABLED`, `MQTT_USERNAME`, `MQTT_PASSWORD` |
| `CampusHub-Backend/.env` | `JWT_SECRET`, `PICKUP_ENCRYPTION_KEY`, bộ khóa PayOS và cấu hình dịch vụ ngoài |

Thay các giá trị mẫu trước khi chạy. Compose truyền cùng `OCR_API_KEY` cho cả backend và OCR, đồng thời đặt `OCR_SERVICE_URL=http://ocr:7860`. Với frontend cùng tên miền, để trống `VITE_API_BASE_URL`. Mọi biến `VITE_*` đều có thể xuất hiện trong bản build công khai.

Xem [kế hoạch đồ án và kết quả kiểm thử](KE-HOACH-DO-AN.md) để theo dõi các bước nghiệm thu.

### Khởi tạo quản trị viên

Để trống `ADMIN_EMAIL` và `ADMIN_PASSWORD` nếu đã có tài khoản quản trị. Khi khởi tạo lần đầu, đặt cả hai trong tệp môi trường của Deployment và dùng mật khẩu riêng ít nhất 12 ký tự. Sau khi đăng nhập thành công, xóa hai giá trị khỏi cấu hình và tạo lại container backend. Thay đổi biến môi trường không cập nhật mật khẩu tài khoản cũ. Đổi mật khẩu đã dùng giá trị mẫu trước khi mở truy cập.

Quyền chi doanh thu mặc định để trống. Xem [hướng dẫn phân quyền và đối soát](srs/van-hanh-v31.md) trước khi đặt các biến `APP_FINANCE_*`.

## Khởi động

```powershell
docker compose config --quiet
docker compose up -d --build
docker compose ps -a
Invoke-RestMethod http://localhost/nginx-health
Invoke-RestMethod http://localhost/api/v1/ping
docker compose exec ocr curl -fsS http://localhost:7860/api/v1/health
```

Kiểm tra `frontend` kết thúc với mã 0 và các dịch vụ còn lại báo `healthy`. Compose chạy backend với profile `prod`, tắt thanh toán giả lập và dùng cookie bảo mật. Cần cấu hình HTTPS ở proxy ngoài để sử dụng tên miền công khai và nhận webhook.

Để xem log hoặc dừng dịch vụ mà vẫn giữ dữ liệu trên volume, dùng các lệnh sau.

```powershell
docker compose logs --tail=100 backend nginx ocr
docker compose down
```

Sao lưu PostgreSQL trước khi nâng cấp. Giữ lại khóa mã hóa mã nhận hàng. Tránh dùng `down -v` trên hệ thống có dữ liệu cần giữ.

## Thanh toán và đối soát PayOS

Backend đọc cấu hình từ `CampusHub-Backend/.env`. Xem tên biến trong [tệp mẫu](https://github.com/canhhocit/CampusHub-Backend/blob/main/.env.example). Giữ khóa bí mật ở backend. Dùng cơ sở dữ liệu riêng cho thử nghiệm để tiền giả lập không trở thành số dư có thể rút thật.

### Thay đổi từ V32 và V33

Triển khai backend và frontend cùng phiên bản. Kiểm tra Flyway đã áp dụng đến V33. Không sửa checksum các bản cũ.

- **V32.** Ảnh thẻ và selfie mới được ghi vào `identity_media` trong cùng giao dịch với hồ sơ. Chỉ Admin được đọc bằng `GET /api/v1/admin/identity-media/{id}`. Giao diện duyệt dùng token đăng nhập, thu hồi URL tạm khi đóng. Đường dẫn web `/verify-identity` vẫn hoạt động. API cũ `POST /api/v1/users/verify-identity` trả 410 khi gửi liên kết ngoài.
- **Dữ liệu cũ.** V32 không sao chép hay thu hồi ảnh Cloudinary đã tải lên. Quy tắc cho tệp cục bộ cũ chỉ nhận dạng tiền tố `kyc-` trong `/uploads/images/`. Kiểm kê các bản cũ, quyền đọc bản sao lưu và thời hạn lưu trước khi sử dụng hồ sơ thật. Theo dõi dung lượng PostgreSQL vì mỗi lần gửi thành công lưu hai ảnh.
- **V33.** `POST /api/v1/wallet/withdraw` nhận thêm `requestId` dạng UUID. Khi mất phản hồi, gửi lại cùng mã, số tiền, mã tài khoản nhận và mã giao dịch hoàn tiền. Kết quả là yêu cầu ban đầu. Thay nội dung với cùng mã trả 409. Phạm vi duy nhất là từng người dùng. Trình duyệt lưu mã tạm trong cùng tab cho đến khi có phản hồi thành công. Nếu đóng tab, chặn bộ nhớ trình duyệt hoặc dùng ứng dụng cũ, kiểm tra lịch sử trước khi gửi lại.

### Chạy kiểm thử QA

Chạy trong thư mục Deployment với stack `campushub-qa` đang hoạt động, web trên 127.0.0.1 cổng 18080 và Mailpit cổng 18025. Cài Python với requests, Pillow, Playwright và Chrome. Các bài thử dùng tài khoản mới và không cần mật khẩu demo.

| Lệnh | Phạm vi | Lượt đăng ký |
| --- | --- | --- |
| `python -B check_private_media.py` | Quyền xem ảnh, thu hồi quyền trong phiên, Chrome và ảnh PNG tổng hợp | 2 |
| `python -B check_withdrawal.py` | Yêu cầu đồng thời, hai Admin từ chối, đối chiếu ví và lịch sử trên PostgreSQL QA. Chỉ dùng chế độ thủ công | 3 |
| `python -B check_withdraw_ui.py` | Mất phản hồi, tải lại cùng tab ở bốn chiều rộng. Chrome sử dụng API mô phỏng | 0 |
| `python -B check_review_ui.py` | Chrome giả lập lỗi tải ảnh 403, thử lại và kiểm tra nút duyệt ở bốn chiều rộng | 0 |
| `python -B check_identity.py` | Thẻ tổng hợp và luồng từ chối khung hình không có khuôn mặt | 1 |
| `python -B verify_backend_qa.py` | Maven Verify ngoại tuyến với PostgreSQL tạm và trạng thái OCR của stack QA | 0 |

Để chạy `verify_backend_qa.py`, cần có JDK 17, Maven đã tải các phụ thuộc của profile `postgres-integration`, Docker và cổng 8081 trống. Script dùng đường dẫn nội bộ `/api/v1/health` của OCR qua Nginx chỉ mở ở 127.0.0.1. PostgreSQL thử nghiệm dùng cổng cục bộ ngẫu nhiên. Script đóng hai container tạm khi kết thúc. Xem kết quả trong `qa-verify.log`.

Backend giới hạn 5 lần đăng ký trong 15 phút theo địa chỉ kết nối. Chia các kịch bản thành hai lượt và chờ hết cửa sổ giới hạn nếu nhận 429. Không đưa số bước tạo tài khoản vào thống kê số nghiệp vụ độc lập.

### Thu tiền

- Cấu hình `PAYOS_CLIENT_ID`, `PAYOS_API_KEY`, `PAYOS_CHECKSUM_KEY`, `PAYOS_RETURN_URL`, `PAYOS_CANCEL_URL`. Đặt `PAYOS_SIMULATION_ENABLED=false` trên môi trường dùng tiền thật.
- Đăng ký webhook HTTPS công khai tại `/api/v1/payments/payos/webhook`. Kiểm tra mã đơn, số tiền và trạng thái sau khi PayOS gửi thông báo. Trang chuyển hướng về ứng dụng không xác nhận thanh toán.
- Hệ thống ghi nhận khoản đã thu theo đơn. Khoản của người bán chỉ vào ví khi đơn đủ điều kiện hoàn tất và không có khiếu nại mở. Cơ chế này không tạo tài khoản ký quỹ độc lập.
- Tiền hoàn và cọc được ghi có vào ví. Với khoản đủ hạn mức, người dùng có thể chọn chuyển khoản ngay trong lịch sử giao dịch. Yêu cầu vẫn qua Admin duyệt và dùng số dư khả dụng. Đây là lệnh chuyển đến tài khoản người dùng chọn, không tự đảo giao dịch gốc.

### Chi tiền

1. Chạy migration Flyway V29 cùng backend mới và triển khai frontend tương ứng. Mặc định `PAYOS_PAYOUT_ENABLED=false`. Ở chế độ thủ công, Admin nhập mã tham chiếu sau khi kiểm tra chuyển khoản thành công.
2. Trước khi chuyển chế độ, tạm ngừng duyệt và đối chiếu các lệnh chờ với sao kê. Kiểm tra không có số dư từ dữ liệu mẫu, giao dịch giả lập hay yêu cầu đã chuyển thủ công nhưng chưa ghi nhận. Dùng cùng cấu hình trên mọi instance.
3. Cấu hình bộ khóa chi riêng `PAYOS_PAYOUT_CLIENT_ID`, `PAYOS_PAYOUT_API_KEY`, `PAYOS_PAYOUT_CHECKSUM_KEY`. Sau khi xác nhận tài khoản được cấp quyền chi và có đủ tiền, đặt `PAYOS_PAYOUT_ENABLED=true`, tắt mô phỏng và tạo lại container backend. Kiểm tra trang Admin hiển thị chế độ PayOS trước khi duyệt. [Tài liệu API PayOS](https://payos.vn/docs/api/) mô tả lệnh chi và cách tra cứu.
4. Admin kiểm tra số tiền, ngân hàng, số tài khoản và người nhận trước khi gửi. Tên người nhận do người dùng nhập. Hệ thống chưa xác minh chủ tài khoản với ngân hàng.

| Trạng thái | Cách xử lý |
| --- | --- |
| `PENDING` | Tiền đã đóng băng. Admin được duyệt hoặc từ chối. |
| `PROCESSING` | Giữ nguyên tiền. Không chuyển thủ công, không tạo lệnh thay thế. |
| `COMPLETED` | Đã xác nhận thành công và trừ khoản đóng băng. |
| `REJECTED` | Admin từ chối hoặc PayOS báo giao dịch thất bại, hủy hoặc đảo trong lúc đối soát. Tiền trở lại số dư khả dụng. |

Tác vụ kiểm tra tối đa 20 lệnh mỗi lượt, nghỉ 30 giây giữa các lượt. Lần gửi đầu dùng mã `CH-…` làm tham chiếu và khóa chống trùng. Những lần sau chỉ tra cứu. Nếu mất kết nối, kết quả không khớp hoặc tiến trình dừng ngay trước khi gửi, lệnh có thể tiếp tục ở `PROCESSING`. Dùng mã tham chiếu trên trang Admin để kiểm tra với PayOS, đối chiếu số tiền, BIN, số tài khoản và sao kê. Khi chưa có kết quả chắc chắn, giữ nguyên tiền và liên hệ đơn vị cung cấp. Không sửa trạng thái trực tiếp hay gửi lại. Tắt chế độ PayOS cũng dừng tác vụ kiểm tra.

Đối soát tự động chỉ bao gồm lệnh chi đang xử lý. Vẫn cần đối chiếu sao kê thu, chi, phí, các khoản đảo sau khi hoàn tất và tổng nghĩa vụ ví. Trước khi vận hành tiền thật, xác nhận phương án quản lý tiền khách hàng và các yêu cầu pháp lý với đối tác thanh toán và chuyên gia phù hợp.

## Xử lý sự cố

| Hiện tượng | Kiểm tra |
| --- | --- |
| Nginx không khởi động | Xem mã thoát của frontend, tình trạng backend và đường dẫn gắn cấu hình Nginx. |
| Đã chuyển tiền nhưng đơn vẫn chờ | Tra mã đơn PayOS, số tiền, webhook và log backend. Không yêu cầu người mua chuyển lại khi chưa đối chiếu. |
| Lệnh chi dừng ở `PROCESSING` | Kiểm tra chế độ chi, kết nối ra ngoài và mã `CH-…` trong PayOS. Giữ nguyên khoản đóng băng khi kết quả chưa rõ. |
| OCR trả về 401 hoặc không phản hồi | Kiểm tra `OCR_API_KEY`, trạng thái container và địa chỉ `http://ocr:7860` từ mạng nội bộ. |
| Mosquitto không khởi động | Kiểm tra tệp mật khẩu, quyền đọc khóa và chứng chỉ của broker. |

## Tài liệu thiết kế

- [Đặc tả yêu cầu phần mềm](srs/README.md)
- [Kiến trúc hệ thống](srs/SRS-01-tong-quan-va-kien-truc.md)
- [Sơ đồ luồng và trạng thái](srs/SRS-03-so-do-luong-va-state-machine.md)
- [Kiểm thử giao dịch](KIEM-THU-DOT-3.md)
- [Kịch bản demo](BAO-VE-2026-12-29.md)

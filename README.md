# CampusHub · Triển khai và vận hành

CampusHub hỗ trợ mua bán, cho thuê đồ và giao nhận qua tủ thông minh trong trường học. Repo này chứa [Docker Compose](docker-compose.yml), hướng dẫn vận hành và tài liệu thiết kế hệ thống.

**Mọi yêu cầu rút tiền đều cần Admin duyệt.** Mặc định, Admin chuyển khoản thủ công. Khi bật PayOS Payout, hệ thống gửi lệnh chi và theo dõi kết quả sau khi Admin xác nhận.

[Chuẩn bị](#chuẩn-bị) · [Khởi động](#khởi-động) · [Thanh toán](#thanh-toán-và-đối-soát-payos) · [Xử lý sự cố](#xử-lý-sự-cố) · [Tài liệu thiết kế](#tài-liệu-thiết-kế)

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

Nginx và Mosquitto dùng tệp gắn từ máy chủ. Bản clone repo này chưa bao gồm các tệp đó. `MQTT_ENABLED` điều khiển kết nối của backend. Khi chạy toàn bộ stack, Mosquitto vẫn cần chứng chỉ và mật khẩu. [Firmware mô phỏng ESP32](https://github.com/canhhocit/CampusHub-iot) dùng để kiểm thử thiết bị riêng.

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

Tải các tệp HTML về máy và mở bằng trình duyệt để xem sơ đồ tương tác.

- [Kiến trúc hệ thống](srs/01-diagram-design-kien-truc-he-thong.html)
- [Bố trí mặt bằng](srs/02-floorplan-cau-truc-du-an.html)
- [Đặc tả tương tác](srs/03-archify-tai-lieu-tuong-tac.html)

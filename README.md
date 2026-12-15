# CampusHub-Deployment

Repository lưu trữ cấu hình triển khai (**Docker Compose**), tài liệu đặc tả (**SRS**), sơ đồ kiến trúc và thiết kế hệ thống cho **CampusHub**, tách bạch hoàn toàn khỏi các repository mã nguồn.

## Cấu trúc thư mục

```text
CampusHub-Deployment/
├── docker-compose.yml          # Điều phối Postgres, Backend, OCR, Mosquitto (MQTT TLS), Nginx
├── README.md                   # Tài liệu hướng dẫn triển khai
└── srs/                        # Tài liệu đặc tả, sơ đồ kiến trúc & floorplan
    ├── 01-diagram-design-kien-truc-he-thong.html
    ├── 02-floorplan-cau-truc-du-an.html
    └── 03-archify-tai-lieu-tuong-tac.html
```

## Các repository mã nguồn liên quan

Để `docker-compose.yml` build và mount đúng cấu hình mặc định (`CAMPUSHUB_ROOT=..`), đặt `CampusHub-Deployment` ngang hàng với các thư mục mã nguồn:

* `CampusHub-Backend` (Spring Boot)
* `CampusHub-Frontend` (React + Vite + Three.js)
* `CampusHub-OCR` (FastAPI + PaddleOCR + ONNX Face/Liveness)
* `CampusHub-Locker-Sim` (ESP32 Wokwi Firmware)
* `mosquitto/` & `nginx/` (cấu hình hạ tầng)

## Cách chạy nhanh bằng Docker Compose

```powershell
# 1. Đứng tại thư mục CampusHub-Deployment (hoặc set biến CAMPUSHUB_ROOT trỏ về thư mục chứa các repo)
cd CampusHub-Deployment

# 2. Kiểm tra cấu hình (yêu cầu biến DB_PASSWORD, OCR_API_KEY trong .env hoặc môi trường)
docker compose config --quiet

# 3. Khởi động toàn bộ dịch vụ (bao gồm Mosquitto MQTT TLS cổng 8883)
docker compose up -d --build
```

> **Lưu ý:** Nếu bật `MQTT_ENABLED=true`, cần sinh chứng chỉ TLS và file mật khẩu Mosquitto trong `../mosquitto/certs` và `../mosquitto/config/passwd` trước khi khởi động container `mosquitto`.

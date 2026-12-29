# CampusHub – Kiểm thử đợt 3 ngày 29/12/2026

Python cần requests và Playwright. Node.js dùng trình điều khiển đi kèm gói Playwright của Python. Cần cài Chrome và các phụ thuộc frontend.

## Kiểm thử giao diện với dữ liệu giả

Chạy từ CampusHub-Deployment trong PowerShell. Thư mục tạm riêng giúp tránh dùng tài nguyên cũ. Mọi yêu cầu HTTP của trang đều được chặn hoặc trả lời bằng dữ liệu cục bộ.

```powershell
$dist = Join-Path $env:TEMP ("campushub-ui-" + [guid]::NewGuid())
$oldBase = $env:VITE_API_BASE_URL
Push-Location ../CampusHub-Frontend
try {
    $env:VITE_API_BASE_URL = '/'
    node node_modules/vite/bin/vite.js build --outDir $dist
    if ($LASTEXITCODE) { throw 'Build failed' }
} finally {
    $env:VITE_API_BASE_URL = $oldBase
    Pop-Location
}
python -X utf8 -B check_journeys.py --offline $dist
```

- [x] 14 kịch bản × 4 chiều rộng đạt trên Chrome. Gồm 6 luồng giao dịch và 8 kiểm tra bổ sung về nút hủy.
- [x] Frontend 83/83. Backend sau bổ sung kiểm thử đạt 417/417 và 4/4 ca PostgreSQL, không bỏ qua OCR.

## Kiểm thử tích hợp đã chạy

Chạy từ CampusHub-Deployment khi có quyền Docker và dùng dự án campushub-qa riêng. Nếu chưa có môi trường QA, khởi động bằng start-qa.ps1. Kiểm tra backend và giao diện đã được dựng từ mã hiện tại.

```powershell
.\run-rental-qa.ps1 -Browser
```

Script bật thanh toán mô phỏng tạm thời và khôi phục cấu hình QA trong finally. Dữ liệu thử được tạo qua API. Chrome thao tác trên đơn hàng và hồ sơ tranh chấp. Kết quả thành công ghi vào qa-journeys.log. Khi thất bại cần xem lỗi trên terminal và nhật ký qa-journeys-failed-*.log.

- [x] Đạt 138/138 bước trên Docker. Kiểm tra ví, sổ cái, hoàn cọc, hoàn tiền, bồi thường và số dư sau đối soát muộn.
- [x] Kiểm tra riêng việc từ chối hủy qua API ở từng trạng thái ngoài PENDING_SELLER.
- [x] Khóa và mở khóa từ giao diện, kiểm tra thu hồi phiên cũ, xác nhận đăng nhập mới và xử lý tranh chấp.
- [ ] Duyệt bài trước xuất bản và xử lý báo cáo vi phạm riêng chưa có trong phiên bản này. Đã kiểm tra đăng bài trực tiếp và ẩn bài của chính chủ.
- [x] Chạy lại OCR thật và bộ tích hợp PostgreSQL.

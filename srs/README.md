# CampusHub — Đặc tả yêu cầu phần mềm 3.0

**Bản dự thảo ngày 24/12/2026** · [Bản gốc 2.0](baseline-v2.0/README.md)

[B?o c?o ki?m th? Word v? b?ng test case Excel ng?y 29/12/2026](docs/README.md)

## Tiền của một đơn đi đâu?

| Tình huống | Trước V31 | Mục tiêu 3.0 |
| --- | --- | --- |
| user01 mua của user02 giá 1 triệu đồng, phí 5% | Khi đủ điều kiện BR-25, ví user02 tăng 950.000 đồng. 50.000 đồng còn ở tài khoản thu của sàn. | Ghi rõ khoản phí vào sổ doanh thu khi quyết toán. |
| Admin muốn rút phí | Ví Admin chỉ dùng số dư cá nhân. Chưa có lệnh rút phí sàn trong ứng dụng. | Rút về tài khoản tổ chức trong hạn mức đã đối soát, có người duyệt độc lập. |
| Thuê có cọc | Sàn thu và theo dõi cọc theo đơn. Khi quyết toán thông thường, người thuê được hoàn đủ. | Chủ đồ có thời gian kiểm tra. Bồi thường từ 0 đến toàn bộ cọc theo thiệt hại được duyệt, hoàn phần còn lại. |
| Có tranh chấp | Bên mua hoặc thuê mở vụ. Khiếu nại mở chặn giải ngân dù giao nhận đã hoàn tất. | Cả hai bên có thể báo sự cố. Phản ánh sau quyết toán đi theo quy trình đối soát riêng. |

## Tiến độ triển khai ngày 24/12/2026

**Cập nhật sau bản dự thảo** — [Hướng dẫn chạy và giới hạn](van-hanh-v31.md). Các cột hiện trạng phía trên và SRS-01 đến SRS-05 là mốc trước khi có migration V31. Khi kiểm thử bản mới, dùng quy trình V31 và các ca mục tiêu T01–T20.

- FIN — Đã thêm sổ cái trên PostgreSQL, hạn mức, khai báo và duyệt sao kê, phê duyệt rút doanh thu và ghi kết quả chuyển khoản thủ công. Cần cấp quyền qua cấu hình tổ chức.
- DEP — Đã thêm hạn kiểm tra, xác nhận sớm, nhắc trả muộn, báo sự cố và phân bổ cọc theo quyết định được duyệt.
- DSP — Hai bên có thể mở vụ và gửi bằng chứng. Đề xuất và quyết định do hai Admin khác nhau thực hiện. Phản ánh muộn đi theo hồ sơ đối soát.

## Mục lục

| Tài liệu | Nội dung | Phạm vi |
| --- | --- | --- |
| [SRS-01](SRS-01-tong-quan-va-kien-truc.md) | Tổng quan, phân quyền và kiến trúc | Hiện trạng |
| [SRS-02](SRS-02-dac-ta-chuc-nang.md) | Chức năng và quy tắc nghiệp vụ | Hiện trạng |
| [SRS-03](SRS-03-so-do-luong-va-state-machine.md) | Sơ đồ luồng và trạng thái | Hiện trạng |
| [SRS-04](SRS-04-du-lieu-api-va-nfr.md) | Dữ liệu, API và yêu cầu phi chức năng | Hiện trạng |
| [SRS-05](SRS-05-danh-gia-va-gap-analysis.md) | Khoảng trống và ưu tiên | Đánh giá |
| [SRS-06](SRS-06-quan-ly-tai-chinh-va-doanh-thu.md) | Doanh thu, đối soát và rút tiền | Đề xuất |
| [SRS-07](SRS-07-ky-quy-va-boi-thuong-tien-coc.md) | Giữ cọc, kiểm tra và bồi thường | Đề xuất |
| [SRS-08](SRS-08-quy-trinh-xu-ly-tranh-chap.md) | Khiếu nại hai chiều và phân xử | Đề xuất |
| [SRS-09](SRS-09-acceptance-criteria-va-traceability.md) | Tiêu chí nghiệm thu và truy vết | Kịch bản kiểm thử |

## Các quyết định cần chốt trước triển khai

| Mục | Giá trị đề xuất để viết ca kiểm thử | Cần xác nhận |
| --- | --- | --- |
| FIN-01 | Làm tròn nửa đồng lên, giữ chính sách tại lúc tạo đơn | Quy tắc làm tròn và biểu phí chính thức |
| FIN-03, FIN-04 | Chỉ rút doanh thu đã đối soát, tách người tạo và người duyệt | Tài khoản tổ chức, người có quyền, nguồn sao kê và chu kỳ đối soát |
| DEP-02, DEP-04 | Kiểm tra trong 24 giờ, chưa tự phạt trễ | Thời hạn kiểm tra, hạn chủ đồ đến nhận và cách xử lý quá hạn |
| DSP-01, DSP-02 | Đơn mua giải ngân khi nhận, phản hồi chứng cứ trong 48 giờ | Có thêm thời gian kiểm tra hàng mua hay không, thời hạn lưu chứng cứ và phân công người duyệt |
| GAP-09 | Rà soát trước khi mở rộng | Mô hình giữ tiền và điều kiện của đối tác |

## Lịch sử

- **2.0** lưu nguyên sáu tệp ban đầu, mô tả hệ thống tại Flyway V1–V30.
- **3.0** hiệu chỉnh mô tả giao nhận, phí, ví, tranh chấp và tủ demo. Bổ sung yêu cầu mục tiêu và ca nghiệm thu. Tiến độ ứng dụng được ghi riêng ở trên.

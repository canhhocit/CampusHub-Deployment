# Hồ sơ kiểm thử CampusHub ngày 29/12/2026

- [Tải báo cáo Word](CampusHub-Bao-cao-2026-12-29.docx) để xem kết quả đợt 3–7, đối chiếu dòng tiền, phân tích hiệu năng và các lần chạy lại.
- [Tải bảng test case Excel](CampusHub-Testcases-2026-12-29.xlsx) để tra cứu 27 trang tính, gồm cả lịch sử kiểm thử ngày 28–29/12.

## Cách đối chiếu kết quả

Mở **Tổng hợp 29-12** trước. Khi xem một lỗi đã sửa, hãy đối chiếu lần chạy ban đầu với lần chạy lại. Các trang tính có thể kiểm tra cùng một nghiệp vụ ở nhiều thời điểm nên không cộng số dòng thành tổng số ca độc lập.

| Trang tính | Nội dung |
| --- | --- |
| Giao dịch chạy lại | 138/138 bước đạt trên Chrome, API và PostgreSQL. |
| Trình duyệt và QR | 16/16 lượt kiểm tra khả năng phục hồi và 20/20 lượt xem trước QR trên ảnh tổng hợp. |
| OCR theo trường | So sánh tám trường trên một thẻ mẫu trong năm điều kiện ảnh. |
| Kế hoạch | Kế hoạch tại thời điểm lập, cần đối chiếu với kết quả mới nhất. |

## Giới hạn nghiệm thu

Môi trường Docker QA dùng thanh toán giả lập, Mailpit và tủ mô phỏng. Chưa kiểm chứng giao dịch ngân hàng thật, camera thật, Wokwi, ESP32, cảm biến và mất điện. Mẫu OCR còn ít và vẫn có lỗi với ảnh mờ, dấu tiếng Việt và địa chỉ. Kết quả này chưa đủ để đánh giá độ chính xác trên người dùng thực tế.

[Quay lại đặc tả yêu cầu phần mềm](../README.md)

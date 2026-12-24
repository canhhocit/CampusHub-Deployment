# SRS-06 — Quản lý tài chính và doanh thu

> [SRS 3.0](README.md) · Đề xuất · [Tiêu chí nghiệm thu](SRS-09-acceptance-criteria-va-traceability.md)

## FIN-01 · Chốt giá và phí

Khi tạo đơn, lưu loại đơn, giá đã thỏa thuận P, số ngày thuê, cọc D, phiên bản chính sách, cách tính và số phí F. Với đơn thuê, P là tổng tiền thuê. Với đơn mua, D bằng 0. Hiển thị P, D và tổng T = P + D cho người trả. Chủ tin thấy P, F và tiền dự kiến nhận P − F. Thay đổi cấu hình sau đó chỉ áp dụng cho đơn mới.

Tất cả số tiền tính bằng đồng. Đề xuất làm tròn phí phần trăm đến đồng gần nhất, nửa đồng làm tròn lên một lần trên tổng P. Với phí theo ngày, lấy mức ngày nhân số ngày, tối đa P. Từ chối giá trị âm hoặc F vượt P. Miễn phí trên cọc và bồi thường.

## FIN-02 · Phân bổ một lần

| Sự kiện | Tiền đang giữ của đơn | Ghi có ví người mua hoặc thuê | Ghi có ví chủ tin | Doanh thu sàn |
| --- | ---: | ---: | ---: | ---: |
| Xác nhận thu đúng T | T | 0 | 0 | 0 |
| Hoàn toàn đơn trước phân bổ | 0 | T | 0 | 0 |
| Quyết toán với bồi thường C | 0 | D − C | P − F + C | F |

Hai dòng cuối loại trừ nhau. Đơn mua có C = 0. Với đơn bán 1.000.000 đồng và phí 5%, sau khi user01 nhận hàng và đủ điều kiện giải ngân, user02 nhận 950.000 đồng, sàn ghi nhận 50.000 đồng. Ví cá nhân Admin không thay đổi.

Xác thực webhook, đối chiếu đơn, tiền tệ, số tiền và mã giao dịch. Sai lệch phải chuyển đối soát. Khóa đơn khi phân bổ, kiểm tra lại thanh toán, quyết định tranh chấp và [điều kiện trả đồ](SRS-07-ky-quy-va-boi-thuong-tien-coc.md). Chỉ giải ngân khi đã thu, hoàn tất giao nhận hoặc có quyết định mất đồ hợp lệ, hết thời gian kiểm tra hoặc đã xác nhận sớm hoặc đã phân xử, và không còn vụ mở. Đơn mua bỏ qua bước kiểm tra trả đồ.

Ghi toàn bộ bút toán, trạng thái và sự kiện thông báo trong cùng giao dịch. Mỗi đơn chỉ có một kết quả phân bổ cuối. Khóa duy nhất theo nguồn và mã sự kiện chống xử lý lại. Cùng khóa khác nội dung phải báo xung đột. Lỗi giữa chừng phải hoàn tác toàn bộ.

## FIN-03 · Đối soát và hạn mức

Tại cùng thời điểm chốt, cùng đơn vị đồng, tính ba số sau.

- L = tổng ví cá nhân khả dụng + tổng ví cá nhân bị khóa + tổng P chưa phân bổ đã thu + tổng D chưa phân bổ đã thu. Tiền tranh chấp nằm trong hai khoản cuối. Chuyển giữa khả dụng và bị khóa giữ nguyên L.
- E = doanh thu đã ghi nhận sau điều chỉnh và chi phí do sàn chịu trừ số đã rút thành công. R là số rút doanh thu đang giữ chỗ, kể cả lệnh chưa rõ kết quả.
- B = tiền thực đã xác minh có thể sử dụng trên các tài khoản thuộc phạm vi đối soát. Loại chuyển nội bộ trùng lặp. Chỉ giảm nghĩa vụ rút khi xác nhận đã chi tương ứng. Giao dịch chưa khớp phải được giải trình trước khi chi tiếp.

Hạn mức tạo lệnh = `max(0, min(E − R, B − L − R))`. Nếu thiếu sao kê, có chênh lệch chưa giải thích hoặc B < L, đặt hạn mức bằng 0 và cảnh báo người đối soát. Kiểm tra khi tạo, duyệt và trước khi gửi chi. Khi kiểm tra lại lệnh hiện tại, loại chính khoản giữ chỗ của lệnh đó khỏi R trước khi so sánh. Khóa số dư dùng chung để hai yêu cầu đồng thời không vượt hạn mức.

Ví dụ B = 3.300.000, L = 950.000 tiền bán trong ví + 300.000 tiền thuê đang giữ + 2.000.000 cọc, E = 50.000, R = 20.000. Chỉ còn 30.000 có thể yêu cầu rút. Giao diện phải cho phép xem từng thành phần và truy về đơn hoặc lệnh chi.

## FIN-04 · Rút doanh thu

Quyền xem báo cáo, tạo lệnh, duyệt và đối soát cấp riêng. Vai trò Admin đơn thuần không tự cấp quyền chi. Người tạo chọn tài khoản nhận của tổ chức đã xác minh, nhập số tiền nguyên dương trong hạn mức và lý do. Lưu ảnh chụp thông tin đích tại thời điểm tạo. Đổi đích phải hủy và tạo lại trước khi gửi. Người duyệt phải khác người tạo, kể cả khi có cả hai quyền. Áp dụng chống tự duyệt cả với lệnh rút ví cá nhân của Admin.

| Chuyển trạng thái | Điều kiện và tác động |
| --- | --- |
| Tạo → PENDING | Tăng R đúng một lần. |
| PENDING → REJECTED hoặc CANCELLED | Người duyệt từ chối có lý do hoặc người tạo hủy. Giải phóng R. |
| PENDING → PROCESSING | Duyệt hợp lệ. Cố định một mã chi duy nhất, tiếp tục giữ R. |
| PROCESSING → UNKNOWN | Mất kết nối hoặc kết quả không rõ. Giữ R và tra cứu theo mã cũ, chặn gửi lại. |
| PROCESSING hoặc UNKNOWN → PAID | Xác nhận chi thành công. Giảm R, E và cập nhật B theo cùng giao dịch thực. |
| PROCESSING hoặc UNKNOWN → FAILED | Có xác nhận chắc chắn chưa chi. Giải phóng R, giữ E. |

## FIN-05 · Dữ liệu, kiểm toán và chuyển đổi

Đề xuất sổ bút toán kép gồm mã giao dịch, dòng nợ và có cân bằng, tài khoản, số tiền, đơn, vụ việc, lệnh chi, mã tham chiếu ngoài và thời điểm UTC. Mọi điều chỉnh dùng bút toán đảo có liên kết gốc, lý do và phê duyệt độc lập. Lưu người thao tác, quyền, trạng thái trước và sau, kể cả lần bị từ chối. Che số tài khoản trên nhật ký.

Đề xuất API dưới `/api/v1/admin/finance` gồm `GET /summary`, `GET /entries`, `POST /withdrawals` và `POST /withdrawals/{id}/approve` hoặc `/reject`. Lệnh ghi yêu cầu `Idempotency-Key`. Kiểm tra quyền ở máy chủ.

Trước khi bật tính năng, chốt sao kê và đối chiếu từng đơn cũ với ORDER_PAYOUT, DEPOSIT_REFUND, ORDER_REFUND và lệnh rút đang xử lý. Ghi số dư đầu kỳ kèm mã nguồn duy nhất. Không phát lại giao dịch ví đã có. Tách các đơn thiếu dữ liệu để kiểm tra thủ công. Chỉ mở chi sau khi hai người xác nhận báo cáo khớp và chạy lại chuyển đổi cho cùng kết quả.

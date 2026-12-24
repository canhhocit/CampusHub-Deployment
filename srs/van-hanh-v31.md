# Chạy thử nghiệp vụ tài chính và trả đồ V31

[Quay lại mục lục](README.md) · 24/12/2026

## Cấu hình

Triển khai đồng thời backend, frontend và Flyway V31 trên PostgreSQL. Bản mới của `/resolve` chỉ lập đề xuất. Bản frontend cũ không có bước duyệt độc lập. Sao lưu trước khi chuyển đổi, kiểm tra số dư và giao dịch cũ trên bản sao trước khi bật quyền chi.

| Biến môi trường | Ý nghĩa |
| --- | --- |
| `APP_RENTAL_INSPECTION_HOURS` | Mặc định 24. Chốt khi tạo đơn mới. |
| `APP_FINANCE_DESTINATION` | Tài khoản nhận của tổ chức đã xác minh ngoài hệ thống. Lưu nguyên giá trị vào lệnh rút. |
| `APP_FINANCE_REQUESTERS` | Username Admin được yêu cầu rút, phân cách bằng dấu phẩy. |
| `APP_FINANCE_APPROVERS` | Username Admin được duyệt lệnh và sao kê. |
| `APP_FINANCE_RECONCILERS` | Username Admin được khai báo sao kê, cập nhật kết quả ngân hàng. |

Ba danh sách quyền mặc định rỗng. Mỗi người cần tài khoản Admin riêng. Ví dụ cho demo có thể cấp quyền tạo và đối soát cho `admin`, quyền duyệt và đối soát cho một Admin khác. Không tự động tạo thêm tài khoản đặc quyền khi triển khai. Người lập không được tự duyệt hoặc tự xác nhận kết quả chi. Tài khoản nhận chỉ hiển thị trong nhóm quản trị, không đặt thông tin xác thực ngân hàng vào biến này.

## Kiểm tra tiền

1. Vào Dashboard Admin, mở **Sổ cái**. Mỗi dòng ứng với một cặp Nợ và Có cùng số tiền. Tìm theo ID đơn để đối chiếu với giao dịch ví. V31 nhập các sự kiện cũ theo mã nguồn duy nhất, không cộng lại vào ví.
2. Mở **Đối soát và rút doanh thu**. Đối chiếu tổng nghĩa vụ ví và tiền đang giữ. Phí lũy kế khác hạn mức còn rút được. Chênh lệch số dư, thiếu bút toán hoặc lệnh chưa rõ kết quả sẽ khóa chi.
3. Khai báo số dư ngân hàng thực đã xác minh cùng mã tham chiếu. Một Admin khác kiểm tra và duyệt. Sao kê có hiệu lực tối đa 24 giờ sau duyệt. Cập nhật sao kê mới nếu dòng tiền làm thay đổi tổng số dư.
4. Người tạo gửi số tiền trong hạn mức, hệ thống giữ chỗ. Người khác duyệt, ghi nhận lệnh chờ chuyển. **Không có API chuyển tiền thật cho doanh thu.** Với demo, chỉ dùng dữ liệu và mã giả trên DB thử nghiệm.
5. Khi chưa rõ kết quả, chọn **Chưa rõ kết quả** và tra cứu mã cũ. Không chuyển lại. Xác nhận thành công hoặc thất bại bằng một mã tham chiếu duy nhất. Xem lịch sử để kiểm tra người thao tác và lý do.

## Trả đồ và tranh chấp

- Sau khi chủ nhận lại từ web hoặc kiosk, mở chi tiết đơn. Chọn **Đồ nguyên vẹn** để giải ngân sớm. Nếu không xác nhận, tác vụ chạy mỗi phút sẽ xử lý từ hạn kiểm tra khi không có vụ mở. Quá hạn thuê chỉ nhắc, chưa tự phạt.
- Chọn báo sự cố từ một trong hai bên. Mở **Trao đổi và bằng chứng** để bổ sung giải trình hoặc ảnh JPEG, PNG tối đa 3 MB. Che thông tin cá nhân trước khi gửi. Truy cập cần tài khoản liên quan hoặc Admin.
- Admin lập đề xuất, kiểm tra thiệt hại và số trích cọc. Admin khác duyệt hoặc trả lại. Bằng chứng mới làm mất hiệu lực đề xuất đang chờ. Bồi thường cộng chung vào giao dịch tiền thuê của chủ đồ và tách riêng trên sổ cái. Hoàn phần cọc còn lại cho người thuê.
- Chỉ chọn mất đồ nếu đã xác minh quá hạn và chưa gửi trả. Không tạo sự kiện nhận tủ giả. Với phản ánh sau hạn, lọc **Chờ đối soát**. Đóng hồ sơ chỉ ghi kết luận, không tự ghi giảm ví.

## Giới hạn cần lưu ý

Quản trị viên đang có quyền đọc báo cáo theo vai trò. Mốc 48 giờ là hạn phản hồi hiển thị, không tự phân xử. Chứng cứ chưa có quy trình tự che hoặc xóa theo thời hạn. Xác minh ngân hàng, điều chỉnh số dư sai lệch, xử lý bù trừ sau quyết toán và xác minh tài khoản tổ chức vẫn cần người phụ trách. Không sửa trực tiếp sổ cái để ép khớp. Những đơn lịch sử thiếu giao dịch hoặc số dư tạo ngoài luồng cần rà riêng trước khi bật chi.

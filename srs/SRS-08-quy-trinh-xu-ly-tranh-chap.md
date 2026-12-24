# SRS-08 — Quy trình xử lý tranh chấp

> [SRS 3.0](README.md) · Đề xuất · [Quy tắc cọc](SRS-07-ky-quy-va-boi-thuong-tien-coc.md) · [Quy tắc tiền](SRS-06-quan-ly-tai-chinh-va-doanh-thu.md)

## DSP-01 · Mở và giữ tiền

Bên mua hoặc thuê có thể báo thiếu hàng, sai mô tả, lỗi tủ hoặc sai thanh toán. Bên bán hoặc cho thuê có thể báo sự cố giao nhận, quá hạn, thiếu phụ kiện, hỏng hoặc mất đồ. Chỉ hai bên của đơn đã thanh toán được mở vụ trực tiếp trước phân bổ và trong thời hạn tương ứng. Đơn mua tiếp nhận đến trước giải ngân. Đơn thuê áp dụng DEP-02. Sau hạn hoặc sau phân bổ áp dụng DSP-04.

Ghi người mở, đơn, nhóm lý do, mô tả, thời gian máy chủ, chứng cứ và mức đề nghị. Trong cùng giao dịch, khóa đơn, kiểm tra điều kiện, tạo vụ `OPEN` và chuyển khoản đang giữ sang `ON_HOLD`. Mỗi đơn tối đa một vụ hoạt động. Nếu bên kia cũng phản ánh, thêm ý kiến vào cùng hồ sơ. Tạm dừng mọi phân bổ tự động kể cả khi đơn chuyển `COMPLETED`.

## DSP-02 · Thu thập chứng cứ và thẩm quyền

| Trạng thái | Người thực hiện | Kết quả |
| --- | --- | --- |
| OPEN | Hệ thống | Báo cả hai bên và đưa vào hàng chờ xử lý. |
| COLLECTING | Hai bên và người phụ trách | Bổ sung ảnh trước và sau, biên nhận, nhật ký tủ, giải trình và dự toán sửa chữa. |
| IN_REVIEW | Người phụ trách | Kiểm tra thời gian, bằng chứng và trách nhiệm. Có thể yêu cầu bổ sung và quay lại COLLECTING. |
| PENDING_APPROVAL | Người phụ trách | Đề xuất kết quả, thiệt hại xác minh, C, lý do và bảng phân bổ. Khóa phiên bản đề xuất. |
| RESOLVED | Người duyệt độc lập | Duyệt đúng phiên bản và áp dụng DSP-03 một lần. Nếu từ chối, ghi lý do và trả về IN_REVIEW. |

Đề xuất thời gian phản hồi 48 giờ từ khi thông báo yêu cầu chứng cứ. Hết giờ chuyển người phụ trách xem xét. Im lặng không đồng nghĩa với nhận lỗi. Tất cả trạng thái trước RESOLVED đều giữ tiền. Người xử lý và người duyệt phải khác nhau, không là bên của đơn. Nếu thiếu người đủ quyền, giữ nguyên hồ sơ và báo quản trị.

Chỉ hai bên, người phụ trách và người duyệt được truy cập theo phạm vi nhiệm vụ. Hai bên xem chứng cứ liên quan đã che dữ liệu riêng tư. Lưu tệp riêng tư, kiểm tra quyền mỗi lần tải, ghi nhật ký xem và sửa, không gửi PIN hay thông tin ngân hàng qua thông báo. Chính sách lưu và xóa chứng cứ cần được phê duyệt trước triển khai.

## DSP-03 · Phán quyết

- **Hoàn toàn đơn** khi xác minh không giao được hàng hoặc có căn cứ hủy. Hoàn P + D, không ghi phí, vô hiệu mã giao nhận. Nếu hàng còn trong tủ, lập nhiệm vụ thu hồi.
- **Tiếp tục đơn** khi bác khiếu nại trước khi giao nhận xong. Gỡ giữ do vụ việc, tiếp tục trạng thái giao nhận. Với đơn thuê, vẫn áp dụng kiểm tra sau trả đồ.
- **Quyết toán** khi đã giao nhận xong hoặc xác nhận mất đồ theo DEP-04. Dùng FIN-02 với C = 0 nếu không bồi thường. C > 0 chỉ áp dụng cho đơn thuê theo DEP-03. Việc duyệt thay cho xác nhận kiểm tra cuối.

Kiểm tra lại số tiền và quyền khi duyệt. Ghi kết quả, bút toán nếu có và nhật ký trong một giao dịch. Nếu lỗi, giữ PENDING_APPROVAL và tiền chờ xử lý. Sau khi ghi thành công, báo hai bên số tiền từng khoản, lý do và mã tra cứu. Lỗi gửi thông báo chỉ làm gửi lại thông báo.

## DSP-04 · Yêu cầu muộn và đối soát

Tạo hồ sơ `RECONCILIATION_REQUIRED` liên kết đơn, vụ cũ và giao dịch gốc. Hồ sơ muộn không tự chặn quyết toán đúng hạn, trừ tiền ví hay tạo lần hoàn thứ hai. Người đối soát kiểm tra sao kê, kết quả chi và số dư. Nếu cần sửa tiền, lập đề xuất điều chỉnh có nguồn bù, chứng cứ và duyệt độc lập theo FIN-05. Đóng hồ sơ sau khi ghi kết luận và thông báo hai bên.

## Giao diện tích hợp dự kiến

Dưới `/api/v1`, mở rộng `POST /orders/{id}/disputes` và bổ sung `POST /orders/{id}/confirm-return-condition`, `POST /disputes/{id}/evidence`, `POST /admin/disputes/{id}/proposals` và `POST /admin/disputes/{id}/decisions`. Yêu cầu khóa chống trùng cho lệnh ghi. Trả 403 khi thiếu quyền, 409 khi sai phiên bản hoặc trạng thái, 422 khi mức bồi thường không hợp lệ. Không trả nội dung riêng tư trong lỗi.

# SRS-07 — Giữ cọc, kiểm tra đồ và bồi thường

> [SRS 3.0](README.md) · Đề xuất · [Tranh chấp](SRS-08-quy-trinh-xu-ly-tranh-chap.md)

## DEP-01 · Theo dõi cọc

Sàn thu tiền thuê và cọc cùng lúc. Theo dõi cọc riêng trên từng đơn theo [FIN-02](SRS-06-quan-ly-tai-chinh-va-doanh-thu.md). Trong khi giữ, cả chủ đồ và Admin đều không được rút cọc. Từ “ký quỹ” trong tài liệu chỉ cơ chế giữ tiền nội bộ. Chưa xác lập tài khoản ký quỹ ngân hàng độc lập.

Hiển thị cho hai bên số cọc gốc, số đang giữ, hạn trả, hạn kiểm tra, lý do tạm giữ, số bồi thường và số được hoàn. Với D = 0, vẫn cho phép báo sự cố, bỏ qua bút toán cọc bằng 0.

## DEP-02 · Nhận lại và kiểm tra

1. Khi người thuê lấy đồ, lưu hạn trả. Khi tủ xác nhận đúng phiên trả, cửa đã đóng và giao dịch trả thành công, ghi `returnedAt`. Mốc này kết thúc tính trễ của người thuê.
2. Khi chủ đồ nhận lại thành công, ghi `ownerPickedUpAt` một lần. Đơn giao nhận có thể là `COMPLETED`. Nếu chưa có vụ mở, chuyển trạng thái tài chính sang `INSPECTING` và giữ cả P lẫn D. Nếu có vụ mở, tiếp tục `ON_HOLD`.
3. Chốt `inspectionDeadline = ownerPickedUpAt + 24 giờ` theo cấu hình tại lúc tạo đơn. Lưu UTC, hiển thị giờ Việt Nam. Thông báo hai bên về thời hạn và hệ quả của việc không phản hồi. Chủ đồ có thể xác nhận “Đồ nguyên vẹn” để quyết toán sớm hoặc “Báo sự cố” để mở vụ việc.
4. Từ đúng hạn, tác vụ nền thực hiện quyết toán với C = 0 nếu không có vụ mở. Dùng thời gian máy chủ và khóa đơn chung với thao tác mở vụ. Yêu cầu tại hoặc sau hạn chuyển sang quy trình đối soát muộn dù tác vụ nền chạy chậm. Không kéo dài hạn khi nhận sự kiện lặp.
5. Khi chủ đồ chưa đến nhận, nhắc chủ đồ và đưa vào hàng chờ vận hành sau thời hạn nhận tại tủ. Không tự quy lỗi cho người thuê hoặc tự hoàn khi chưa xác minh giao nhận.

## DEP-03 · Tính bồi thường

C là số đồng bồi thường được duyệt dựa trên thiệt hại có bằng chứng, từ 0 đến D. Từ chối số âm, số lẻ, vượt cọc hoặc vượt thiệt hại được xác minh. Mức yêu cầu của chủ đồ chỉ là đề nghị. Không tự trừ ví người thuê cho phần vượt cọc.

Ví dụ thuê 3 ngày × 100.000 đồng, cọc 2.000.000 đồng và phí 10% tiền thuê. Tổng thu 2.300.000 đồng.

| Kết quả | C | Chủ đồ nhận | Người thuê nhận | Sàn nhận |
| --- | ---: | ---: | ---: | ---: |
| Nguyên vẹn hoặc thiếu căn cứ | 0 | 270.000 | 2.000.000 | 30.000 |
| Hỏng phụ kiện | 350.000 | 620.000 | 1.650.000 | 30.000 |
| Mất đồ, thiệt hại đủ căn cứ từ mức cọc trở lên | 2.000.000 | 2.270.000 | 0 | 30.000 |
| Hoàn toàn đơn do không giao được đồ | — | 0 | 2.300.000 | 0 |

## DEP-04 · Quá hạn, thất lạc và lỗi tủ

Khi quá `dueReturnAt` mà chưa có `returnedAt`, nhắc người thuê và báo chủ đồ một lần cho mỗi mốc. Trả đúng hạn nếu hai thời điểm bằng nhau. Quá hạn không tự chuyển cọc và không tự phát sinh phí. Chủ đồ có thể báo chưa nhận lại đồ. Đính kèm lịch sử mở đóng, xác nhận giao nhận và thông tin lỗi tủ.

Nếu mất đồ được xác minh, quyết định phân xử có thể kết thúc nghĩa vụ trả hiện vật và cho phép quyết toán dù thiếu sự kiện nhận lại. Ghi lý do riêng, dừng nhắc hạn, không giả lập lượt mở tủ. Nếu tủ hỏng hoặc dữ liệu mâu thuẫn, giữ tiền và chuyển vận hành xác minh. Chỉ giải phóng ngăn sau khi kiểm tra thực tế.

# SRS-09 — Tiêu chí nghiệm thu và truy vết

> [SRS 3.0](README.md) · Kịch bản kiểm thử, chưa phải báo cáo chạy test.

## Hồi quy hiện trạng theo [SRS-02](SRS-02-dac-ta-chuc-nang.md)

Dùng môi trường thử nghiệm cách ly và giả lập cổng thanh toán. Mỗi ca khởi tạo dữ liệu riêng. Các ca H là kiểm tra đại diện, chưa bao phủ mọi nhánh của từng chức năng.

| Ca | Yêu cầu | Cho trước | Khi | Kết quả mong đợi |
| --- | --- | --- | --- | --- |
| H01 | FR-AUTH-01, FR-KYC-01 | Email mới | Đăng ký, xác minh, đăng nhập và bắt đầu eKYC | Phiên xác minh thuộc đúng người dùng. |
| H02 | FR-MKT-01, FR-GAL3D-01, FR-OFFER-01 | user02 có tin đang bán | user01 lọc tin, đổi chế độ xem và gửi đề nghị | Đúng sản phẩm và chủ tin nhận đề nghị. |
| H03 | FR-ORDER-04, FR-PAY-03, BR-25 | Đơn bán đã thu 1 triệu, phí 5% | Xác nhận nhận hàng rồi phát lại webhook | Chỉ một lần cộng 950.000 cho user02. Ví Admin không đổi. |
| H04 | FR-ORDER-05, BR-18, BR-26 | Đơn thuê đã trả tiền có cọc và vụ OPEN | Chủ đồ nhận lại qua kiosk | Đơn COMPLETED, chưa cộng tiền thuê hoặc hoàn cọc. |
| H05 | FR-DISPUTE-01, BR-36 | Đơn thuê H04 | Admin duyệt trả chủ đồ | Chủ nhận tiền thuê sau phí, người thuê nhận đủ cọc. |
| H06 | BR-36 | Đơn có vụ mở sau khi đã chi | Chọn hoàn toàn đơn | ORDER_REFUND_REQUIRES_RECONCILIATION, vụ vẫn mở, không ghi thêm tiền. |
| H07 | FR-WALLET-01, FR-LOOKUP-01, BR-29 | Ví đủ tiền, tài khoản đã tra cứu và liên kết | Thử rút dưới ngưỡng 1 đồng rồi đúng ngưỡng | Chỉ yêu cầu thứ hai đóng băng số tiền tương ứng. |
| H08 | FR-LOCKER-03 | Mở /smart-locker | Nhập PIN sai rồi đúng, mở, gửi, đóng, mở lại và lấy | PIN sai không mở cửa, thao tác demo không thay đổi đơn thật. |
| H09 | FR-REVIEW, FR-NOTI, FR-ADMIN | Đơn hoàn tất và có thông báo chưa đọc | Đánh giá, đọc thông báo và thử tự khóa tài khoản Admin | Lưu đánh giá, giảm số chưa đọc, chặn tự khóa. |

## Nghiệm thu mục tiêu theo [SRS-06](SRS-06-quan-ly-tai-chinh-va-doanh-thu.md), [SRS-07](SRS-07-ky-quy-va-boi-thuong-tien-coc.md) và [SRS-08](SRS-08-quy-trinh-xu-ly-tranh-chap.md)

Dùng đồng hồ máy chủ điều khiển được, hai tài khoản quản trị độc lập và một tài khoản ngoài đơn. Mẫu thuê có P = 300.000, D = 2.000.000, F = 30.000. Đối chiếu biến động ví, sổ, trạng thái và nhật ký sau mỗi ca. Khi thay đổi chính sách dự thảo, cập nhật cả dữ liệu kỳ vọng.

| Ca | Yêu cầu | Cho trước | Khi | Kết quả mong đợi |
| --- | --- | --- | --- | --- |
| T01 | FIN-01 | Đơn mẫu đã tạo | Đổi phí sang 15% trước khi trả tiền | Đơn cũ giữ phí 30.000, đơn mới cùng giá có phí 45.000. |
| T02 | FIN-01 | Thuê 3 ngày | Đặt phí 120.000 mỗi ngày | F = 300.000, D không đổi. |
| T03 | FIN-02, DEP-01 | Đơn mẫu chưa thu | Gửi webhook sai tiền rồi webhook đúng lặp hai lần | Ghi nhận sai lệch, chỉ giữ 2.300.000 một lần, chưa có doanh thu. |
| T04 | FIN-02, DSP-03 | Đơn chưa phân bổ có quyết định hoàn | Gửi duyệt đồng thời với tác vụ giải ngân | Chỉ hoàn 2.300.000 cho người thuê, chủ đồ và sàn nhận 0. |
| T05 | FIN-03 | B = 3.300.000, L = 3.250.000, E = 50.000, R = 20.000 | Gửi đồng thời hai lệnh 30.000 | Chỉ một lệnh được giữ chỗ, hạn mức còn 0. |
| T06 | FIN-03 | B thấp hơn L hoặc thiếu sao kê | Tạo hoặc duyệt lệnh | Chặn chi và ghi cảnh báo. |
| T07 | FIN-04 | Người tạo có cả quyền duyệt | Tự duyệt lệnh doanh thu hoặc lệnh rút cá nhân | Từ chối cả hai và ghi nhật ký. |
| T08 | FIN-04 | Lệnh đã duyệt độc lập | Mất phản hồi rồi nhận hai xác nhận thành công | UNKNOWN giữ chỗ, sau đó PAID, chỉ một lần chi và một lần giảm E. |
| T09 | FIN-04 | Hai lệnh riêng biệt | Từ chối một lệnh và xác nhận chi thất bại ở lệnh kia | Hoàn cả hai khoản giữ chỗ, E không đổi. |
| T10 | FIN-05 | Có đơn cũ đã trả chủ đồ và hoàn cọc | Chuyển đổi hai lần | Số dư và số bút toán đầu kỳ không đổi sau lần hai. |
| T11 | DEP-02 | Chủ nhận lại lúc t, không có vụ | Chạy tác vụ tại t + 24 giờ trừ 1 giây, đúng hạn và sau hạn | Trước hạn giữ nguyên, từ hạn chỉ cộng 270.000 và hoàn 2.000.000 một lần. |
| T12 | DEP-02 | Trong thời gian kiểm tra | Chủ xác nhận nguyên vẹn hai lần | Quyết toán ngay một lần, tác vụ định kỳ không ghi thêm. |
| T13 | DEP-03, DSP-03 | Thiệt hại xác minh 350.000 | Duyệt C = 350.000 | Chủ nhận 620.000, người thuê 1.650.000, sàn 30.000. |
| T14 | DEP-03 | Cọc 2 triệu | Thử C âm, lẻ, vượt thiệt hại hoặc vượt D | Từ chối từng lần, số dư giữ nguyên. |
| T15 | DEP-04 | Người thuê gửi trả đúng hạn | Chủ đến lấy muộn | Không ghi trễ cho người thuê. |
| T16 | DEP-04, DSP-03 | Quá hạn chưa trả | Nhắc hạn rồi xác minh mất đồ và duyệt C = D | Không tự phạt lúc nhắc. Sau duyệt chủ nhận 2.270.000, sàn 30.000, người thuê 0. |
| T17 | DSP-01, DEP-02 | Còn 1 giây kiểm tra | Chủ mở vụ, bên kia gửi phản ánh rồi đến hạn | Một hồ sơ, hai ý kiến, cả giá và cọc tiếp tục bị giữ. |
| T18 | DSP-02 | Vụ đang xử lý | Người ngoài đọc tệp, người đề xuất tự duyệt, hết 48 giờ | Chặn hai thao tác, không tự phân xử khi hết giờ. |
| T19 | DSP-03, FIN-05 | Vụ chờ duyệt | Gây lỗi sau dòng ghi có đầu tiên rồi thử lại | Hoàn tác toàn bộ lần lỗi, lần sau sổ cân bằng và chỉ một quyết định. |
| T20 | DSP-04 | Đã đến đúng hạn hoặc đã quyết toán | Báo hỏng | Tạo hồ sơ đối soát, không tự thu hồi tiền hoặc hoàn lần hai. |

Khi chạy, lưu mã ca, phiên bản mã nguồn, cấu hình, dữ liệu đầu vào đã ẩn thông tin cá nhân, mã đơn, bằng chứng, kết quả thực tế và lỗi liên quan. Chỉ đánh dấu đạt khi kiểm tra đủ các kết quả trong hàng.

## Kiểm tra đợt 1 · 24/12/2026

`WalletIntegrationTest` chạy trên H2 ở chế độ PostgreSQL, 25 ca đạt, gồm 6 ca mới. Chưa kiểm thử giao dịch ngân hàng thật. Các ca sau chỉ xác nhận từng phần yêu cầu.

| Yêu cầu | Ca kiểm thử tự động |
| --- | --- |
| FIN-01 | `roundsHalfDongOnceOnTotalAndRejectsOutOfRangeFee` |
| FIN-02 | `cappedRentalFeeStillSettlesExactlyOnce` |
| FIN-03 | `financeCountsHeldMoneyOnceAndOnlyRecognizesSettledFees`, `refundAndFreezeMoveLiabilitiesWithoutCreatingRevenue` |
| FIN-04 | `studentCannotReadFinanceSummary`, `adminCannotApproveOwnWithdrawalManuallyOrViaPayOs` |

## Kiểm tra V31 trên PostgreSQL 16 · 24/12/2026

Kiểm tra bằng Spring Boot, thanh toán MOCK và Chromium trên dữ liệu tạm. Không thực hiện chuyển khoản thật.

| Ca | Bằng chứng đã quan sát |
| --- | --- |
| Mua hàng | user01 mua của user02 giá 1.000.000. Sau khi lấy hàng, ví người bán tăng 950.000 và phí sàn tăng 50.000. |
| Thuê và khiếu nại | Đã gửi và nhận lại qua luồng tủ. Tiền vẫn giữ sau khi nhận lại. Chủ đồ mở khiếu nại trên giao diện di động. |
| Chứng cứ | Gửi cùng khóa hai lần chỉ tạo một bản. Chủ đồ xem được ảnh, user03 nhận 403. |
| Phân xử | Một Admin đề xuất C = 350.000. Admin khác duyệt. Người thuê nhận 1.650.000, chủ đồ nhận 620.000, phí thuê 30.000. |
| Đối soát | Tổng thu 3.300.000, nghĩa vụ 3.220.000, phí 80.000. Gửi yêu cầu vượt hạn mức trả 409, tự duyệt trả 403. Lệnh UNKNOWN tiếp tục khóa 80.000. Sau PAID, gửi xác nhận lần nữa trả 409. |
| Chuyển đổi | Gọi lại các hàm nhập bút toán từ dữ liệu nguồn vẫn có đúng 10 dòng trong sổ. |

Chạy `mvn -B -Ppostgres-integration verify` trong backend để thực thi cả `TreasuryPostgresIT` và `PostgreSqlMigrationIT`. Đặt `CAMPUSHUB_TEST_DB_URL` trỏ tới PostgreSQL thử nghiệm mới ở `jdbc:postgresql://127.0.0.1:5432/campushub_test` (có thể đổi cổng), cùng `CAMPUSHUB_TEST_DB_USER` và `CAMPUSHUB_TEST_DB_PASSWORD`. Không dùng dữ liệu thật. Kiểm tra báo cáo trong `target/failsafe-reports`. Các bài H2 không kiểm chứng trigger PostgreSQL.

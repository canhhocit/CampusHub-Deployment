# CampusHub · Kế hoạch hoàn thiện đồ án

Cập nhật 29/12/2026. Phạm vi gồm Backend, Frontend, OCR, Locker-Sim và Deployment. Theo dõi yêu cầu tại [SRS 3.0](srs/README.md), [ca nghiệm thu](srs/SRS-09-acceptance-criteria-va-traceability.md) và [nghiệp vụ V31](srs/van-hanh-v31.md).

Mục tiêu demo là hoàn tất một đơn mua và một đơn thuê có cọc từ lúc đăng sản phẩm đến đối soát. Hội đồng có thể kiểm tra trạng thái đơn, sự kiện tủ và từng khoản tiền. Sử dụng dữ liệu giả, không đưa giấy tờ cá nhân, mật khẩu hoặc khóa dịch vụ vào báo cáo.

## Đợt 1 · Kết quả đã kiểm chứng tại máy phát triển

| Hạng mục | Bằng chứng ngày 28/12 | Phạm vi |
|---|---|---|
| Backend | `mvn -o clean test` đạt 397, bỏ qua 1. Chạy riêng `mvn -o "-Dtest=IdentityIntegrationTest#testRealOcrServiceSmoke" test` khi OCR hoạt động đạt 1/1. | Ca kết nối kiểm tra HTTP health, chưa gửi ảnh. |
| Admin | 6 ca AdminSeederTest đạt. Compose và tệp mẫu để trống thông tin khởi tạo, seeder bỏ qua mật khẩu ngắn và mẫu cũ. | Không đổi tài khoản đã tạo. |
| PostgreSQL 16.16 | 31 migration hợp lệ, 2 PostgreSqlMigrationIT và 1 TreasuryPostgresIT đạt. Chạy `mvn -B -Ppostgres-integration "-Dtest=FlywayConfigTest" verify` với DB tạm campushub_test. | Dữ liệu Flyway mới. Test tài chính kiểm tra giữ chỗ, duyệt, giao dịch lặp và trạng thái chưa rõ đến khi đã chi. |
| OCR | `python download_models.py --check-only` đạt 4/4. `python -m pytest -q` đạt 179/179, còn 101 cảnh báo. Health chung, face và liveness đều ok. | Test local và model ONNX. Chưa đo độ chính xác trên tập đánh giá độc lập. |
| Frontend | `npm test` đạt 80/80, build đạt. Lint còn một cảnh báo trong script tạo token của skill. | Đã sửa kiểm tra UserLayout và khởi tạo trạng thái trang hướng dẫn. |
| Bố cục | Sau khi build, chạy `python check_layout.py` ở Deployment với Playwright và Chromium. Có thể đặt CHROMIUM_EXECUTABLE nếu dùng trình duyệt cài riêng. | 8/8 ca trên / và /about-guide ở 375, 390, 768, 1280 px. Kiểm tra tràn ngang và khoảng cách cuối trang, giảm chuyển động, chặn API bên ngoài. |
| ESP32 | `python -m platformio run` thành công. Flash 89,1%, RAM 16,6%. | Chưa kiểm tra Wokwi hoặc thiết bị vật lý. |
| Triển khai | `docker compose config -q` đạt. | Chưa chạy toàn bộ container hoặc GitHub Actions. |

## Đợt 2 · Kết quả Docker QA ngày 28/12/2026

Ghi kết quả kiểm thử và báo cáo trong tài liệu nội bộ. Giữ nguyên các nút điền nhanh ở màn hình đăng nhập. Luôn dùng tài khoản QA riêng khi chạy tự động.

- [x] Chạy Compose tách biệt. Sáu dịch vụ hoạt động, frontend builder kết thúc mã 0. Kiểm tra 31 migration và ba endpoint OCR. Backend đã kết nối broker MQTT.
- [x] Chạy 39 bước qua API và hạ tầng QA. Đăng ký và xác minh qua Mailpit. Chặn đăng bán trước duyệt. Gán trạng thái KYC thử trên đúng hai tài khoản mới. Xác nhận giá mua, hủy mua, tính cọc và từ chối thuê. Chưa chuyển tiền hoặc mở tủ.
- [x] Khắc phục lỗi 502 do Nginx giữ IP cũ. Thay riêng container backend rồi kiểm tra lại qua proxy, HTTP 200. Kiểm tra cả hai nút điền nhanh bằng Chromium, không gửi đăng nhập.

### Cách chạy lại

Trong thư mục Deployment, chạy `./start-qa.ps1` trên PowerShell rồi `python check_qa.py` với Python có requests và Docker CLI. Web dùng http://127.0.0.1:18080 và hộp thư giả dùng http://127.0.0.1:18025. Tệp .env.qa sinh riêng và được Git bỏ qua. Giữ tệp cùng volume để dùng lại. Script tạo hai tài khoản mỗi lượt và ghi kết quả gần nhất vào qa-result.log. Không lặp quá hai lượt trong 15 phút vì giới hạn đăng ký. Tắt môi trường bằng `docker compose --env-file .env.qa -p campushub-qa -f docker-compose.yml -f compose.qa.yml stop`.

### Việc còn lại trước khi dùng dữ liệu thật

- [ ] Tách môi trường demo khỏi vận hành. Rà ba tài khoản sinh viên mẫu từ V14 và tài khoản Admin đã tạo trước đây. Xác minh không thể đăng nhập bằng thông tin mẫu trên môi trường công khai. Giữ nguyên checksum các migration cũ.
- [ ] Kiểm tra cấu hình MQTT và chứng chỉ thiết bị. Giữ chế độ TLS thử nghiệm trong mô phỏng. Xác nhận tủ chỉ nhận lệnh đúng thiết bị và xử lý mất kết nối.
- [ ] Chạy CI từ cache trống để kiểm tra tải model, checksum và Failsafe.
- [ ] Khôi phục bản sao DB đã ẩn thông tin cá nhân. So sánh nghĩa vụ ví, số tiền đang giữ, phí, cọc và hạn mức rút trước và sau V31. Lưu biên bản khôi phục.
- [ ] Chốt thời gian lưu và xóa bằng chứng, quyền truy cập, người xử lý khi quá hạn 48 giờ và quy trình điều chỉnh sau quyết toán.

## Đợt 3 · Thanh toán mô phỏng và hoàn cọc

Ngày 28/12/2026, kịch bản qua Nginx và PostgreSQL đạt 65/65 bước. Hai tài khoản QA được gán trạng thái KYC đã duyệt. Tủ và thanh toán đều mô phỏng. Bộ kiểm tra backend riêng trên H2 đạt 85/85 ca thuộc bảy lớp kiểm thử.

| Đơn | Kết quả đã đối chiếu với ví và sổ cái |
|---|---|
| Thuê 3 ngày | Chủ nhận 54.000 đồng, hoàn cọc 50.000 đồng, phí 6.000 đồng. Xác nhận hai lần chỉ quyết toán một lần. |
| Hủy mua sau thanh toán | Hoàn đủ 100.000 đồng cho người mua. Yêu cầu hủy lần hai bị từ chối. |
| Mua hoàn tất | Người bán nhận 95.000 đồng, phí 5.000 đồng. |

Chạy `./run-rental-qa.ps1` từ Deployment khi stack QA đã hoạt động và không có người khác sử dụng môi trường này. Script thay backend QA bằng cấu hình mô phỏng, tắt kết nối MQTT trong lúc thử và khôi phục backend sau khi kết thúc. Không dùng cấu hình này cho triển khai thật. Kết quả đạt ghi vào `qa-rental.log`. Lượt lỗi ghi riêng trong `qa-rental-failed-*.log`. Một lượt lặp đã gặp HTTP 429 khi vượt 5 đăng ký trong 15 phút.

## Đợt 4 · Tranh chấp tiền cọc trên Docker QA

Ngày 28/12/2026, E04 đạt 79/79 bước qua API và PostgreSQL. Đơn thuê riêng trị giá 110.000 đồng, gồm 60.000 đồng tiền thuê và 50.000 đồng cọc. Chủ đồ nhận 54.000 đồng sau phí và 15.000 đồng bồi thường. Người thuê được hoàn 35.000 đồng. Sàn ghi phí 6.000 đồng. Đã đối chiếu hai giao dịch ví, sáu bút toán và mô tả kết quả của cả hai bên.

- [x] Chặn tự duyệt, bồi thường vượt cọc hoặc vượt thiệt hại, quyết toán trước khi xử lý xong và duyệt lặp.
- [x] Giải trình bằng văn bản vô hiệu hóa đề xuất cũ. Gửi lại cùng mã và cùng nội dung không nhân đôi bản ghi.
- [x] Sửa mô tả gây hiểu nhầm là bác khiếu nại khi chủ đồ được duyệt bồi thường. Kiểm tra lại 44 test ví và tranh chấp, 80 test frontend.
- [x] Kiểm tra hình ảnh đính kèm, thao tác trực tiếp trên giao diện và phản ánh sau quyết toán.

Chạy `./run-rental-qa.ps1 -Dispute` sau khi khởi động stack QA. Cần bốn lượt đăng ký. Hai người dùng có KYC giả lập, hai quản trị viên thử được thu hồi quyền và khóa trong bước dọn dữ liệu. Kiểm tra dòng cuối `qa-dispute.log` khi thành công hoặc `qa-dispute-failed-*.log` nếu có lỗi. Tránh dừng cưỡng bức script khi đang chạy. Kịch bản dùng thanh toán và giao nhận mô phỏng.

## Đợt 5 · KYC và xét duyệt hồ sơ

- [x] Khắc phục OCR trả 500 ở lần đọc đầu tiên trong mạng Docker nội bộ. Tải model tiếng Việt lúc build, chạy suy luận ngoại tuyến và kiểm tra khởi động trước khi nhận yêu cầu.
- [x] Dùng ảnh thẻ tổng hợp của dự án. Số thẻ, ngày sinh và hạn sử dụng khớp mẫu. Tên mất dấu, địa chỉ và quê quán còn sai ký tự. Chưa thể suy ra tỷ lệ chính xác từ một mẫu.
- [x] Chỉ chuyển hồ sơ sang chờ duyệt sau khi lưu được cả hai ảnh. Đồng bộ quyết định duyệt hoặc từ chối với lượt xác minh tương ứng. Hai nhánh dùng H2 và phản hồi sinh trắc mô phỏng.
- [x] Kiểm tra trang xác minh với dữ liệu API giả lập ở 375, 768 và 1280 px. Đủ 12/12 lượt, gồm trường hợp tài khoản bị từ chối nhưng lượt cũ vẫn là PENDING_REVIEW.
- [x] Dọn ảnh mới khi giao dịch KYC bị hủy. Đạt 6/6 ca với H2, tệp tạm và Cloudinary mô phỏng. Maven ngày 29/12 đạt 406 ca, bỏ qua 1 ca OCR cổng 8081. Kiểm tra riêng Docker QA đạt 16/16 bước với thẻ tổng hợp.
- [x] V32 thay thế kho ảnh KYC cũ bằng bảng identity_media cùng giao dịch với hồ sơ. API đọc ảnh dành cho Admin và trả no-store. Ngừng nhận URL ngoài tại POST /api/v1/users/verify-identity (410). Không đổi trang /verify-identity. Kiểm thử Chrome và Docker bằng `python -B check_private_media.py` đạt 27/27 bước, gồm thu hồi quyền và khóa tài khoản giữa phiên.
- [ ] Chưa chuyển ảnh cũ trên Cloudinary và các tệp cũ không có tiền tố kyc-. Cần kiểm kê, giới hạn quyền trên kho cũ, xác định thời hạn lưu, dung lượng, quyền sao lưu và phục hồi DB trước khi dùng dữ liệu thật.
- [ ] Đánh giá mẫu dương tính có sự đồng ý, sai số đọc dấu, độ chính xác đối chiếu và chống giả mạo theo giao thức trong CampusHub-OCR/docs sau khi hoàn tất kiểm tra quyền truy cập và thời hạn lưu ảnh.

Trong Deployment, chạy `python -B check_identity.py` sau khi stack QA sẵn sàng. Script đăng ký một tài khoản chưa xác minh, dùng thẻ mẫu không có chân dung qua API và ghi `qa-identity.log`. Kiểm tra giao diện riêng bằng `python -B check_identity_ui.py` sau khi build frontend. Bản kiểm tra này không bật camera hay gửi dữ liệu ra ngoài.

## Đợt 6 · Kiểm tra sau khi khởi động lại ngày 29/12/2026

- [x] Chạy lại KYC trên Docker QA. Đạt 16/16 bước, gồm che số thẻ mẫu và từ chối khung hình không có mặt. Bộ hồi quy backend ngày 28/12 đạt 399/400, bỏ qua một ca kết nối OCR. Lượt KYC riêng có dịch vụ OCR đạt 59/59. Các lượt có ca trùng nhau.
- [x] E05 đạt 15/15 bước ở tầng backend, broker và PostgreSQL. Khi Mosquitto dừng, HTTP ghi được sự kiện. Khi kết nối lại, gửi cùng mã qua hai giao thức vẫn chỉ có một dòng và một phiếu đối soát mở cho mỗi giao nhận ngoại tuyến. Tủ thử QA-MQTT-ONLY được đặt ở trạng thái bảo trì, ngoại tuyến.
- [x] Đạt 45/45 bài kiểm thử backend về tủ và kiosk, 9/9 nhóm kiểm thử C++ với bộ nhớ giả lập. Nếu ghi lỗi sau khi khóa cửa, dữ liệu chờ trong RAM có thể mất khi mất điện. Phiếu đối soát chưa tự thay đổi đơn hàng hoặc giải ngân.
- [x] Sửa hàng đợi NVS trong `CampusHub-Locker-Sim/src/main.cpp`. Tủ thử đồng bộ một bản ghi mỗi 5 giây khi rảnh và có Wi-Fi, kể cả khi MQTT chưa kết nối. Chỉ xóa sự kiện đã lưu khi HTTP xác nhận đã xử lý hoặc đã có mã đó. Đã biên dịch bằng PlatformIO.
- [ ] E05 còn kiểm tra Wokwi hoặc ESP32 với tủ và đơn thử riêng. Cần kiểm tra hàng đợi khi mất điện, cảm biến sau lệnh mở và trường hợp đủ 20 bản ghi. Bản tin MQTT gửi trực tiếp vẫn dùng QoS 0. Kiểm tra lần này chưa xác nhận giao nhận vật lý.

Chạy `python -B check_mqtt.py` trong Deployment khi không có lượt dùng chung stack QA. Script dừng rồi khởi động lại riêng broker QA. Không phát lệnh mở ngăn. Kết quả nằm trong `qa-mqtt.log`. Kiểm tra MQTT dùng cổng nội bộ 1883. Firmware mặc định dùng HTTP cổng 8080 và MQTT TLS cổng 8883, còn QA chỉ công bố web tại 127.0.0.1:18080. Chưa nối firmware trực tiếp với stack này.

### Rút tiền trên môi trường thử ngày 29/12

- [x] V33 lưu mã yêu cầu theo tài khoản. Thử `python -B check_withdrawal.py` trên Docker QA đạt 33/33 bước. Hai lần gửi đồng thời trả cùng mã, chỉ giữ tiền một lần. Đổi số tiền hoặc tài khoản đích với cùng mã trả 409. Hai Admin cùng từ chối chỉ hoàn một lần. Chỉ dùng chế độ thủ công và số dư giả. Không gọi ngân hàng.
- [x] H2 và PayOS mô phỏng đã thử mất phản hồi, tra cứu chưa có dữ liệu rồi khớp giao dịch. Chỉ gửi một lần, tra cứu hai lần. Không dùng khóa ngân hàng thật.
- [x] Tải lại cùng tab khi chưa rõ kết quả. Chrome đạt 12/12 bước với API mô phỏng ở 375, 768, 1024 và 1440 px. Phiên trang lưu mã theo ví, số tiền, tài khoản nhận và giao dịch hoàn. Đóng tab, chặn lưu trữ hoặc ứng dụng cũ không gửi mã vẫn cần đối chiếu lịch sử.
- [x] Hồi quy cuối ngày 29/12 đạt 408/408 ca backend, gồm kết nối OCR thật qua đường dẫn kiểm tra trạng thái. Đạt 83/83 ca frontend, 16/16 bước kiểm tra giao diện xem ảnh và 4/4 ca tích hợp PostgreSQL. Đã kiểm tra cài mới đủ 33 migration. Xem [hướng dẫn chạy QA](README.md#chạy-kiểm-thử-qa).

### Nghiệm thu theo hành trình

| Ca | Thao tác | Tiêu chí đạt |
|---|---|---|
| E01 | Đăng ký, xác minh, thử model mất kết nối | Hiển thị lý do và cho thử lại. Không tự cấp trạng thái xác minh khi thiếu kết quả. |
| E02 | Đăng bán, mua, thanh toán thử, nhận callback lặp, gửi và nhận tủ | Đơn hoàn tất một lần, tổng phí và tiền người bán khớp tiền hàng. |
| E03 | Thuê, nhận, trả, xác nhận sớm hoặc chờ hết hạn | Cọc hoàn đúng một lần, web và kiosk đồng nhất. |
| E04 | Tranh chấp, thêm chứng cứ sau đề xuất, hai Admin xử lý | Hủy đề xuất cũ, chặn giải ngân khi vụ còn mở. Tổng bồi thường và hoàn cọc khớp cọc gốc. |
| E05 | Mất mạng khi mở tủ, kết nối lại, gửi lại sự kiện | Không ghi nhận giao nhận trùng. Sự kiện chưa rõ có đường xử lý thủ công. |
| E06 | Đối soát, yêu cầu rút, duyệt, ngân hàng chưa rõ kết quả | Không tự duyệt, không chi lặp, có lịch sử đối soát. Chỉ dùng giao dịch giả. |

Ghi phiên bản từng repo, điều kiện ban đầu, mã đơn giả, kết quả mong đợi và thực tế, bằng chứng đã che dữ liệu, lỗi và kết quả chạy lại. Đối chiếu từng ca với T01–T20 trong SRS.

## Chuẩn bị bảo vệ

- [ ] Kiểm tra các màn hình của E01–E06 ở bốn chiều rộng, bao gồm trạng thái đang tải, trống, lỗi và thử lại.
- [x] Cập nhật sơ đồ triển khai, ERD và sequence diagram cho thanh toán, giao nhận, hoàn cọc, tranh chấp. Ghi rõ ranh giới giữa thiết bị mô phỏng và thiết bị thật.
- [x] Đo thời gian phản hồi và tỷ lệ thành công trên dữ liệu thử có mô tả nguồn, cỡ mẫu và giới hạn. Phân biệt độ chính xác nhận dạng với kết quả kiểm thử phần mềm.
- [x] Chuẩn bị slide, kịch bản demo chính và dự phòng, hướng dẫn tái tạo dữ liệu, câu hỏi phản biện kèm bằng chứng.

## Đối chiếu đợt 3–7 theo kế hoạch ngày 29/12/2026

Các mục trên ghi lại từng mốc lịch sử. Phần này dùng thứ tự trong kế hoạch kiểm thử tiếp theo đã thống nhất ngày 29/12.

- [x] Đợt 3. [Kiểm thử giao dịch](KIEM-THU-DOT-3.md) đạt 138 bước. Đã tách kiểm tra giải phóng ngăn ngay sau hai lần nhận. Mỗi tình huống dùng một đơn riêng.
- [x] Đợt 4. 30 đường dẫn ở 375, 768, 1024 và 1440 px. Thử 56 lượt giao dịch mô phỏng, trạng thái lỗi và khôi phục trên chợ, trang chi tiết, xét duyệt ảnh và rút tiền. Các màn hình khác mới dừng ở kiểm tra bố cục và tải trang.
- [x] Đợt 5. Chạy pytest trong Docker, 187/187. Thử 8 trường trên một thẻ tổng hợp với 5 điều kiện. Ảnh nghiêng +7° tăng từ 1 lên 5 trường, ảnh tối tăng từ 4 lên 5. Ảnh mờ vẫn cần chụp lại. Chưa có tập mẫu thực để đánh giá nhận dạng người.
- [x] Đợt 6. 1.440 lượt đọc ba API không lỗi. Đã kiểm tra khôi phục PostgreSQL ở 30 bảng, phát lại sự kiện sau gián đoạn MQTT, mức dùng bộ nhớ và truy vấn đếm ngăn.
- [x] Đợt 7. Đã chuẩn bị [kịch bản demo và sơ đồ](BAO-VE-2026-12-29.md), trình chiếu và báo cáo nội bộ.

### Ghi chú vận hành khi chạy lại

Dùng backend QA và Mailpit riêng. Không chạy đồng thời kịch bản đổi profile với kịch bản cần dịch vụ ổn định. Đăng ký có hạn mức 5 lượt trong 15 phút trên cùng địa chỉ. Phân bổ tài khoản thử thành các lượt, không tắt giới hạn. Khi gặp 429, chờ hết cửa sổ rồi chạy lại.

- python -B verify_backend_qa.py kiểm tra Maven, OCR và cơ sở dữ liệu PostgreSQL dùng riêng. Lệnh này cần cổng 8081 trống.
- python -B check_catalog.py so sánh số ngăn và số ảnh với SQL. python -B check_load.py chỉ đọc API cục bộ theo ba mức tải và dừng khi có phản hồi lỗi.
- python -B check_screens.py tạo hai tài khoản QA, đăng và ẩn tin thử rồi kiểm tra khóa và mở khóa. check_market_ui.py và check_detail_errors.py chèn lỗi ở trình duyệt, không tắt dịch vụ thật.
- check_identity_ui.py và check_layout.py nhận thư mục bản dựng qua biến QA_UI_DIST. check_journeys.py --offline nhận đường dẫn bản dựng trực tiếp.
- Để đo OCR, chạy python -m tests.benchmark_specimen trong môi trường test có đủ mô hình và thư mục tests của CampusHub-OCR. Chỉ sử dụng thẻ mẫu ghi rõ SPECIMEN.
- Kết quả EXPLAIN ANALYZE trên truy vấn tương đương với dữ liệu nhỏ đã nằm trong bộ nhớ, đếm ngăn 0,033 ms và đọc ảnh theo nhóm 0,096 ms. Không bật thêm extension PostgreSQL, chưa thu thập lịch sử truy vấn dài hạn.

### Kiểm tra bổ sung chiều 29/12/2026

- [x] Frontend đạt 87/87 ca Node.js. Bản Docker QA đã được cập nhật.
- [x] Chạy `python -X utf8 -B check_resilience.py` trên Chrome. Đạt 16/16 lượt ở 375, 768, 1024 và 1440 px. Đã kiểm tra mở đăng nhập khi không có localStorage, hai màn hình thiếu WebGL và chuyển trang 10.000 của chợ.
- [x] Chạy `python -X utf8 -B check_qr_preview.py` với Chrome và các gói Node.js của frontend. Đạt 20/20 lượt. Ảnh QR tổng hợp chỉ được xử lý trong trình duyệt. Kiểm tra luồng nền, lỗi khởi tạo, lỗi tải, đổi ảnh giữa chừng và mã sai định dạng.
- [x] Chạy lại `./run-rental-qa.ps1 -Browser` đạt 138/138 bước. Cấu hình Docker QA đã được khôi phục, cả sáu dịch vụ hoạt động. Không cộng lặp vào số nghiệp vụ đã kiểm tra ở đợt 3.

Bảng kiểm thử và báo cáo nội bộ lưu kết quả của từng lần chạy.

### Hạng mục cần quyết định sản phẩm hoặc dữ liệu bổ sung

- [ ] Quyết định có cần phê duyệt tin trước khi đăng và hàng chờ báo cáo vi phạm riêng. Hiện sản phẩm đủ điều kiện được đăng trực tiếp. Không thay đổi quy tắc xuất bản trong đợt kiểm thử.
- [ ] Đo sai số OCR, nhận diện khuôn mặt và chống giả mạo trên tập mẫu đã được phép sử dụng. Duy trì phạm vi tạm hoãn thiết bị vật lý và ngân hàng thật.

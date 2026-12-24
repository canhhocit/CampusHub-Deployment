# Bộ Tài liệu Đặc tả Yêu cầu Phần mềm (SRS) — CampusHub

> **Phiên bản:** `2.0` (Baseline theo mã nguồn thực tế — Flyway `V1` → `V30`)
> **Ngày cập nhật:** `2026-12-24`
> **Vai trò biên soạn:** Business Analyst (BA) phối hợp cùng đội ngũ Phát triển & Vận hành
> **Trạng thái:** Phản ánh chính xác trạng thái *as-built* của hệ thống (phần đánh giá khoảng trống *gap analysis* tách riêng tại tệp `SRS-05`).

---

## Mục lục bộ tài liệu

| Tệp | Nội dung chính | Đối tượng đọc chính |
| --- | --- | --- |
| [SRS-01-tong-quan-va-kien-truc.md](./SRS-01-tong-quan-va-kien-truc.md) | Mục tiêu, phạm vi, tác nhân, ma trận phân quyền RBAC, kiến trúc triển khai & tích hợp bên thứ ba, cấu hình môi trường | PM, Tech Lead, DevOps, Hội đồng đánh giá |
| [SRS-02-dac-ta-chuc-nang.md](./SRS-02-dac-ta-chuc-nang.md) | Đặc tả chi tiết 14 phân hệ chức năng (`FR-*`), quy tắc nghiệp vụ (`BR-*`), trường dữ liệu, luồng chính/ngoại lệ và tiêu chí nghiệm thu (`AC-*`) | Dev BE/FE, QA/Tester, BA |
| [SRS-03-so-do-luong-va-state-machine.md](./SRS-03-so-do-luong-va-state-machine.md) | Sơ đồ tuần tự (Sequence), dòng tiền thật vs sổ cái nội bộ (Escrow Ledger), và toàn bộ máy trạng thái (State Machine) | Dev BE/FE, QA, IoT Engineer |
| [SRS-04-du-lieu-api-va-nfr.md](./SRS-04-du-lieu-api-va-nfr.md) | Mô hình ERD (25 bảng PostgreSQL), danh mục REST API / OCR / MQTT, yêu cầu phi chức năng (NFR), bảo mật, PWA & kiểm thử | Dev BE/FE, DBA, Security, DevOps |
| [SRS-05-danh-gia-va-gap-analysis.md](./SRS-05-danh-gia-va-gap-analysis.md) | *(Phần đánh giá tách riêng)* Nhận xét BA/Tech Lead, phân tích khoảng trống, rủi ro nghiệp vụ/kỹ thuật/pháp lý và lộ trình cải tiến `P0–P2` | PO, Tech Lead, PM, Founder |

## Lịch sử phiên bản

| Phiên bản | Ngày | Thay đổi chính |
| --- | --- | --- |
| `1.0` | `2026-12-14` | Bộ tài liệu trực quan HTML ban đầu |
| `2.0` | `2026-12-24` | Viết lại toàn bộ SRS chuẩn hóa theo mã nguồn thực tế; bổ sung PayOS webhook ping (`orderCode=123`), đối soát Payout tự động (`V29`), BankGateway Account Lookup (`api.bankgateway.vn`), bóc tách phí sàn trên lịch sử ví, chuẩn hóa tên chủ TK không dấu, `Gallery 3D` (`CurvedGallery3D`), `MyListings` phân biệt `SALE`/`RENT`/`BOTH`, `CurrencyInput`, `ImageUpload` progress `%`, và `Navbar` tối giản |

## Quy ước mã hóa trong tài liệu

- **`FR-<MODULE>-<XX>`:** Yêu cầu chức năng (Functional Requirement)
- **`BR-<XX>`:** Quy tắc nghiệp vụ (Business Rule)
- **`AC-<MODULE>-<XX>`:** Tiêu chí nghiệm thu (Acceptance Criteria)
- **`NFR-<CAT>-<XX>`:** Yêu cầu phi chức năng (Non-Functional Requirement)
- **`GAP-<XX>`:** Khoảng trống / vấn đề cần cải thiện (nằm riêng ở `SRS-05`)

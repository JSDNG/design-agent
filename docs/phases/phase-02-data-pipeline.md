# Phase 02 — Data Pipeline

> Trạng thái: Chưa triển khai | Phụ thuộc: P00, P01 | Đối chiếu docs gốc: M1 / Bước 2

## 1. Mục tiêu
Tạo dataset máy đọc được, có version và kiểm tra nguồn.

## 2. Phạm vi và điều kiện tiên quyết
Chỉ thực hiện các task dưới đây. Đọc [Master Plan](../00-master-plan.md), [Architecture](../01-architecture.md), [Data Contracts](../02-data-contracts.md) và yêu cầu gốc. Các phase phụ thuộc phải có bằng chứng nghiệm thu trước khi chốt phase này. Không triển khai trước chức năng phase sau.

## 3. Checklist triển khai
- [ ] P02-T01: Viết loader màu, đơn, design; ưu tiên export có cấu trúc từ nguồn thay vì parse Markdown.
- [ ] P02-T02: Ghép theo style, màu, supplier khi biết; không đoán HEX thiếu; lưu raw name và provenance.
- [ ] P02-T03: Validate PNG, version, mặt in, HEX, nhãn, quyền team; quarantine lỗi và xung đột.
- [ ] P02-T04: Xuất JSON/JSONL, manifest checksum, thống kê số ca và dữ liệu bị loại.
- [ ] P02-T05: Gom mockup thật đúng style/màu/mặt in cho các ca lịch sử, ghi checksum và danh sách ca thiếu mockup.

## 4. Quy tắc kỹ thuật
Giữ contract chung, không hardcode dữ liệu thật hoặc bí mật. Thay đổi kiến trúc phải ghi ADR và xin duyệt nếu ảnh hưởng phạm vi. Quỳnh chịu trách nhiệm triển khai/báo cáo; phân vai Fable, Opus, Codex theo docs gốc. Không push thẳng main.

## 5. Test plan
Fixture mapping nhiều HEX, thiếu HEX, file hỏng, duplicate, cross-team; chạy lại cho kết quả giống nhau.

## 6. Tiêu chí nghiệm thu và deliverables
Dataset versioned, không lỗi schema trong tập accepted, đủ ca theo P00; báo cáo loại trừ.

## 7. Báo cáo và điều kiện chuyển phase
- [ ] Ghi file/commit, lệnh test và kết quả thực tế vào `docs/reports/`.
- [ ] Ghi lỗi còn lại, quyết định chưa chốt và bằng chứng nghiệm thu.
- [ ] Tan duyệt mốc; cập nhật Master Plan sau khi đạt.
- [ ] Tối đa 3 vòng mỗi mốc theo docs gốc; chưa đạt thì dừng và báo Tan.

Kết quả thực tế: chưa ghi nhận; không đánh dấu hoàn thành khi chưa chạy kiểm thử.

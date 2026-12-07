# Phase 09 — Skill Packaging

> Trạng thái: Chưa triển khai | Phụ thuộc: P08 | Đối chiếu docs gốc: M6 / Bước 6

## 1. Mục tiêu
Đóng gói kiến thức đã kiểm chứng cho Codex.

## 2. Phạm vi và điều kiện tiên quyết
Chỉ thực hiện các task dưới đây. Đọc [Master Plan](../00-master-plan.md), [Architecture](../01-architecture.md), [Data Contracts](../02-data-contracts.md) và yêu cầu gốc. Các phase phụ thuộc phải có bằng chứng nghiệm thu trước khi chốt phase này. Không triển khai trước chức năng phase sau.

## 3. Checklist triển khai
- [ ] P09-T01: Tạo SKILL.md mô tả trigger, input, output, phạm vi và cách gọi tool.
- [ ] P09-T02: Thêm references luật/ngưỡng, reason codes, ví dụ khó đã làm sạch; tham chiếu config canonical thay vì sao chép.
- [ ] P09-T03: Ghi version skill/rules/tool tương thích; kiểm tra cách runtime thực sự nạp skill.
- [ ] P09-T04: Tan review nội dung, lưu release manifest.

## 4. Quy tắc kỹ thuật
Giữ contract chung, không hardcode dữ liệu thật hoặc bí mật. Thay đổi kiến trúc phải ghi ADR và xin duyệt nếu ảnh hưởng phạm vi. Quỳnh chịu trách nhiệm triển khai/báo cáo; phân vai Fable, Opus, Codex theo docs gốc. Không push thẳng main.

## 5. Test plan
Test skill loading, ví dụ output, không chứa secret/link nội bộ, không mở rộng quyền.

## 6. Tiêu chí nghiệm thu và deliverables
Skill được Tan duyệt, chạy được trên runtime đã chọn; regression đạt.

## 7. Báo cáo và điều kiện chuyển phase
- [ ] Ghi file/commit, lệnh test và kết quả thực tế vào `docs/reports/`.
- [ ] Ghi lỗi còn lại, quyết định chưa chốt và bằng chứng nghiệm thu.
- [ ] Tan duyệt mốc; cập nhật Master Plan sau khi đạt.
- [ ] Tối đa 3 vòng mỗi mốc theo docs gốc; chưa đạt thì dừng và báo Tan.

Kết quả thực tế: chưa ghi nhận; không đánh dấu hoàn thành khi chưa chạy kiểm thử.

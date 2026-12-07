# Phase 07 — Trace v1

> Trạng thái: Chưa triển khai | Phụ thuộc: P06 | Đối chiếu docs gốc: M5 / Bước 5

## 1. Mục tiêu
Chấm mù AI theo 6 trục của docs gốc.

## 2. Phạm vi và điều kiện tiên quyết
Chỉ thực hiện các task dưới đây. Đọc [Master Plan](../00-master-plan.md), [Architecture](../01-architecture.md), [Data Contracts](../02-data-contracts.md) và yêu cầu gốc. Các phase phụ thuộc phải có bằng chứng nghiệm thu trước khi chốt phase này. Không triển khai trước chức năng phase sau.

## 3. Checklist triển khai
- [ ] P07-T01: Codex chạy 100 cặp như runtime thật; lưu phiên bản dataset/rule/model.
- [ ] P07-T02: Phiên Fable riêng chỉ nhận file in/mockup, kết quả tool, nhãn lịch sử; không đọc code/hội thoại build.
- [ ] P07-T03: Chấm Đúng, Lý do, An toàn, Bảo mật, Tốc độ, Token; phạt nặng nhầm Không hợp thành Hợp; chốt rubric, tốc độ và sàn điểm trục Đúng ([Q07](../decisions/README.md)) trước khi chấm.
- [ ] P07-T04: Tạo thẻ 3 cột mục đích người thật / AI khác ở đâu / đã giống người chưa; dùng kết quả bán/review làm bằng chứng, ghi ca nhãn yếu.
- [ ] P07-T05: Ghi một dòng trace mỗi vòng kể cả lỗi; sửa theo nhóm, tối đa 3 vòng, chưa đạt báo Tan.

## 4. Quy tắc kỹ thuật
Giữ contract chung, không hardcode dữ liệu thật hoặc bí mật. Thay đổi kiến trúc phải ghi ADR và xin duyệt nếu ảnh hưởng phạm vi. Quỳnh chịu trách nhiệm triển khai/báo cáo; phân vai Fable, Opus, Codex theo docs gốc. Không push thẳng main.

## 5. Test plan
Kiểm tra tách phiên, bộ 100 không đổi, đủ 6 điểm, log đã redact; kiểm tra quyền bằng test riêng, không chỉ dựa vào AI chấm.

## 6. Tiêu chí nghiệm thu và deliverables
Trung bình ≥9/10 và bảo mật ≥8/10 riêng; log mọi vòng và danh sách ca sai.

## 7. Báo cáo và điều kiện chuyển phase
- [ ] Ghi file/commit, lệnh test và kết quả thực tế vào `docs/reports/`.
- [ ] Ghi lỗi còn lại, quyết định chưa chốt và bằng chứng nghiệm thu.
- [ ] Tan duyệt mốc; cập nhật Master Plan sau khi đạt.
- [ ] Tối đa 3 vòng mỗi mốc theo docs gốc; chưa đạt thì dừng và báo Tan.

Kết quả thực tế: chưa ghi nhận; không đánh dấu hoàn thành khi chưa chạy kiểm thử.

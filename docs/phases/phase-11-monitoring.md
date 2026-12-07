# Phase 11 — Monitoring

> Trạng thái: Hoãn (giai đoạn hiện tại chỉ training, xem [quy trình](../03-training-workflow.md)) | Phụ thuộc: P10 | Đối chiếu docs gốc: M8 / Bước 8

## 1. Mục tiêu
Vận hành cấp 1 và cải tiến có kiểm soát.

## 2. Phạm vi và điều kiện tiên quyết
Chỉ thực hiện các task dưới đây. Đọc [Master Plan](../00-master-plan.md), [Architecture](../01-architecture.md), [Data Contracts](../02-data-contracts.md) và yêu cầu gốc. Các phase phụ thuộc phải có bằng chứng nghiệm thu trước khi chốt phase này. Không triển khai trước chức năng phase sau.

## 3. Checklist triển khai
- [ ] P11-T01: Theo dõi 2–4 tuần trở lên theo docs; ghi tỷ lệ code/GPT, latency, lỗi, usage.
- [ ] P11-T02: Hằng tuần Quỳnh xem tỷ lệ seller làm theo, ca bỏ qua mà bán tốt, ca Hợp nhưng review in xấu.
- [ ] P11-T03: Gom lỗi theo nhóm, tạo phiên bản bộ Trace mới khi bổ sung; giữ bộ regression cũ.
- [ ] P11-T04: Báo cáo tháng số design, tỷ lệ làm theo, lỗi nặng, chi phí token; không tự nâng quyền.

## 4. Quy tắc kỹ thuật
Giữ contract chung, không hardcode dữ liệu thật hoặc bí mật. Thay đổi kiến trúc phải ghi ADR và xin duyệt nếu ảnh hưởng phạm vi. Quỳnh chịu trách nhiệm triển khai/báo cáo; phân vai Fable, Opus, Codex theo docs gốc. Không push thẳng main.

## 5. Test plan
Kiểm tra số liệu dashboard, log redact, tái chạy regression khi đổi rule/model; theo dõi design kiểu mới riêng.

## 6. Tiêu chí nghiệm thu và deliverables
Báo cáo tháng ổn định, không lặp lỗi nặng cùng nhóm; nâng cấp quyền chỉ khi Tan duyệt.

## 7. Báo cáo và điều kiện chuyển phase
- [ ] Ghi file/commit, lệnh test và kết quả thực tế vào `docs/reports/`.
- [ ] Ghi lỗi còn lại, quyết định chưa chốt và bằng chứng nghiệm thu.
- [ ] Tan duyệt mốc; cập nhật Master Plan sau khi đạt.
- [ ] Tối đa 3 vòng mỗi mốc theo docs gốc; chưa đạt thì dừng và báo Tan.

Kết quả thực tế: chưa ghi nhận; không đánh dấu hoàn thành khi chưa chạy kiểm thử.

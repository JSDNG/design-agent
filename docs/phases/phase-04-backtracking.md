# Phase 04 — Backtracking

> Trạng thái: Đạt tạm, chờ Tan duyệt (09/12/2026) | Phụ thuộc: P02, P03 | Đối chiếu docs gốc: M2 / Bước 3

## 1. Mục tiêu
Fable truy ngược luật từ dữ liệu lịch sử.

## 2. Phạm vi và điều kiện tiên quyết
Chỉ thực hiện các task dưới đây. Đọc [Master Plan](../00-master-plan.md), [Architecture](../01-architecture.md), [Data Contracts](../02-data-contracts.md) và yêu cầu gốc. Các phase phụ thuộc phải có bằng chứng nghiệm thu trước khi chốt phase này. Không triển khai trước chức năng phase sau.

## 3. Checklist triển khai
- [ ] P04-T01: Tách tập tìm luật và tập Trace theo design/version để giảm leakage (đề xuất); kiểm đủ số ca còn lại cho tập tìm luật ([Q04](../decisions/README.md)).
- [ ] P04-T02: Đo ca lịch sử; phân tích phân bố ΔE, vùng chìm, nền đặc, DTG/DTF và nhãn nhiễu. Tỷ lệ vùng chìm phụ thuộc ngưỡng ΔE chưa biết, nên đo với nhiều ngưỡng rồi mới chọn.
- [ ] P04-T03: Fable đề xuất luật/ngưỡng bằng tiếng Việt, ghi tỷ lệ khớp và giới hạn; không tự đặt số trước khi đo.
- [ ] P04-T04: Cố định 100 cặp: 50 Hợp, 30 Không hợp, 20 lưng chừng; ghi nguồn nhãn, checksum, version. Đáp án 20 ca lưng chừng theo [Q05](../decisions/README.md); mọi ca cần vision phải có mockup.

## 4. Quy tắc kỹ thuật
Giữ contract chung, không hardcode dữ liệu thật hoặc bí mật. Thay đổi kiến trúc phải ghi ADR và xin duyệt nếu ảnh hưởng phạm vi. Quỳnh chịu trách nhiệm triển khai/báo cáo; phân vai Fable, Opus, Codex theo docs gốc. Không push thẳng main.

## 5. Test plan
Kiểm tra không trùng design giữa tập nếu áp dụng; kiểm tra đúng cơ cấu 100; tái chạy metrics.

## 6. Tiêu chí nghiệm thu và deliverables
rules.yaml, thresholds.yaml, báo cáo Backtracking và bộ Trace cố định; Tan duyệt.

## 7. Báo cáo và điều kiện chuyển phase
- [ ] Ghi file/commit, lệnh test và kết quả thực tế vào `docs/reports/`.
- [ ] Ghi lỗi còn lại, quyết định chưa chốt và bằng chứng nghiệm thu.
- [ ] Tan duyệt mốc; cập nhật Master Plan sau khi đạt.
- [ ] Tối đa 3 vòng mỗi mốc theo docs gốc; chưa đạt thì dừng và báo Tan.

Kết quả thực tế (07/12/2026, làm thử, chưa tick task nào; phần ra luật theo docs thuộc Fable):
- [Bộ trace v0](../reports/p04-bo-trace-v0.md): 100 cặp (`trace-v0.1`), tách design khỏi phần tìm ngưỡng. Không hợp và Cân nhắc là chấm tay trên ảnh phẳng.
- Ngưỡng số đo chỉ bắt được rất ít ca Không hợp trên bộ trace; chưa đủ để code tự quyết.
- [Luật nháp v0](../../training/rules/luat-v0.md): code quyết ca rất rõ, còn lại chuyển GPT. Chưa duyệt.

Cập nhật 09/12/2026 (chưa tick task nào, chờ Tan duyệt):
- Bộ test `trace-v0.2` đã khoá sau khi chấm lại 45 cặp tranh cãi: 80 Hợp, 15 Không hợp, 5 Cân nhắc (thiếu so với 50/30/20). Bản v0.1 vẫn lưu.
- Fable tìm luật [v2](../../training/rules/luat-v2.md), [v3](../../training/rules/luat-v3.md), [v4](../../training/rules/luat-v4.md), [v4.1](../../training/rules/luat-v4-1.md) trên 325 Hợp, 50 Không hợp, 39 Cân nhắc, đã loại mọi design của bộ test. v4.1 (đang dùng): code tự quyết 60% dữ liệu tìm luật, 0 lỗi nặng, kiểm chéo theo design.
- Giới hạn: mốc ΔE < 10 ≤ 15% của v4.1 được thêm sau khi v4 lọt 1 ca Không hợp trên bộ test, nên bộ test không còn độc lập hoàn toàn với dòng luật này.

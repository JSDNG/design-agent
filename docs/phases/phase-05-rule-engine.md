# Phase 05 — Rule Engine

> Trạng thái: Chạy đủ 100 cặp với luật v4.1; chờ Tan duyệt (09/12/2026) | Phụ thuộc: P04 | Đối chiếu docs gốc: M3 / Bước 4

## 1. Mục tiêu
Opus xây Tool A phân loại ca rõ ràng.

## 2. Phạm vi và điều kiện tiên quyết
Chỉ thực hiện các task dưới đây. Đọc [Master Plan](../00-master-plan.md), [Architecture](../01-architecture.md), [Data Contracts](../02-data-contracts.md) và yêu cầu gốc. Các phase phụ thuộc phải có bằng chứng nghiệm thu trước khi chốt phase này. Không triển khai trước chức năng phase sau.

## 3. Checklist triển khai
- [ ] P05-T01: Load và validate rules versioned; tách scoring, reason codes và decision router.
- [ ] P05-T02: Áp dụng luật đã duyệt cho từng HEX; nếu nhiều HEX khác kết luận, chuyển ca lưng chừng theo đề xuất cần duyệt.
- [ ] P05-T03: Trả nhãn/điểm/lý do/số đo/nguồn code; ca chưa đủ cơ sở có trạng thái nội bộ needs_vision.
- [ ] P05-T04: Không dùng tone như chân lý; không ghi database trong core.

## 4. Quy tắc kỹ thuật
Giữ contract chung, không hardcode dữ liệu thật hoặc bí mật. Thay đổi kiến trúc phải ghi ADR và xin duyệt nếu ảnh hưởng phạm vi. Quỳnh chịu trách nhiệm triển khai/báo cáo; phân vai Fable, Opus, Codex theo docs gốc. Không push thẳng main.

## 5. Test plan
Test biên ngưỡng, nhiều HEX, điểm 0–10, tối đa 3 lý do, lỗi dữ liệu và tính xác định.

## 6. Tiêu chí nghiệm thu và deliverables
Tool A chạy trên bộ 100, không crash; ghi tỷ lệ ca cần vision; contract hợp lệ.

## 7. Báo cáo và điều kiện chuyển phase
- [ ] Ghi file/commit, lệnh test và kết quả thực tế vào `docs/reports/`.
- [ ] Ghi lỗi còn lại, quyết định chưa chốt và bằng chứng nghiệm thu.
- [ ] Tan duyệt mốc; cập nhật Master Plan sau khi đạt.
- [ ] Tối đa 3 vòng mỗi mốc theo docs gốc; chưa đạt thì dừng và báo Tan.

Kết quả thực tế (07/12/2026, chưa tick task nào):
- `agents/color_classifier/decision.py` áp `configs/rules-v0.json`; chỉ tính toán, không ghi database.
- [Chạy trên bộ trace](../reports/p05-tool-a-trace.md): 100/100 không lỗi, 72 cặp cần GPT.
- Chưa có: điểm 0–10, schema validate, đủ danh sách mã lý do. Luật chưa duyệt.
- (Đã sửa 09/12/2026, xem dưới) Lệch [hợp đồng dữ liệu](../02-data-contracts.md): `status` ghi `decided` thay vì `completed`; ca Hợp và ca khó vẫn có câu lý do dù không có mã; thiếu `sample_id`, `design_id`, `design_version`; tên trường số đo và `source`, `rules_version` khác hợp đồng.

Cập nhật 09/12/2026 (chưa tick task nào, chờ Tan duyệt):
- Tool A đọc luật theo phiên bản (`configs/rules-v0/v2/v3/v4/v4.1.json`), mặc định v4.1. Luật là các dòng xét từ trên xuống; một dòng chỉ đúng khi đúng với **mọi mã hex** của màu, các hex không cùng một dòng thì chuyển GPT (đề xuất ở P05-T02, cần duyệt).
- Kết quả đúng [hợp đồng dữ liệu](../02-data-contracts.md): trạng thái, điểm 0–10 (cách tính tạm), mã lý do ứng 1–1 với câu lý do, nguồn `code`. Mỗi lần chạy ghi nối vào `data/evaluation/trace_v0/runs.jsonl`.
- [Trên bộ test](../reports/p05-tool-a-trace.md): code quyết 56, đúng 55, **không lỗi nặng**, 44 cặp cần GPT (v3: 37 / 37 / 63).
- Đã kiểm: v0, v2, v3 chạy lại cho kết quả y như trước sau khi đổi cấu trúc. Test: `python -m unittest discover -s tests` (165 test, OK).

Cập nhật 11/12/2026 (chưa tick task nào, chờ Tan duyệt):
- `run_tool_a.py` nhận `--trace`, mặc định bộ test `trace-v0.4` (chấm lại theo định nghĩa nhãn mới, đã khoá); mỗi bộ từ v0.4 một báo cáo riêng.
- [Luật v4.2 trên `trace-v0.4`](../reports/p05-tool-a-trace-v0.4.md): code quyết 50/107, đúng 42, 4 ca Không hợp vào rõ Hợp, 57 ca cần GPT. Người quyết 4 ca đó là Hợp điểm thấp, không phải lỗi thật. Chi tiết và việc tiếp: [kế hoạch training lại](training-lai-theo-bang-mau-chuan.md). Test: 343 test, OK.

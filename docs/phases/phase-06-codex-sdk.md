# Phase 06 — Codex SDK

> Trạng thái: Chạy đủ ca khó trên bộ test; chờ Tan duyệt (09/12/2026) | Phụ thuộc: P05 | Đối chiếu docs gốc: M4 / Bước 4

## 1. Mục tiêu
Tích hợp Tool B cho ca lưng chừng.

## 2. Phạm vi và điều kiện tiên quyết
Chỉ thực hiện các task dưới đây. Đọc [Master Plan](../00-master-plan.md), [Architecture](../01-architecture.md), [Data Contracts](../02-data-contracts.md) và yêu cầu gốc. Các phase phụ thuộc phải có bằng chứng nghiệm thu trước khi chốt phase này. Không triển khai trước chức năng phase sau.

## 3. Checklist triển khai
- [ ] P06-T01: PoC xác thực ChatGPT Plus hoặc API theo quyết định Tan; kiểm tra SDK/image input, hạn mức, điều khoản và headless trước khi chọn runtime.
- [ ] P06-T02: Khởi tạo Node/TypeScript adapter nếu dùng SDK TS; giao tiếp JSON với Python; pin version và provider interface.
- [ ] P06-T03: Nhận mockup đúng style/màu/mặt in, metrics và reason codes; không gửi link nội bộ hoặc secret.
- [ ] P06-T04: Sandbox tối thiểu, không quyền ghi DB hay shell tùy ý; validate output, timeout/retry giới hạn, lỗi trả pending/error không gán Không hợp.
- [ ] P06-T05: Chạy end-to-end trên 100 cặp và ghi tỷ lệ gọi GPT.

## 4. Quy tắc kỹ thuật
Giữ contract chung, không hardcode dữ liệu thật hoặc bí mật. Thay đổi kiến trúc phải ghi ADR và xin duyệt nếu ảnh hưởng phạm vi. Quỳnh chịu trách nhiệm triển khai/báo cáo; phân vai Fable, Opus, Codex theo docs gốc. Không push thẳng main.

## 5. Test plan
Mock provider, malformed output, timeout, hết hạn mức, prompt injection trong ảnh, kiểm tra quyền và image input thật.

## 6. Tiêu chí nghiệm thu và deliverables
100 cặp đủ output hợp lệ, không lỗi chưa xử lý; PoC có bằng chứng; không có quyền ghi/xóa bảng khác.

## 7. Báo cáo và điều kiện chuyển phase
- [ ] Ghi file/commit, lệnh test và kết quả thực tế vào `docs/reports/`.
- [ ] Ghi lỗi còn lại, quyết định chưa chốt và bằng chứng nghiệm thu.
- [ ] Tan duyệt mốc; cập nhật Master Plan sau khi đạt.
- [ ] Tối đa 3 vòng mỗi mốc theo docs gốc; chưa đạt thì dừng và báo Tan.

Kết quả thực tế (07/12/2026, chưa tick task nào):
- Có: `providers/codex.py` (gọi `codex exec`, tắt shell tool, sandbox chỉ đọc), `agents/color_classifier/vision.py` (prompt, kiểm output), `evaluation/evaluators/run_tool_b.py`. Test bằng provider giả.
- Thử thật 07/12/2026: codex-cli 0.174.0, đăng nhập ChatGPT, [15 ca](../reports/p06-tool-b-trace.md) đều trả đúng định dạng. Người triển khai đồng ý gửi 5 ảnh, rồi thêm 10.
- Đối chiếu 15 ca: GPT trùng người chấm 5; 10 ca còn lại GPT đều dễ hơn. GPT chấm Hợp 8 ca, trong đó người chấm Không hợp 3 (`trace-v0-004`, `012`, `020`). Chưa biết lỗi nằm ở prompt hay ở nhãn ([Q10](../decisions/README.md)).
- Lệch [hợp đồng dữ liệu](../02-data-contracts.md), cần sửa: kết quả dùng chung các trường của tool A; chưa bắt mỗi câu lý do ứng với một mã, chưa giới hạn số mã là 3.
- Chưa: chạy đủ ca khó, mockup (đang dùng ảnh phẳng), chốt ChatGPT Plus hay API.
- Dùng `codex exec` từ Python thay cho adapter Node/TypeScript (P06-T02): ít thành phần hơn, cần Tan đồng ý.

Cập nhật 09/12/2026 (chưa tick task nào, chờ Tan duyệt):
- Lời dặn GPT có số phiên bản (`PROMPT_VERSION`): p1, p2, p3, p4 (agent v0.1), p5 (không duyệt), **p6 (đang dùng từ 12/12/2026, [thử lời dặn](../reports/p06-thu-loi-dan-p5.md))**. Kết quả mỗi bản lưu riêng `tool_b/results-<bản>.jsonl`. Mỗi lần gửi ảnh đều được người triển khai đồng ý.
- Chốt chặn bằng code: GPT cho Hợp mà số đo ở mức Không hợp thì hạ xuống Cân nhắc. Vòng 3 không phải dùng lần nào.
- [Vòng 3](../reports/p06-tool-b-trace.md): 44/44 ca khó trả đúng định dạng, không lỗi, trung vị 2,2 giây mỗi cặp.
- Ghi rõ seller chỉ thấy nhãn, điểm, câu lý do; mã lý do và số đo là nội bộ ([hợp đồng dữ liệu](../02-data-contracts.md)).
- Vẫn chưa: mockup (đang dùng ảnh phẳng), chốt ChatGPT hay API, adapter Node/TypeScript (đang dùng `codex exec` từ Python).

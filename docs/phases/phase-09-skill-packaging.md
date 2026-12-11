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

**Bản v0.1.0 chạy thử (09/12/2026, theo yêu cầu, làm trước P08; chưa duyệt).** Đóng băng bộ đang dùng sau chấm mù vòng 3 để test, chưa tính là đạt P09:
- P09-T01: [`agents/color_classifier/SKILL.md`](../../agents/color_classifier/SKILL.md) ghi khi nào dùng, nhận, trả, cách quyết định, cách gọi, phạm vi, bằng chứng và giới hạn.
- P09-T02: tài liệu của agent nằm trong `agents/color_classifier/references/` (luật và ngưỡng, đầu vào / đầu ra, màu áo theo loại áo, mã hex, kết quả kiểm chứng), sinh bằng `tools/agent_references.py` từ đúng dữ liệu code đang dùng (file luật, bảng hex, bảng màu bán chạy, hợp đồng trong code, phần kiểm chứng của file phiên bản); chỉ ghi phần agent dùng. `--verify` báo lỗi khi tài liệu lệch dữ liệu.
- P09-T03: [`releases/agent-v0.1.json`](../../releases/agent-v0.1.json) ghi luật v4.1, lời dặn p4, số đo m2, 6 mã lý do, commit gốc, mã băm 37 file (vai trò `quyet_dinh` / `chay` / `huong_dan` / `moi_truong`) và lượt chấm làm bằng chứng. Lệnh `python -m tools.release --verify | --regression | --export`.
- Kiểm thử: 218 test đạt (17 test mới cho đóng gói, gồm test danh sách file phủ mọi module API và lệnh nhập tay nạp, test tài liệu sinh đúng ngưỡng và không có chữ "tạm" / "chưa duyệt"); `--verify` khớp 37 file; `--regression` 100/100 ca giữ nguyên quyết định code so với lượt `20261209T101024Z-tool_a-v4.1`; zip 109 KB (một thư mục gốc `design-color-agent-v0.1.0/`) giải nén ra thư mục trống, `uv sync --frozen` rồi chạy lệnh nhập tay và gửi request vào API đều ra đúng kết quả cũ.
- Chưa làm: P09-T04 Tan review và duyệt; kiểm "runtime nạp skill" mới thử bằng lệnh và API, chưa thử nạp SKILL.md vào Codex.

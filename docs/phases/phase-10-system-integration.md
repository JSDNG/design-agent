# Phase 10 — System Integration

> Trạng thái: Hoãn (giai đoạn hiện tại chỉ training, xem [quy trình](../03-training-workflow.md)) | Phụ thuộc: P09 | Đối chiếu docs gốc: M7 / Bước 7

## 1. Mục tiêu
Tích hợp InkMotion cấp 1 sau nghiệm thu.

## 2. Phạm vi và điều kiện tiên quyết
Chỉ thực hiện các task dưới đây. Đọc [Master Plan](../00-master-plan.md), [Architecture](../01-architecture.md), [Data Contracts](../02-data-contracts.md) và yêu cầu gốc. Các phase phụ thuộc phải có bằng chứng nghiệm thu trước khi chốt phase này. Không triển khai trước chức năng phase sau.

## 3. Checklist triển khai
- [ ] P10-T01: Đối chiếu schema Design thực tế; thiết kế bảng HEX và design_color_checks, version file/rule và khóa idempotency.
- [ ] P10-T02: API/job bất đồng bộ cho ready, mở form listing và lịch; không chặn form; retry, timeout, stale result.
- [ ] P10-T03: Tài khoản agent chỉ ghi bảng gợi ý; kiểm thử RLS/quyền ghi/xóa; không dùng service role rộng quyền.
- [ ] P10-T04: UI task riêng: chip xanh/vàng/đỏ, lý do, seller quyết định; mâu thuẫn tắt sẵn trong docs cần Tan chốt trước khi làm.
- [ ] P10-T05: Chốt local headless/VPS, queue và deployment; smoke test và rollback.

## 4. Quy tắc kỹ thuật
Giữ contract chung, không hardcode dữ liệu thật hoặc bí mật. Thay đổi kiến trúc phải ghi ADR và xin duyệt nếu ảnh hưởng phạm vi. Quỳnh chịu trách nhiệm triển khai/báo cáo; phân vai Fable, Opus, Codex theo docs gốc. Không push thẳng main.

## 5. Test plan
Integration test trigger, job trùng, file đổi giữa job, quyền cross-team, lỗi provider, form latency, thử ghi bảng cấm phải bị chặn.

## 6. Tiêu chí nghiệm thu và deliverables
Seller thấy gợi ý đúng version trong SLA đã chốt; form không chậm rõ rệt; quyền cấp 1 được chứng minh.

## 7. Báo cáo và điều kiện chuyển phase
- [ ] Ghi file/commit, lệnh test và kết quả thực tế vào `docs/reports/`.
- [ ] Ghi lỗi còn lại, quyết định chưa chốt và bằng chứng nghiệm thu.
- [ ] Tan duyệt mốc; cập nhật Master Plan sau khi đạt.
- [ ] Tối đa 3 vòng mỗi mốc theo docs gốc; chưa đạt thì dừng và báo Tan.

Kết quả thực tế: chưa ghi nhận; không đánh dấu hoàn thành khi chưa chạy kiểm thử.

Ghi chú 09/12/2026: theo yêu cầu, có thêm **API chạy thử trên máy** (`app/api/main.py`, [cách dùng](../03-training-workflow.md#api-chạy-thử-trên-máy-09122026)) để test nhận request / trả kết quả. API này chỉ nghe 127.0.0.1, đồng bộ, không đăng nhập, không ghi database; chưa làm task nào của P10 (job bất đồng bộ, quyền ghi, UI, deployment). Tên đường dẫn, trường request và mã lỗi do người triển khai tự đặt để test, chưa duyệt; các điểm cần chốt trước P10-T01, T02 ghi ở [cách dùng](../03-training-workflow.md#api-chạy-thử-trên-máy-09122026).

Ghi chú 12/12/2026: đề xuất cách nhúng vào InkMotion (sau khi đọc repo `inkmotion-platform`): [nhung-agent-vao-inkmotion.md](../integration/nhung-agent-vao-inkmotion.md). Chờ Tan duyệt. Theo Bước 7, agent chạy thành **server riêng nhận job qua API** (`POST /v1/jobs`, `GET /v1/jobs/{id}`, khoá API, hàng đợi SQLite, chống trùng, gọi lại có chữ ký); tạm chạy trên máy người triển khai, sau lên Debian (`deploy/debian/`). Đã có code và test (nhánh `feat/agent-v0.3`); phía InkMotion chưa làm. Làm trước khi Bước 5, 6 đạt, theo quyết định của người triển khai, chờ Tan đồng ý.

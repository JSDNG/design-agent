# Phase 01 — Foundation

> Trạng thái: Chưa triển khai | Phụ thuộc: — | Đối chiếu docs gốc: Bước 1 + chuẩn bị kỹ thuật

## 1. Mục tiêu
Dựng khung code và blueprint, không viết luật nghiệp vụ.

## 2. Phạm vi và điều kiện tiên quyết
Chỉ thực hiện các task dưới đây. Đọc [Master Plan](../00-master-plan.md), [Architecture](../01-architecture.md), [Data Contracts](../02-data-contracts.md) và yêu cầu gốc. Các phase phụ thuộc phải có bằng chứng nghiệm thu trước khi chốt phase này. Không triển khai trước chức năng phase sau.

## 3. Checklist triển khai
- [ ] P01-T01: Kiểm kê repo hiện tại, giữ cấu trúc tương đương; lập blueprint đủ trigger, Tool A/B, bảng gợi ý và hai UI.
- [ ] P01-T02: Khởi tạo Python 3.12, uv, pyproject, lockfile; thêm Pillow, NumPy, scikit-image, Pydantic, PyYAML; OpenCV/Pandas khi cần.
- [ ] P01-T03: Thiết lập package src, config, logging đã redact, .gitignore, .env.example không chứa secret.
- [ ] P01-T04: Định nghĩa schema theo data contracts; setup pytest, Ruff, README và smoke test.

## 4. Quy tắc kỹ thuật
Giữ contract chung, không hardcode dữ liệu thật hoặc bí mật. Thay đổi kiến trúc phải ghi ADR và xin duyệt nếu ảnh hưởng phạm vi. Quỳnh chịu trách nhiệm triển khai/báo cáo; phân vai Fable, Opus, Codex theo docs gốc. Không push thẳng main.

## 5. Test plan
uv sync --locked; uv run pytest; uv run ruff check .; test import, schema sai và log không lộ secret.

## 6. Tiêu chí nghiệm thu và deliverables
Blueprint được Tan duyệt; môi trường tái lập; smoke test xanh; không có tích hợp production.

## 7. Báo cáo và điều kiện chuyển phase
- [ ] Ghi file/commit, lệnh test và kết quả thực tế vào `docs/reports/`.
- [ ] Ghi lỗi còn lại, quyết định chưa chốt và bằng chứng nghiệm thu.
- [ ] Tan duyệt mốc; cập nhật Master Plan sau khi đạt.
- [ ] Tối đa 3 vòng mỗi mốc theo docs gốc; chưa đạt thì dừng và báo Tan.

Kết quả thực tế: chưa ghi nhận; không đánh dấu hoàn thành khi chưa chạy kiểm thử.

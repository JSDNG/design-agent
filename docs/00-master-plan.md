# Master Plan — Design Color Classification Agent

## Mục tiêu và phạm vi
Phân loại design × màu áo bán chạy 6 tháng theo kiểu áo: Hợp / Cân nhắc / Không hợp, điểm 0–10, tối đa 3 lý do tiếng Việt, metrics và nguồn quyết định. Code xử lý ca rõ; GPT qua Codex xem mockup ca khó. Chỉ gợi ý cấp 1. Không sửa/xóa design, listing, file in hoặc dữ liệu tài chính. Niche/style/IP ngoài phạm vi.

Nguồn yêu cầu: [docs gốc](requirements/quy-trinh-agent-phan-loai-design.md). Kế hoạch kỹ thuật này là đề xuất triển khai, không thay thế yêu cầu gốc. Quỳnh triển khai, Tan duyệt; Fable lập luật/chấm mù, Opus viết code, GPT qua Codex chạy tool, Designer chấm v2.

## Roadmap
| ID | Phase | Phụ thuộc | Mốc gốc | Trạng thái |
|---|---|---|---|---|
| P00 | [Data Preparation](phases/phase-00-data-preparation.md) | — | M1 / Bước 2 | Đang chuẩn bị |
| P01 | [Foundation](phases/phase-01-foundation.md) | — | Bước 1 + chuẩn bị kỹ thuật | Pending |
| P02 | [Data Pipeline](phases/phase-02-data-pipeline.md) | P00, P01 | M1 / Bước 2 | Pending |
| P03 | [Core Analysis Tools](phases/phase-03-core-analysis-tools.md) | P01 | M3 chuẩn bị / Bước 4 | Pending |
| P04 | [Backtracking](phases/phase-04-backtracking.md) | P02, P03 | M2 / Bước 3 | Pending |
| P05 | [Rule Engine](phases/phase-05-rule-engine.md) | P04 | M3 / Bước 4 | Pending |
| P06 | [Codex SDK](phases/phase-06-codex-sdk.md) | P05 | M4 / Bước 4 | Pending |
| P07 | [Trace v1](phases/phase-07-trace-v1.md) | P06 | M5 / Bước 5 | Pending |
| P08 | [Trace v2](phases/phase-08-trace-v2.md) | P07 | M6 / Bước 6 | Pending |
| P09 | [Skill Packaging](phases/phase-09-skill-packaging.md) | P08 | M6 / Bước 6 | Pending |
| P10 | [System Integration](phases/phase-10-system-integration.md) | P09 | M7 / Bước 7 | Pending |
| P11 | [Monitoring](phases/phase-11-monitoring.md) | P10 | M8 / Bước 8 | Pending |

P01 có thể dựng khung song song P00; P03 xây công cụ đo trước khi chốt luật P04 là điều chỉnh thứ tự kỹ thuật, không bỏ nghiệm thu M2/M3. Chỉ chuyển mốc khi đủ bằng chứng và Tan duyệt. Tối đa 3 vòng/mốc. Không push thẳng main.

## Hiện trạng
Đã có bảng HEX và thống kê Supover sơ bộ (56 màu, đều có ít nhất một HEX), SQL trong `training/datasets/sql/`. Bảng màu bán chạy đã tạo theo truy vấn `08`, đã lọc đơn hủy, chưa nghiệm thu (xem [Data Cleaning](data/data-cleaning.md)). Chưa lọc team/đơn test và chưa có ca lịch sử. Repo mới là khung thư mục; ngoài script tổng hợp màu và test của nó, file code còn rỗng. Không coi M1 đã đạt. Ngưỡng cộng dồn 90% là lựa chọn triển khai, cần duyệt.

## CẦN CHỐT
Nguồn Supover/InkMotion; nguồn HEX và người xác nhận; Designer và X% (đề xuất 85%); local/VPS; ChatGPT/API; SLA tốc độ; reason codes; kênh báo cáo; cách xử lý nhiều HEX; ngưỡng 90%; cách tạo nhãn lưng chừng; rubric 6 trục; UI tắt sẵn màu mâu thuẫn với cấp 1 (mặc định không tự tắt cho đến khi duyệt); khóa nối đơn Supover với design; nguồn của từng loại nhãn; phạm vi team; số ca tối thiểu; sàn điểm trục Đúng; cấu trúc thư mục code. Chi tiết và đề xuất ở [Quyết định](decisions/README.md).

## Ước lượng
28 ngày làm việc là ước lượng kỹ thuật sơ bộ từ kế hoạch trao đổi, không phải cam kết; chưa gồm theo dõi 2–4 tuần. Docs gốc ước lượng khoảng 2 ngày/tính năng sau plan, dữ liệu có thể lâu hơn.

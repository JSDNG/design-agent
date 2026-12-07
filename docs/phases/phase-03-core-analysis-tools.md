# Phase 03 — Core Analysis Tools

> Trạng thái: Đang làm; chưa nghiệm thu | Phụ thuộc: P01 | Đối chiếu docs gốc: M3 chuẩn bị / Bước 4

## 1. Mục tiêu
Đo ảnh bằng code xác định, chưa kết luận nhãn.

## 2. Phạm vi và điều kiện tiên quyết
Chỉ thực hiện các task dưới đây. Đọc [Master Plan](../00-master-plan.md), [Architecture](../01-architecture.md), [Data Contracts](../02-data-contracts.md) và yêu cầu gốc. Các phase phụ thuộc phải có bằng chứng nghiệm thu trước khi chốt phase này. Không triển khai trước chức năng phase sau.

## 3. Checklist triển khai
- [ ] P03-T01: Đọc PNG RGBA, giới hạn kích thước, kiểm tra profile màu và alpha; xử lý ảnh rỗng.
- [ ] P03-T02: Trích palette và tỷ trọng vùng in; tính Lab và CIEDE2000 theo từng HEX.
- [ ] P03-T03: Tính phân bố ΔE và tỷ lệ vùng chìm theo ngưỡng tham số; mô phỏng alpha trên nền áo.
- [ ] P03-T04: Phát hiện dấu hiệu nền đặc, không mặc định ảnh opaque là lỗi; tạo preview nền màu, phân biệt mockup thật.
- [ ] P03-T05: Cache metrics theo hash ảnh và cấu hình; lưu phiên bản thuật toán.

## 4. Quy tắc kỹ thuật
Giữ contract chung, không hardcode dữ liệu thật hoặc bí mật. Thay đổi kiến trúc phải ghi ADR và xin duyệt nếu ảnh hưởng phạm vi. Quỳnh chịu trách nhiệm triển khai/báo cáo; phân vai Fable, Opus, Codex theo docs gốc. Không push thẳng main.

## 5. Test plan
Ảnh tổng hợp trắng/đen, alpha 0/128/255, màu trùng, nhiều màu, PNG lỗi, nền đặc; đối chiếu ΔE với giá trị tham chiếu.

## 6. Tiêu chí nghiệm thu và deliverables
Metrics tái lập, test độc lập xanh, có tài liệu công thức và giới hạn; chưa hardcode ngưỡng phân loại.

## 7. Báo cáo và điều kiện chuyển phase
- [ ] Ghi file/commit, lệnh test và kết quả thực tế vào `docs/reports/`.
- [ ] Ghi lỗi còn lại, quyết định chưa chốt và bằng chứng nghiệm thu.
- [ ] Tan duyệt mốc; cập nhật Master Plan sau khi đạt.
- [ ] Tối đa 3 vòng mỗi mốc theo docs gốc; chưa đạt thì dừng và báo Tan.

Kết quả thực tế (07/12/2026, chưa tick task nào):
- Có: đọc PNG (`tools/image_analysis`), số đo (`tools/contrast_analysis`), lệnh nhập tay `tools/measure_design.py`, [số đo 147 ca Hợp](../reports/p03-so-do-ca-hop.md).
- Chưa có: ảnh preview, cache (P03-T05), schema Pydantic.
- Xem bằng mắt các ca chìm nhiều nhất: vùng chìm cao chưa chắc là khó đọc. Chữ hồng có viền trắng trên áo hồng vẫn đọc được; ảnh chụp có phần đen trên áo đen là chủ ý. 4 ca nghi nền đặc đều là ảnh khung chữ nhật có chủ ý và đã bán. Luật P04 cần xét thêm viền/đường bao, không chỉ % diện tích.

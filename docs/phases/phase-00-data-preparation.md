# Phase 00 — Data Preparation

> Trạng thái: Đang làm; chưa nghiệm thu | Phụ thuộc: — | Đối chiếu docs gốc: M1 / Bước 2

## 1. Mục tiêu
Chốt dữ liệu đầu vào có nguồn gốc và phạm vi rõ ràng.

## 2. Phạm vi và điều kiện tiên quyết
Chỉ thực hiện các task dưới đây. Đọc [Master Plan](../00-master-plan.md), [Architecture](../01-architecture.md), [Data Contracts](../02-data-contracts.md) và yêu cầu gốc. Các phase phụ thuộc phải có bằng chứng nghiệm thu trước khi chốt phase này. Không triển khai trước chức năng phase sau.

## 3. Checklist triển khai
- [ ] P00-T01: Lọc đơn hủy/test, chống nhân bản khi JOIN; đếm số đơn distinct và số áo riêng; ghi khoảng thời gian.
- [ ] P00-T02: Đối chiếu màu bán chạy với HEX nhà cung cấp; kiểm tra style và alias ảnh hưởng mapping; báo cáo màu thiếu HEX.
- [ ] P00-T03: Trước khi gom, chứng minh khóa nối đơn với design và nguồn của từng loại nhãn (Q01, Q02 trong [Quyết định](../decisions/README.md)). Gom PNG đúng phiên bản/mặt in, tone, DTG/DTF và nhãn lịch sử; ≥3 đơn cho Hợp, dưới 3 bỏ; Không hợp theo màu bị tắt, tone ngược, review in xấu hoặc in lại.
- [ ] P00-T04: Lọc dữ liệu ngoài team, bí mật, link nội bộ; lưu nguồn nhãn và xử lý nhãn xung đột bằng cách cách ly.

## 4. Quy tắc kỹ thuật
Giữ contract chung, không hardcode dữ liệu thật hoặc bí mật. Thay đổi kiến trúc phải ghi ADR và xin duyệt nếu ảnh hưởng phạm vi. Quỳnh chịu trách nhiệm triển khai/báo cáo; phân vai Fable, Opus, Codex theo docs gốc. Không push thẳng main.

## 5. Test plan
Kiểm tra JOIN không nhân số lượng; đối chiếu mẫu với nguồn; kiểm tra 100% màu trong phạm vi có HEX; quét bí mật.

## 6. Tiêu chí nghiệm thu và deliverables
Danh sách màu bán chạy, báo cáo cleaning, manifest ca lịch sử; đủ hai nhóm (đề xuất ≥50 mỗi nhóm); Tan duyệt nguồn và phạm vi.

## 7. Báo cáo và điều kiện chuyển phase
- [ ] Ghi file/commit, lệnh test và kết quả thực tế vào `docs/reports/`.
- [ ] Ghi lỗi còn lại, quyết định chưa chốt và bằng chứng nghiệm thu.
- [ ] Tan duyệt mốc; cập nhật Master Plan sau khi đạt.
- [ ] Tối đa 3 vòng mỗi mốc theo docs gốc; chưa đạt thì dừng và báo Tan.

Kết quả thực tế (07/12/2026, chưa tick task nào):
- P00-T01: có bảng màu từ CSV đã fulfill; chưa lọc đơn test, chưa đếm đơn distinct, chưa ghi khoảng thời gian.
- P00-T02 (cập nhật 11/12/2026): hex theo [bảng màu chuẩn](../data/nguon-du-lieu.md#bảng-màu-chuẩn), theo kiểu áo; 48/63 cặp loại áo × màu bán chạy có hex, thiếu Comfort Colors Tee và ASH của Sweatshirt.
- P00-T03: [147 ca Hợp](../reports/p00-t03-ca-hop.md) đã tải file; danh sách đủ 3.124 dòng ở `data/processed/ca_hop.csv` ([quy tắc](../data/nguon-du-lieu.md)). Chưa có nguồn Không hợp từ hệ thống.
- Quyết định 07/12/2026 (người triển khai, chưa có xác nhận của Tan): tính đạt mục đủ ca Hợp / Không hợp, trong đó **61 ca Không hợp là chấm tay** (một người), không phải từ màu bị tắt, tone ngược, review xấu hay in lại. File: `data/processed/hand_labelled_samples.jsonl`.
- P00-T04: dữ liệu không chứa URL; chưa lọc được theo team.

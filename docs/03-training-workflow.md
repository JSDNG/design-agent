# Quy trình training (đề xuất, chưa duyệt)

Giai đoạn hiện tại: dạy và chấm thử agent, **chạy tay trên máy**. Không có trigger, bảng `design_color_checks`, giao diện hay đường ghi vào InkMotion (những phần đó thuộc [kiến trúc hệ thống](01-architecture.md), làm sau).

"Training" ở đây là **tìm luật, đo thử, sửa luật** theo Bước 3–6 của [yêu cầu gốc](requirements/quy-trinh-agent-phan-loai-design.md). Không fine-tune model.

## Luồng một lượt chạy

```mermaid
flowchart TD
  A[Nhập tay: file design, loại áo, màu áo] --> B[Kiểm tra đầu vào, tra mã hex]
  B --> C[Bước A, Python: palette, ΔE, vùng chìm, nền đặc]
  C -->|Ca rõ| D[Code quyết định]
  C -->|Ca khó| E[Bước B, GPT qua Codex xem mockup]
  D --> F[Kiểm tra kết quả, lưu ra file trên máy]
  E --> F
  F --> G[Chấm: người hoặc phiên chấm mù]
  G -->|Sai| H[Sửa luật hoặc ngưỡng]
  H --> C
```

Ngưỡng chia ca rõ và ca khó đang dùng bản nháp ([luật v0](../training/rules/luat-v0.md), chưa duyệt). Ca khó chưa có mockup thì để trạng thái chờ, không gán Không hợp. Chạy lại theo bộ trace tối đa 3 vòng.

### Quyền trong giai đoạn này
| Phạm vi | Quyền ghi |
|---|---|
| File kết quả trên máy | Cho phép |
| Database (kể cả `design_color_checks`), design, listing, tài chính | Không |

## Sơ đồ các chặng

```mermaid
flowchart TD
  A[T0: Ca lịch sử có nhãn] --> B[T1: Tách dữ liệu theo design]
  B -->|Tập tìm luật| C[T2: Đo từng ca bằng code]
  C --> D[T3: Truy ngược ra luật và ngưỡng]
  B -->|Bộ trace cố định| E[T4: Chạy luật, ca lưng chừng gửi GPT xem mockup]
  D --> E
  E --> F[T5: Phiên chấm mù cho điểm]
  F -->|Chưa đạt, tối đa 3 vòng| G[Gom lỗi theo nhóm, sửa luật hoặc code]
  G --> E
  F -->|Đạt| H[T6: Designer chấm khoảng 50 ca lưng chừng]
  H -->|Khác máy| G
  H -->|Đạt| I[T7: Đóng gói skill, Tan xem]
```

## Từng chặng

| Chặng | Đầu vào | Việc | Đầu ra | Ai |
|---|---|---|---|---|
| T0 | CSV đơn, bảng hex tạm | Gom ca Hợp và Không hợp | `data/processed/historical_samples.jsonl` | Quỳnh |
| T1 | Ca lịch sử | Chia theo design, một design chỉ nằm ở một tập | Tập tìm luật; bộ trace 100 cặp (50 Hợp, 30 Không hợp, 20 lưng chừng) ở `data/evaluation/` | Quỳnh |
| T2 | Tập tìm luật | Đo ΔE, % diện tích chìm, nền đặc | Bảng số đo ở `training/backtracking/` | Opus viết tool |
| T3 | Số đo và nhãn | Tìm ngưỡng tách hai nhóm | Luật tiếng Việt có phiên bản ở `training/rules/`, kèm tỷ lệ khớp | Fable |
| T4 | Bộ trace, luật | Chạy tool; payload không chứa nhãn đáp án | Kết quả từng ca ở `evaluation/trace_v1/` | GPT qua Codex |
| T5 | File in, mockup, kết quả, nhãn | Chấm 6 trục; phiên riêng, không đọc code và hội thoại build | Một dòng trace mỗi vòng và danh sách ca sai | Fable (phiên khác) |
| T6 | Ca lưng chừng | Designer chấm; sửa theo nhóm lỗi rồi chạy lại T4–T5 | `evaluation/trace_v2/`, phân tích ở `training/error_analysis/` | Designer |
| T7 | Luật, ngưỡng, ca khó | Đóng gói | File skill | Quỳnh, Tan xem |

## Điều kiện đạt
- T3: luật tách được Hợp và Không hợp trên dữ liệu lịch sử.
- T5: điểm trung bình ≥ 9/10 và bảo mật ≥ 8/10, tối đa 3 vòng.
- T6: Designer đồng ý ≥ X% (đề xuất 85%, chưa chốt); chạy lại bộ trace v1 vẫn đạt.

## Nhập tay để thử
Một lượt thử là một design với một loại áo và một hoặc nhiều màu. Chạy từ gốc repo:

```bash
.venv/bin/python -m tools.measure_design --case r00012   # một dòng của ca_hop.csv, tải ảnh lúc này
.venv/bin/python -m tools.measure_design --design ao.png --style Hoodie --color BLACK --color WHITE
```

Màn hình in nhãn, lý do, số đo và đường dẫn ảnh xem trước. Ca khó để trống; thêm `--send` thì gửi ảnh tới OpenAI cho GPT chấm (dùng `--mockup` nếu có, khi đó chỉ nhập một màu). Thêm được `--side`, `--print-method`, `--tone`, `--mockup`, `--verdict`, `--note`. Lưu ở `data/evaluation/manual/`.

### Người nhập
| Trường | Bắt buộc | Giá trị |
|---|---|---|
| File design | Có | PNG nền trong suốt, đúng file đem in |
| Loại áo | Có | Sweatshirt / Comfort Colors Tee / Hoodie / T-Shirt / Youth |
| Màu áo | Có | Một hoặc nhiều tên màu trong [bảng bán chạy](data/mau-ban-chay-theo-loai-ao.md) của loại áo đó |
| Mặt in | Không | front (mặc định) / back |
| Kiểu in | Không | DTG / DTF |
| Tone designer khai | Không | light / dark / all |
| Mockup | Không | Ảnh đúng loại áo, màu, mặt in; chỉ cần cho ca lưng chừng |
| Đánh giá của người thử | Không | Hợp / Cân nhắc / Không hợp và lý do ngắn; chỉ để đối chiếu, không đưa vào agent |

### Tool tự điền
Mã hex (từ [bảng hex](data/yeu-cau-bang-mau-hex.md)), mã design và mã lượt thử, checksum file.

## Chạy trên bộ trace
```bash
.venv/bin/python -m evaluation.evaluators.run_tool_a                    # code áp luật, ghi báo cáo và trang xem
.venv/bin/python -m evaluation.evaluators.run_tool_b                    # chỉ đếm ca khó, không gửi gì
.venv/bin/python -m evaluation.evaluators.run_tool_b --send --limit 5   # gửi ảnh design tới OpenAI
```
Chạy tool A trước. Tool B cần Codex CLI đã đăng nhập (`npm install -g @openai/codex`, `codex login`); chạy lại sẽ bỏ qua ca đã chấm xong.

## Tone, kiểu in và ảnh
Theo [quy tắc lọc file đơn](data/nguon-du-lieu.md). Danh sách đủ ca Hợp: `data/processed/ca_hop.csv`. Ảnh không tải sẵn, gọi tới ca nào mới tải. Bộ 147 + 61 ca đã đo thì chạy `python -m training.datasets.derive_attributes` sau `build_hop_samples.py` hoặc `export_hand_labels.py`.

## Chấm tay để có nhãn nháp "Không hợp"
`python -m training.backtracking.rating_pairs` tạo 80 cặp design × màu chưa phải màu của ca gốc: 40 cặp chìm nhiều, 24 lưng chừng, 16 rõ nổi (lấy mẫu theo vùng chìm ΔE < 20, không phải ngưỡng). Mở `data/evaluation/rating/index.html`, chấm, bấm **Xuất CSV**. Trang không hiện số đo; số đo ở `pairs.jsonl`.

**Tiêu chí từ đợt 2** (07/12/2026): chỉ xét đọc và nhìn rõ không; không xét đẹp xấu hay có bán được không. Đợt 2 (`--batch 2`) gồm 64 cặp mới và 16 cặp đợt 1 trộn lại để đo độ ổn định; trang ở `data/evaluation/rating/batch-2/index.html`. Đợt 1 chấm theo hướng dẫn cũ ("có bật màu này không").

Nhãn này **chỉ là nháp**: khác nguồn nhãn của yêu cầu gốc, cần Tan đồng ý trước khi dùng chính thức. 80 cặp lấy mẫu lệch về phía khó nên không dùng để tính tỷ lệ Không hợp ngoài thực tế.

## Hiện đang ở đâu

| Chặng | Trạng thái |
|---|---|
| T0 | Tạm đủ: [147 ca Hợp](reports/p00-t03-ca-hop.md) từ đơn thật, 61 ca Không hợp chấm tay |
| T1 | Có [bộ trace v0](reports/p04-bo-trace-v0.md): đủ 100 cặp (`trace-v0.1`), nhãn nháp |
| T2 | Có tool đo, đã [đo 147 ca Hợp](reports/p03-so-do-ca-hop.md); đã so với ca chấm tay |
| T3 | Làm thử (chưa qua Fable) trên 144 cặp chấm tay: [ngưỡng nháp](reports/p04-nguong-nhap.md). Số đo đơn lẻ tốt nhất đúng 73% khi bỏ-một-ra. Hai vùng "rõ" thử trên 64 cặp mới của đợt 2 (mốc chọn trước đó): "rõ Không hợp" đúng 8/10, "rõ Hợp" 5/7, 47/64 vẫn là ca khó. [Luật nháp v0](../training/rules/luat-v0.md) |
| T4 | Mới có tool A: [chạy trên bộ trace](reports/p05-tool-a-trace.md), 72/100 cặp cần GPT. Tool B mới [chạy thử 15 ca](reports/p06-tool-b-trace.md) |
| T5–T7 | Chưa làm |

## Đang chặn
- Nhãn chấm tay có thể lẫn gu thẩm mỹ: trong 15 ca đã gửi, GPT trùng người chấm 5, 10 ca còn lại đều dễ hơn ([Q10](decisions/README.md)). Chưa gửi 57 ca còn lại.
- Bước B: đang thử bằng tài khoản ChatGPT, chưa được Tan chốt; chưa có mockup cho các cặp trong bộ trace.
- Nhãn Không hợp và Cân nhắc là một người chấm tay trên ảnh phẳng; cần Tan xác nhận, tốt nhất có Designer chấm lại.
- Chưa chốt Designer và X%.

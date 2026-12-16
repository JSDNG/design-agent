# Giao việc: dò lại luật code (v4.3) khi thêm Comfort Colors C1717

> Opus viết 16/12/2026 cho **một phiên Fable mới**. Phiên này phải **chưa xem bộ test** (`trace-v0.4`, `trace-v0.5`, `trace-c1717-v0.1`). Phiên Opus viết bản này đã xem kết quả từng ca của bộ test C1717, nên không quyết luật. Fable quyết dạng luật, mốc và cách dò; Opus viết code, file cấu hình, test; người duyệt.

## Bối cảnh

- Agent dùng luật [v4.2](luat-v4-2.md) (duyệt 11/12, dò trên 311 ca Gildan) + lời dặn [p7](loi-dan-gpt-p7.md). Đầu ra là **"màu này có chìm không"** (Hợp / Cân nhắc / Không hợp), không gợi ý màu đẹp. Chìm = Không hợp.
- 16/12 mở training **Comfort Colors C1717**: bảng 56 màu đo từ mockup (`docs/data/bang-mau-chuan/comfort-colors.csv`, chưa có file FlashPOD), mockup trơn C1717 trong `mockups/`.
- Cổng (review 12/12, không lấy trung bình): **lỗi nặng ≤ 2% số ca Không hợp** của bộ test hai người chấm mù, và bảo mật đạt.
- v4.2 + p7 đã đo **một lần** trên bộ test C1717 (182 cặp, 66 Không hợp): **chưa qua cổng, lỗi nặng 3/66**, trong đó **1 ca do code tự quyết rõ Hợp** (1/36 ca Không hợp code quyết), 2 ca do GPT. Hạ nhầm màu Hợp 15/83 (code 1/32, GPT 14/51). Bảo mật đạt. Chỉ dùng các con số tổng này; không tìm hiểu ca nào của bộ test.

## Dữ liệu tìm luật mới: 403 ca

- 311 ca Gildan như cũ + **92 ca Comfort Colors cũ chấm lại mù theo định nghĩa 11–12/12** (người dùng, 16/12; 6 ca code xử sai được xem lại lần hai): **61 Hợp, 4 Cân nhắc, 27 Không hợp** (nhãn cũ 68 / 12 / 12, đổi 18).
- Nạp: `rule_v4_2.load_cases()` (đã áp `relabel_c1717.apply`). Nhãn chấm lại: `data/evaluation/cham_lai_c1717/overrides.json`, ca đổi nhãn: `merged.json`; ảnh mockup C1717 người đã chấm: `cham_lai_c1717/images/c17-NNN.png`, nối mã cặp với mã ca qua `before.json`.
- Không hợp C1717 tập trung ở áo sáng và đỏ (WHITE 10, IVORY 7, BERRY 5, BLOSSOM 3, RED 2); áo tối chỉ BLACK 1, PEPPER 1.

## v4.2 trên 403 ca (chưa sửa gì)

| Nhãn | Số ca | Rõ Hợp | Gửi GPT | Rõ Không hợp |
|---|---|---|---|---|
| Hợp | 289 | 177 | 111 | **1** |
| Cân nhắc | 26 | **1** | 25 | 0 |
| Không hợp | 88 | **2** | 47 | 39 |

Phần Gildan giữ nguyên (128 / 100 / 0, 0 / 22 / 0, 0 / 34 / 27). Bốn ca C1717 code xử sai:

| Ca | Màu | Nhãn | v4.2 | Số đo chính |
|---|---|---|---|---|
| `r00276` | RED | Không hợp | rõ Hợp | `s10` 0,6%, `s20` 0,9%, `s30` 1,0%, `l10` 13,5%, `le15` 0,1%: **gần như mọi số đo bằng 0** |
| `r00454` | WHITE | Không hợp | rõ Hợp | `s20` 6,9%, `s30` 9,5%, `l10` 4,0%, `q30` 1,5% |
| `r00427` | PEPPER | Cân nhắc | rõ Hợp | `s20` 39%, `s30` 56%, `l10` 12%, `q20` 0,3% |
| `c-3558469b7a84471a-BERRY` | BERRY | Hợp | rõ Không hợp (1c) | `le15` 73%, `s30` 74%, `s20` 2,2% |

**Bộ dò v4.2 trên 403 ca: "Không có bộ mốc dòng 2a nào đủ lề an toàn"** (`python -m training.backtracking.rule_v4_2` dừng ở kiểm chéo). Bỏ 92 ca C1717 thì bộ dò chọn lại đúng mốc v4.2. Nghĩa là "thêm hãng mới chỉ cần chạy lại bộ dò" (mục cuối luật v4.2) không còn đúng.

## Được dùng

- Luật [v4.2](luat-v4-2.md), [v4.1](luat-v4-1.md), [so-sanh-phuong-an-v4-2.md](so-sanh-phuong-an-v4-2.md); code `training/backtracking/rule_v4_2.py`, `rule_v4_2_options.py`.
- Dữ liệu tìm luật 403 ca và ảnh ở trên; số đo trong `per_hex` của `load_cases()`.
- Định nghĩa nhãn: [quy-trinh-agent-phan-loai-design.md](../../docs/requirements/quy-trinh-agent-phan-loai-design.md) mục 3; ảnh mẫu `data/evaluation/vi_du_nhan/`, ảnh ranh giới `data/evaluation/ranh_gioi/`.
- Bảng màu C1717 và mockup: `docs/data/bang-mau-chuan/comfort-colors.csv`, `mockups/`, `configs/mockups.csv`.
- Ca mới cùng kiểu: lấy từ dữ liệu đơn (`data/processed/ca_hop.csv`) hoặc link Comfort Colors chưa dùng, **không** lấy từ bộ test.

## Không được xem

- Mọi thứ của bộ test: `data/evaluation/trace_v0*/`, `data/evaluation/cham_trace_v0.5/`, **`data/evaluation/cham_trace_c1717_v0.1/`** (ảnh, nhãn, `lech.html`, `trong-tai.csv`, `agent/`, `manifest.json`), `data/evaluation/cham_lai_trace_v0.3/`, các thư mục `judge/`.
- Báo cáo trên bộ test: `docs/reports/p05-tool-a-trace*.md`, `docs/reports/p06-tool-b-trace*.md`, `docs/reports/p07-cham-mu.md`; `releases/*.json` mục `known_errors`.
- Trong [kế hoạch training lại](../../docs/phases/training-lai-theo-bang-mau-chuan.md): các ghi chú về `trace-v0.4`, `trace-v0.5`, và trong mục "B2b cho Comfort Colors C1717" các đoạn **"Chấm (16/12/2026)"**, **"Đo v4.2-p7 trên trace-c1717-v0.1"** (có mã ca của bộ test). Các đoạn "Chấm lại 92 ca", "Đưa 92 ca vào dữ liệu tìm luật", "Xem lại 6 ca" thì được đọc.

## Việc cần làm

1. **Xem ảnh bốn ca ở bảng trên** (và các ca Không hợp C1717 GPT đang phải xem) rồi quyết cho từng ca: (a) số đo thiếu một thứ người thấy → cần số đo hoặc dòng luật mới; (b) hex chuẩn C1717 lệch màu vải mockup → sửa bảng màu, không sửa luật; (c) nhãn có thể sai theo định nghĩa → ghi vào danh sách cho người chấm lại, **không** nới luật để khớp nhãn. Lưu ý: chính người chấm tự khớp mình chỉ 3/6 ở các ca này.
2. Riêng `r00276`: mọi số đo gần bằng 0 mà nhãn Không hợp. Kiểm hex RED của C1717 so với vải mockup (`garment_hex`, ΔE) trước khi kết luận cần số đo mới.
3. Quyết cách dò mới khi bộ dò cũ không còn mốc 2a đủ lề (như 11/12): đổi lưới, đổi dạng dòng 2a/2b/1c, hay để một số ca cho GPT. Luật vẫn **chỉ dùng số đo, không ngoại lệ theo tên màu, kiểu áo hay hãng**.
4. Soạn `training/rules/luat-v4-3.md` theo mẫu v4.2: "Đổi so với v4.2", bảng luật, số đo, các quyết định, mốc (để đưa vào `configs/rules-v4.3.json`), cách chọn mốc, tỷ lệ khớp tách **Gildan / C1717**, kiểm chéo theo design, giới hạn, việc cho Opus. Không sửa đè `luat-v4-2.md`.

## Mục tiêu (trên 403 ca)

- **Code tự quyết: 0 ca Không hợp hoặc Cân nhắc vào rõ Hợp, 0 ca Hợp vào rõ Không hợp**, lề 2 lần như v4.2.
- Phần Gildan không tệ hơn v4.2: vẫn 0 sai, tự quyết không giảm quá vài ca.
- Kiểm chéo theo design: báo số lọt như v4.2 (Hợp / Cân nhắc / Không hợp ở phần giữ ra).
- Ghi rõ còn bao nhiêu ca C1717 phải gửi GPT.

## Việc cho Opus (sau khi Fable soạn xong và người duyệt)

1. `training/backtracking/rule_v4_3.py` (hoặc mở rộng `rule_v4_2.py` nếu chỉ đổi mốc), bộ dò ra đúng mốc và bảng trong `luat-v4-3.md`; test từng dòng luật và các ca kiểm.
2. `configs/rules-v4.3.json`; tool A (`agents/color_classifier/decision.py`) đọc được dòng mới; test.
3. Danh sách ca hard của lời dặn GPT (`prompt_trial select`) đổi theo v4.3 và gồm cả ca C1717: báo lại cho phiên soạn p8 ([giao-viec-p8.md](giao-viec-p8.md)) trước khi soạn.
4. Đo v4.3 + lời dặn đang dùng trên **bộ test C1717 kế tiếp** (dựng từ link chưa dùng, hai người chấm mù, một người là designer). `trace-c1717-v0.1` đã khoá cho v4.2-p7.

## Giới hạn

- Tối đa 3 vòng sửa (quy tắc dự án); chưa đạt thì báo Tan.
- 92 ca C1717 do **một người** chấm, nhanh (khoảng 4 giây mỗi ca ở lượt đầu); vùng ranh giới tự khớp 3/6. Mốc dò trên các ca này có thể đổi khi chấm thêm.
- Bảng màu C1717 đo từ mockup, chưa có hex FlashPOD; mọi số đo C1717 phụ thuộc bảng này.
- Thiếu ca áo tối C1717 (chỉ 2 ca Không hợp); luật dò trên dữ liệu này chưa nói được gì về áo tối Comfort Colors. Thêm ca áo tối cần tải design mới (hỏi người dùng trước).

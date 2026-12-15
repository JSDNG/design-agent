# Giao việc: soạn lời dặn GPT bản p8

> Opus viết 15/12/2026 cho **một phiên Fable mới**. Phiên soạn p8 phải là phiên **chưa xem bộ test** (`trace-v0.4`, `trace-v0.5`, cả bản `ban_chay/`). Phiên Opus viết bản này đã xem ảnh bộ test nên không soạn lời dặn. Fable soạn nội dung, Opus đưa vào lệnh thử và chạy, người duyệt.

## Bối cảnh

- Agent dùng luật v4.2 + lời dặn [p7](loi-dan-gpt-p7.md) cho ảnh mockup (người duyệt 14/12, giữ cả ba đoạn nới). Gildan vẫn **chạy ngầm**: seller chỉ thấy cảnh báo ở màu code tự quyết Không hợp.
- Màu áo: GPT xem design trên **mockup trơn** chuẩn (Gildan 5000 mặt trước); số đo của code tính trên hex chuẩn, trùng màu vải của chính mockup đó (lệch tối đa ΔE 0,6 trên 63 màu G5000). Không còn ảnh ghép phẳng.
- Cổng nghiệm thu (review 12/12, không lấy trung bình): **lỗi nặng ≤ 2% số ca Không hợp** của bộ test hai người chấm mù, và bảo mật đạt. Chỉ số chính: bắt được màu chìm, và tỉ lệ hạ nhầm màu Hợp (màu đang bán được).
- p7 đã đo một lần trên bộ test (nhãn cuối 15/12: người 1, designer, người thứ ba phân xử cặp lệch): **chưa qua cổng**, lỗi nặng 4/34 ca Không hợp, và **hạ nhầm gần một phần ba số màu Hợp** (26/82). Chỉ dùng các con số tổng này; không tìm hiểu ca nào của bộ test.
- p7 trên 156 ca khó của dữ liệu tìm luật (ảnh mockup, Codex, nhãn sau đợt chấm lại 14/12: 100 Hợp, 22 Cân nhắc, 34 Không hợp):

  | | p6 mockup | p7 lần 1 | p7 lần 2 |
  |---|---|---|---|
  | Lỗi nặng (người Không hợp, GPT Hợp) | 2/37 | 0/34 | 1/34 (`r05446`) |
  | Hợp bị hạ | 45/104 | 21/100 | 21/100 (13 → Cân nhắc, 8 → Không hợp) |
  | Không hợp → Cân nhắc | 3/37 | 1 | 1 |
  | Ca đổi nhãn giữa hai lần chạy | | | 7/156 |

  Vấn đề còn lại: **vẫn hạ Hợp nhiều**, và câu trả lời **chưa ổn định** giữa hai lần chạy (một ca Không hợp lần 2 thành Hợp).

## Định nghĩa nhãn đã chốt (không đổi)

- Định nghĩa: [quy-trinh-agent-phan-loai-design.md](../../docs/requirements/quy-trinh-agent-phan-loai-design.md) mục 3 (bản chốt 12/12/2026).
- Ảnh mẫu nhãn đã duyệt: `data/evaluation/vi_du_nhan/` (`pairs.jsonl`, `images/`, `answers.csv`; người duyệt đồng ý 49/54, 5 ca đổi đều sang Không hợp).
- **Ảnh mẫu ranh giới** chốt 15/12: `data/evaluation/ranh_gioi/` (`pairs.jsonl` có `case_id` và nhãn cũ, `answers.csv` là nhãn chốt; khớp nhãn cũ 10/10). Hai kiểu ca người chấm dễ lệch nhất, chốt như sau:
  - **Chữ chính** chìm, hoặc phải nhìn kỹ mới đọc được, là **Không hợp**, kể cả khi hình còn rõ và đẹp (chữ trắng trên WHITE chỉ còn đoạn nằm trên vệt màu; dòng chữ xanh navy trên BLACK).
  - **Chi tiết phụ** lẫn vào áo mà design vẫn trọn vẹn là **Cân nhắc** (râu trắng, bông tuyết quanh mặt ông già Noel trên WHITE; sao trang trí đỏ quanh đàn cá trên RED). Phần lẫn vẫn thấy được, có viền hoặc vân (mũ be có vân nhũ trên SAND) thì **Hợp**.
  - Màu tươi trên áo đen đọc được ngay là Hợp; hoạ tiết da báo có viền đậm giữ hình chữ là Hợp; lòng chữ hoạ tiết gần màu áo làm chữ khó đọc là Không hợp.

## Được dùng

- Lời dặn [p6](loi-dan-gpt-p6.md), [p7](loi-dan-gpt-p7.md) (cả mục "Ca cho người chấm lại"); luật [v4.2](luat-v4-2.md).
- Dữ liệu tìm luật, ca khó: `data/evaluation/thu_loi_dan/`:
  - `cases.jsonl`: 156 ca kèm số đo của code;
  - `images-mockup/<case_id>.png`: ảnh GPT xem;
  - `results-p7-mockup.jsonl`, `results-p7-mockup-run2.jsonl` (và p6, p5, p4): câu trả lời GPT;
  - `index.html`: ca GPT chấm khác người, lỗi nặng lên đầu, có cột mọi bản và cả hai lần chạy p7.
  - Nhãn người và bảng so sánh: `python -m training.backtracking.prompt_trial report` (đọc từ `rule_v4_2.load_cases()`, đã gồm đợt chấm lại 14/12).
- Ca mới cùng kiểu lấy từ dữ liệu đơn (`data/processed/ca_hop.csv`), **không** lấy từ bộ test.

## Không được xem

- Mọi thứ của bộ test: `data/evaluation/trace_v0*/`, `data/evaluation/cham_trace_v0.5/` (cả `mockup/`, `ban_chay/`: ảnh, nhãn hai người, `lech.html`, `trong-tai.csv`, kết quả agent), `data/evaluation/cham_lai_trace_v0.3/`, các thư mục `judge/`.
- Báo cáo trên bộ test: `docs/reports/p05-tool-a-trace*.md`, `docs/reports/p06-tool-b-trace*.md`, `docs/reports/p07-cham-mu.md`.
- Trong [kế hoạch training lại](../../docs/phases/training-lai-theo-bang-mau-chuan.md): các mục "Bộ test trace-v0.4", "Agent v0.2 … trên trace-v0.4", "B5 chấm mù vòng V2.1", và các ghi chú về `trace-v0.5` (dựng lại theo màu bán chạy, đo p7 trên trace-v0.5, ảnh mẫu ranh giới). Mấy ghi chú này mô tả ca của bộ test.
- `releases/*.json` mục `known_errors`.

## Việc cần làm

1. Xem 21 ca Hợp bị p7 hạ (cột "p7 mockup" và "p7 mockup lần 2" ở `index.html`). Chia theo kiểu: hạ xuống Cân nhắc vì chi tiết phụ, hạ xuống Không hợp, và hạ ở một lần chạy nhưng không ở lần kia.
2. Với mỗi kiểu, quyết: (a) lời dặn sai so với định nghĩa và ảnh mẫu ranh giới → sửa trong p8; (b) **nhãn người có thể sai** theo định nghĩa → ghi vào danh sách cho người chấm lại, **không** nới lời dặn để khớp nhãn đó.
3. Xem 7 ca đổi nhãn giữa hai lần chạy, nhất là `r05446` (Không hợp lần 2 thành Hợp). Câu nào của p7 để GPT dao động, viết lại cho rõ hơn. Ưu tiên câu hỏi có/không nhìn được trên ảnh (chữ đọc được ngay không, chi tiết đó có phải phần chính không) hơn là cảm nhận chung.
4. Đưa vào lời dặn hai ranh giới đã chốt ở mục trên (chữ chính chìm là Không hợp dù hình còn đẹp; chi tiết phụ lẫn mà design trọn vẹn là Cân nhắc, còn thấy được là Hợp). Không dùng ảnh mẫu ranh giới làm ca đo: chúng là ví dụ định nghĩa.
5. Soạn `training/rules/loi-dan-gpt-p8.md` theo mẫu file p7: "Vì sao phải đổi", "Mục tiêu", khối **Lời dặn** (nguyên văn, chỗ code điền để trong `{…}` như p7), "Đổi so với p7", "Việc cho Opus", "Giới hạn". Mỗi chỗ nới ngoài định nghĩa nhãn viết thành một đoạn rời để người bỏ được.
6. Giữ nguyên các chỗ p7 đang đúng (chữ chính phải đọc được ngay, màu sẫm gần đen trên áo đen là chìm, ba đoạn nới đã duyệt, câu chặn "đọc được nhưng tương phản thấp … là khong_hop") và schema câu trả lời (`vision.SCHEMA`).

## Mục tiêu (trên 156 ca, ảnh mockup, **cả hai lần chạy**)

- **Lỗi nặng: 0 ở cả hai lần.**
- **Hợp bị hạ: dưới 15/100.** Ca hạ đúng theo định nghĩa mà nhãn người là Hợp thì tính riêng, kèm danh sách cho người chấm lại.
- Không hợp → Cân nhắc: không quá 2/34.
- Ca đổi nhãn giữa hai lần chạy: dưới 7/156.

## Việc cho Opus (sau khi Fable soạn xong)

1. Thêm `build_prompt_p8` vào `training/backtracking/prompt_trial.py` (`PROMPTS`), đọc nguyên văn khối lời dặn từ file như p7; test điền đủ chỗ trống.
2. Chạy hai lần qua Codex (tài khoản ChatGPT đã đăng nhập trên máy):
   ```
   python -m training.backtracking.prompt_trial send --prompt p8 --provider codex --workers 4
   python -m training.backtracking.prompt_trial send --prompt p8 --provider codex --workers 4 --run 2
   python -m training.backtracking.prompt_trial report
   ```
3. Báo bảng p7 / p8 (hai lần) và trang ca lệch cho người duyệt. Không đưa p8 vào `vision.py` khi chưa duyệt.

## Giới hạn

- Tối đa 3 vòng sửa (quy tắc dự án); chưa đạt thì báo Tan.
- 156 ca đã dùng để soạn p5, p6, p7: đạt mốc ở đây chưa chứng minh gì về bộ test.
- **Bộ test trace-v0.5 đã khoá cho p7** (review 12/12 bước 5: đo một lần, không sửa sau khi xem). p8 chỉ được đo chính thức trên **bộ test kế tiếp**, dựng từ design mới, hai người chấm mù (một người là designer), kappa ≥ 0,6. Bộ đó chưa có: còn thiếu khoảng 150 design mới.
- Ảnh mẫu ranh giới do người dùng chốt, chưa có anh Tân duyệt. Nếu anh Tân đổi thì p8 phải xem lại.

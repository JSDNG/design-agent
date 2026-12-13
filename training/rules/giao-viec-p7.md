# Giao việc: soạn lời dặn GPT bản p7

> Opus viết 13/12/2026 cho **một phiên Fable mới**. Phiên soạn p7 phải là phiên **chưa xem bộ test** (`trace-v0.4`, `trace-v0.5`). Phiên Opus viết bản này đã xem ảnh bộ test nên không soạn lời dặn. Fable soạn nội dung, Opus đưa vào lệnh thử và chạy, người duyệt.

## Bối cảnh

- Agent đang dùng luật v4.2 + lời dặn [p6](loi-dan-gpt-p6.md). Từ 13/12/2026 agent **chạy ngầm**: seller chỉ thấy cảnh báo ở màu code tự quyết Không hợp. Muốn hiện nhãn cho seller thì bản mới phải qua mốc: điểm TB ≥ 9 **và** lỗi nặng ≤ 2% số ca trên bộ test hai người chấm mù.
- Server giờ cho GPT xem **design trên mockup chuẩn** (Gildan 5000 mặt trước), không còn ảnh ghép phẳng. p7 được thử trên ảnh mockup.
- p6 trên 156 ca khó của dữ liệu tìm luật (104 Hợp, 15 Cân nhắc, 37 Không hợp):

  | | Ảnh phẳng (12/12) | Mockup (13/12) |
  |---|---|---|
  | Khớp nhãn người | 98/156 | 96/156 |
  | Lỗi nặng (người Không hợp, GPT Hợp) | 1/37 | 2/37 |
  | Hợp bị hạ | 44/104 | 45/104 |

  Đổi ảnh không sửa hay làm hỏng p6. Vấn đề chính là **hạ Hợp quá nhiều** (mốc của vòng trước là dưới 35/104).

## Được dùng

- Định nghĩa nhãn: [quy-trinh-agent-phan-loai-design.md](../../docs/requirements/quy-trinh-agent-phan-loai-design.md) mục 3 (bản chốt 12/12/2026).
- Lời dặn [p5](loi-dan-gpt-p5.md), [p6](loi-dan-gpt-p6.md); luật [v4.2](luat-v4-2.md).
- Dữ liệu tìm luật, ca khó: `data/evaluation/thu_loi_dan/`:
  - `cases.jsonl`: 156 ca kèm số đo của code;
  - `images-mockup/<case_id>.png`: ảnh GPT xem (mockup), `images/`: ảnh phẳng cũ;
  - `results-p6-mockup.jsonl`, `results-p6.jsonl` (và p4, p5): câu trả lời GPT;
  - `index.html`: ca GPT chấm khác người, lỗi nặng lên đầu, có câu trả lời mọi bản.
  - Nhãn người: `python -m training.backtracking.prompt_trial report` (đọc từ `rule_v4_2.load_cases()`).
- Ca mới cùng kiểu lấy từ dữ liệu đơn (`data/processed/ca_hop.csv`), **không** lấy từ bộ test.

## Không được xem

- Mọi thứ của bộ test: `data/evaluation/trace_v0*/`, `data/evaluation/cham_trace_v0.5/` (cả `mockup/`), `data/evaluation/cham_lai_trace_v0.3/`, các thư mục `judge/`.
- Báo cáo trên bộ test: `docs/reports/p05-tool-a-trace*.md`, `docs/reports/p06-tool-b-trace*.md`, `docs/reports/p07-cham-mu.md`.
- Trong [kế hoạch training lại](../../docs/phases/training-lai-theo-bang-mau-chuan.md): các mục "Bộ test trace-v0.4", "Agent v0.2 … trên trace-v0.4", "B5 chấm mù vòng V2.1" (có mô tả ca của bộ test).
- `releases/*.json` mục `known_errors` (mô tả ca lỗi của bộ test).

## Việc cần làm

1. Xem ca p6 trên mockup chấm khác người (`index.html`, cột "p6 mockup"). Chia theo kiểu: hạ Hợp xuống Cân nhắc vì chi tiết phụ, hạ Hợp xuống Không hợp, lỗi nặng, Không hợp → Cân nhắc.
2. Với mỗi kiểu, quyết: (a) lời dặn sai → sửa trong p7; (b) **nhãn người có thể sai** theo định nghĩa hiện hành → ghi vào danh sách cho người chấm lại, **không** nới lời dặn để khớp nhãn đó.
   - Đã biết một ca kiểu (b): `r09145` (I'M SANTA, mũ đỏ viền lông trắng trên áo RED), nhãn người Không hợp chấm 11/12, nhưng ngoại lệ phối màu theo áo chốt 12/12 ghi đúng ví dụ này là Hợp. Ca chấm trước 12/12 có thể còn nữa.
3. Soạn `training/rules/loi-dan-gpt-p7.md` theo mẫu file p6: "Vì sao phải đổi", "Mục tiêu", khối **Lời dặn** (nguyên văn, chỗ code điền để trong `{…}` như p6), "Đổi so với p6", "Việc cho Opus", "Giới hạn". Mỗi chỗ nới ngoài định nghĩa nhãn viết thành một đoạn rời để người bỏ được.
4. Giữ nguyên các chỗ p6 đang đúng (chữ chính chìm, cả hình tối trên áo tối, sáng trên sáng, nền đặc lộ ô vuông) và schema câu trả lời (`vision.SCHEMA`).

## Mục tiêu (trên 156 ca, ảnh mockup)

- **Lỗi nặng: 0, tối đa 1/37.**
- **Hợp bị hạ: dưới 35/104.** Ca hạ đúng theo định nghĩa mà nhãn người là Hợp thì tính riêng, kèm danh sách cho người chấm lại.
- Không hợp → Cân nhắc: không tăng so với p6 (3/37).

## Việc cho Opus (sau khi Fable soạn xong)

1. Thêm `build_prompt_p7` vào `training/backtracking/prompt_trial.py` (`PROMPTS`), test điền đủ chỗ trống như test p6.
2. Chạy qua Codex (tài khoản ChatGPT đã đăng nhập trên máy, khoảng 10 giây một ca):
   ```
   python -m training.backtracking.prompt_trial send --prompt p7 --image mockup --provider codex --workers 4
   python -m training.backtracking.prompt_trial report
   ```
3. Báo bảng p6 mockup / p7 mockup và trang ca lệch cho người duyệt. Không đưa p7 vào `vision.py` khi chưa duyệt.

## Giới hạn

- Tối đa 3 vòng sửa (quy tắc dự án); chưa đạt thì báo Tan.
- Nhãn dữ liệu tìm luật chưa khoá hẳn: trang ảnh mẫu `data/evaluation/vi_du_nhan/` (bước 1 của review 12/12) đang chờ Tan hoặc designer duyệt. Nếu người duyệt đổi định nghĩa thì p7 phải xem lại.
- 156 ca là ca đã dùng để soạn p5, p6: đạt mốc ở đây chưa chứng minh gì về bộ test. Đo thật trên `trace-v0.5` (hai người chấm mù) ở phiên khác.

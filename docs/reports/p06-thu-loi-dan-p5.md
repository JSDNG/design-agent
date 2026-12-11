# P06 — Thử lời dặn GPT p5 trên dữ liệu tìm luật, vòng 1/3 (12/12/2026)

> Không đụng bộ test. Lệnh: `python -m training.backtracking.prompt_trial select | send --prompt p4|p5 | report`
> ([prompt_trial.py](../../training/backtracking/prompt_trial.py)). p5 nằm trong lệnh thử, chưa đưa vào agent
> (`vision.PROMPT_VERSION` vẫn `p4`). Nội dung p5: [loi-dan-gpt-p5.md](../../training/rules/loi-dan-gpt-p5.md).

## Ca thử

311 ca dữ liệu tìm luật; tool A luật v4.2 tự quyết 128 Hợp, 27 Không hợp; **156 ca gửi GPT** (người: 104 Hợp,
15 Cân nhắc, 37 Không hợp). Cả p4 và p5 chấm đủ 156/156, không lỗi kỹ thuật. GPT qua Codex, ảnh phẳng trên hex chuẩn.

Nguồn nhãn của 104 ca Hợp: **95 ca từ đơn đã bán (≥ 3 đơn, chưa ai nhìn ảnh)**, 8 ca người chấm lại 11/12 xác nhận
Hợp, 1 ca khác. 37 ca Không hợp đều do người chấm.

## Kết quả

| | p4 | p5 |
|---|---|---|
| Lỗi nặng (người Không hợp, GPT Hợp) | **16/37** | **0/37** |
| Người Không hợp, GPT Cân nhắc | 21/37 | 1/37 |
| Ca Hợp bị hạ | 7/104 | **94/104** (71 thành Không hợp) |
| 8 ca Hợp người đã xác nhận bị hạ | — | **8/8** (6 Cân nhắc, 2 Không hợp) |
| Ca Cân nhắc (15) | Hợp 10, Cân nhắc 4, Không hợp 1 | Cân nhắc 2, Không hợp 13 |

Bảng đủ (GPT × người):

| GPT | p4: Hợp / CN / KH | p5: Hợp / CN / KH |
|---|---|---|
| Hợp | 97 / 10 / 16 | 10 / 0 / 0 |
| Cân nhắc | 7 / 4 / 21 | 23 / 2 / 1 |
| Không hợp | 0 / 1 / 0 | 71 / 13 / 36 |

## Nhận xét

- p4 quá dễ dãi, p5 quá gắt: **không duyệt p5 nguyên bản**, không giữ p4.
- p5 hạ ca Hợp chủ yếu theo bước 3–4 ("tóc hoặc quần áo tan vào áo là chìm, dù mặt còn rõ"): 27/64 ca Hợp bị
  chấm Không hợp là áo BLACK, lý do kiểu "mảng tóc tối chìm vào nền áo đen", "áo khoác tối của nhân vật chìm".
  Mã lý do: `chim_net_chinh` 52, `tuong_phan_thap_vung_lon` 23, `mau_gan_trung_mau_ao` 10.
- Có ca đúng kiểu phối màu theo áo mà định nghĩa nhãn đã thêm ngoại lệ (vd. "mũ tím gần trùng màu áo" trên PURPLE).
  p5 soạn trước ngoại lệ này.
- Nhãn Hợp từ đơn là bằng chứng yếu, nên không chắc p5 sai ở cả 95 ca đó; nhưng p5 hạ cả 8/8 ca Hợp người đã xác nhận.

## Người quyết (12/12/2026)

Dùng p5 làm nền, **chấm nhẹ thêm một chút**. Sửa ở phiên Fable mới (chưa xem bộ test `trace-v0.4`) thành bản p6, rồi
chạy lại cùng 156 ca. Hướng nới (đề xuất của Opus, người đồng ý hướng): bước 3–4 cho tóc / mảng tối của nhân vật trên
áo tối khi dáng vẫn nhận ra; thêm ngoại lệ phối màu theo áo (không cho chữ chính); thêm dải Hợp điểm thấp 7–8. Giữ các
câu chặn lỗi nặng. Mục tiêu vòng 2: lỗi nặng 0 (tối đa 1)/37; 8 ca Hợp đã xác nhận bị hạ ≤ 2; tổng Hợp bị hạ < 1/3.

## Dữ liệu

`data/evaluation/thu_loi_dan/` (không commit): `cases.jsonl` (156 ca, kết quả tool A, không có nhãn),
`results-p4.jsonl`, `results-p5.jsonl`, ảnh `images/<case_id>.png`, trang ca lệch `index.html`.

## Vòng 2/3: p6 (12/12/2026)

Lời dặn [p6](../../training/rules/loi-dan-gpt-p6.md) do phiên Fable chưa xem bộ test soạn, gồm cả hai đoạn nới thêm
(chữ tô hoạ tiết ở bước 4, viền ngoài cùng trùng màu áo ở bước 7; người chưa quyết giữ hay bỏ). Cùng 156 ca, chấm đủ
156/156; 1 ca (r09447) lần đầu bị từ chối vì câu lý do sai định dạng, gửi lại thì chấm được.

| | p4 | p5 | p6 |
|---|---|---|---|
| Lỗi nặng (người Không hợp, GPT Hợp) | 16/37 | 0/37 | **1/37** |
| Người Không hợp, GPT Cân nhắc | 21/37 | 1/37 | 3/37 |
| Ca Hợp bị hạ | 7/104 | 94/104 | **44/104** (23 Cân nhắc, 21 Không hợp) |
| Ca Cân nhắc (15) | Hợp 10, CN 4, KH 1 | CN 2, KH 13 | Hợp 1, CN 5, KH 9 |

Bảng p6 (GPT × người: Hợp / Cân nhắc / Không hợp): Hợp 60 / 1 / 1; Cân nhắc 23 / 5 / 3; Không hợp 21 / 9 / 33.

- Lỗi nặng: đạt mốc "tối đa 1". Ca lỗi: `c-a8d4bb1ebd51a24c-BLACK` (GPT Hợp 7 điểm).
- Hợp bị hạ 44/104: **chưa đạt** mốc dưới 35, đúng như phiên Fable ước (35–45).
  - 23 ca xuống Cân nhắc vì chi tiết phụ kém nổi (sao trang trí, dây đèn mảnh, viền vàng trên ASH GREY, viền xám trên
    SAND…). Theo định nghĩa nhãn, chi tiết phụ chìm mà design còn trọn vẹn là Cân nhắc, nên phần lớn nhóm này chấm
    đúng định nghĩa; nhãn Hợp của chúng lấy từ đơn đã bán.
  - 21 ca xuống Không hợp, chủ yếu vì chữ chính tương phản thấp (FAITH trên RED, NEVER GO và SAGITTARIUS trên BLACK,
    CHICAGO trên DARK HEATHER, LIBRA trên PURPLE…) — đúng nhóm phiên Fable cho là hạ đúng theo ảnh.
- Chưa tách được tác dụng riêng của hai đoạn nới thêm (cần chạy thêm một bản bỏ hai đoạn đó).

## Người duyệt p6 (12/12/2026)

Duyệt p6 như đã chạy (giữ cả hai đoạn nới thêm). Đã đưa vào agent: `vision.PROMPT_VERSION = "p6"`, khối lời dặn lấy
nguyên văn từ `loi-dan-gpt-p6.md` (kiểm khớp với lời dặn lúc thử). Tool A luôn đo thêm phần in |ΔL*| < 15
(`decision.PROMPT_LIGHTNESS_DELTA`, trong `lightness_submerged_by_delta`) để điền vào lời dặn; mốc này không đổi quyết
định của luật. Kết quả tool A cũ chưa có số này: chạy lại tool A trước tool B. Việc tiếp: chạy tool A + tool B (p6) trên
`trace-v0.4` một lần.

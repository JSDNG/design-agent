# P00-T02 — Hex áo đo từ mockup (chưa nghiệm thu)

> Việc kiểm chéo một lần, đã xong. Script `build_mockup_hex.py` đã gỡ khỏi repo; lấy lại bằng `git show 8123494:training/datasets/build_mockup_hex.py`.

Nguồn: [Nguồn dữ liệu](../data/nguon-du-lieu.md). Kết quả: [hex-tu-mockup.md](../data/hex-tu-mockup.md), `data/processed/hex_tu_mockup.csv`.

## Cách làm
1. `python -m training.datasets.build_mockup_hex fetch`: tải tối đa 4 mockup cho mỗi cặp (63 cặp, 252 ảnh).
2. AI xem ảnh, bỏ ảnh sai màu hoặc chỉ là file design, khoanh vùng vải: 133 vùng, lưu `data/mockups/annotations.json`.
3. `python -m training.datasets.build_mockup_hex report`: trung vị pixel, so ΔE2000 với hex xưởng.

## Kết quả
63 cặp: 28 khớp, 13 gần, 13 lệch, 9 không có ảnh. Trong 30 cặp có từ 2 ảnh đồng nhất: 22 khớp, 5 gần, 3 lệch.

## Độ tin cậy
- Việc chọn ảnh và vùng đo không mù: người chọn (AI) biết tên màu và đã đọc bảng hex xưởng. Phần lớn ảnh chỉ xác nhận màu bằng mắt.
- Vùng đo đợt đầu sai nhiều (trúng nền, da, hình in), đã chọn lại toàn bộ. Chưa có người thứ hai kiểm.
- Ngưỡng ΔE 5 và 10 chưa được duyệt.

## Còn lại
- 9 cặp cần ảnh đúng màu; các cặp lệch hoặc "Xem lại" cần ảnh phôi của xưởng.
- Đã xử lý: các script đọc hex qua `training/datasets/hex_table.py` thay cho file hex cũ không còn.
- `.gitignore` có dòng `data/` nên `docs/data/` cũng không được commit.

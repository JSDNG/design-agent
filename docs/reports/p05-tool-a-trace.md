# P05 — Tool A trên bộ trace (chưa nghiệm thu)

Luật `v4.1`, đo `m2`. Lệnh: `python -m evaluation.evaluators.run_tool_a`. Mỗi màu chạy với mọi hex trong bảng hex tạm.

- Chạy 100/100 cặp không lỗi, 1.35 giây mỗi cặp. Mọi kết quả đúng hợp đồng dữ liệu; 56 cặp hoàn tất có nhãn và điểm (điểm từ 0.0 đến 10.0, cách tính tạm).
- Cần gọi GPT: **44/100** cặp.

| Tool quyết | Số cặp | Người: Hợp | Cân nhắc | Không hợp |
|---|---|---|---|---|
| Hợp | 51 | 50 | 1 | 0 |
| Không hợp | 5 | 0 | 0 | 5 |
| Ca khó | 44 | 30 | 4 | 10 |

## Ca tool quyết khác người

| Ca | Màu | Tool | Người |
|---|---|---|---|
| trace-v0-005 | NAVY | Hợp | Cân nhắc |

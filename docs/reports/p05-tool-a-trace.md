# P05 — Tool A trên bộ trace (chưa nghiệm thu)

Luật `v4.1`, đo `m2`. Lệnh: `python -m evaluation.evaluators.run_tool_a`. Mỗi màu chạy với mọi hex trong bảng hex tạm.

- Chạy 84/84 cặp không lỗi, 0.64 giây mỗi cặp. Mọi kết quả đúng hợp đồng dữ liệu; 55 cặp hoàn tất có nhãn và điểm (điểm từ 0.0 đến 10.0, cách tính tạm).
- Cần gọi GPT: **29/84** cặp.

| Tool quyết | Số cặp | Người: Hợp | Cân nhắc | Không hợp |
|---|---|---|---|---|
| Hợp | 49 | 47 | 1 | 1 |
| Không hợp | 6 | 0 | 0 | 6 |
| Ca khó | 29 | 21 | 3 | 5 |

## Ca tool quyết khác người

| Ca | Màu | Tool | Người |
|---|---|---|---|
| trace-v0-005 | NAVY | Hợp | Cân nhắc |
| trace-v0-024 | MILITARY GREEN | Hợp | Không hợp |

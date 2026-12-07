# P05 — Tool A trên bộ trace (chưa nghiệm thu)

Luật `v0`, đo `m2`. Lệnh: `python -m evaluation.evaluators.run_tool_a`. Mỗi màu chạy với mọi hex trong bảng hex tạm.

- Chạy 100/100 cặp không lỗi, 0.30 giây mỗi cặp. Đủ trường: 100/100; `score` còn trống vì chưa có cách tính.
- Cần gọi GPT: **72/100** cặp.

| Tool quyết | Số cặp | Người: Hợp | Cân nhắc | Không hợp |
|---|---|---|---|---|
| Hợp | 23 | 20 | 2 | 1 |
| Không hợp | 5 | 0 | 1 | 4 |
| Ca khó | 72 | 30 | 17 | 25 |

## Ca tool quyết khác người

| Ca | Màu | Tool | Người |
|---|---|---|---|
| trace-v0-002 | BLACK | Hợp | Cân nhắc |
| trace-v0-026 | RED | Hợp | Cân nhắc |
| trace-v0-032 | MILITARY GREEN | Hợp | Không hợp |
| trace-v0-071 | PURPLE | Không hợp | Cân nhắc |

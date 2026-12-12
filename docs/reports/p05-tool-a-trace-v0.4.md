# P05 — Tool A trên bộ trace (chưa nghiệm thu)

Luật `v4.2`, đo `m2`, bộ trace `trace-v0.4`. Lệnh: `python -m evaluation.evaluators.run_tool_a`. Mỗi màu chạy với hex của bảng màu chuẩn.

- Chạy 107/107 cặp không lỗi, 0.90 giây mỗi cặp. Mọi kết quả đúng hợp đồng dữ liệu; 50 cặp hoàn tất có nhãn và điểm (điểm từ 0.0 đến 10.0, cách tính tạm).
- Cần gọi GPT: **57/107** cặp.

| Tool quyết | Số cặp | Người: Hợp | Cân nhắc | Không hợp |
|---|---|---|---|---|
| Hợp | 33 | 25 | 4 | 4 |
| Không hợp | 17 | 0 | 0 | 17 |
| Ca khó | 57 | 14 | 9 | 34 |

## Ca tool quyết khác người

| Ca | Màu | Tool | Người |
|---|---|---|---|
| trace-v0-006 | FOREST GREEN | Hợp | Cân nhắc |
| trace-v0-028 | LIGHT PINK | Hợp | Không hợp |
| trace-v0-062 | WHITE | Hợp | Cân nhắc |
| trace-v0-068 | ORANGE | Hợp | Không hợp |
| trace-v0-072 | SAND | Hợp | Không hợp |
| trace-v0-078 | LIGHT BLUE | Hợp | Cân nhắc |
| trace-v0-099 | NAVY | Hợp | Cân nhắc |
| trace-kc-v0.2-032 | HEATHER RADIANT ORCHID | Hợp | Không hợp |

# P06 — Tool B trên bộ trace (chưa nghiệm thu)

Lệnh: `python -m evaluation.evaluators.run_tool_b --send`. GPT xem **ảnh phẳng**, chưa phải mockup.

- GPT đã chấm 57; lỗi 0; chưa gửi 0.

| GPT chấm | Số cặp | Người: Hợp | Cân nhắc | Không hợp |
|---|---|---|---|---|
| Hợp | 21 | 7 | 4 | 10 |
| Cân nhắc | 6 | 5 | 1 | 0 |
| Không hợp | 30 | 2 | 4 | 24 |

## Cả agent trên `trace-v0.4` (luật v4.2 + lời dặn p6, 12/12/2026)

Tool A tự quyết 50 ca, GPT chấm 57 ca (một ca treo do lỗi gọi Codex, đã sửa ở `providers/codex.py`, gửi lại được).

| Agent chấm | Số cặp | Người: Hợp | Cân nhắc | Không hợp |
|---|---|---|---|---|
| Hợp | 54 | 32 | 8 | 14 |
| Cân nhắc | 6 | 5 | 1 | 0 |
| Không hợp | 47 | 2 | 4 | 41 |

- Khớp nhãn người 74/107. Ca Hợp bị hạ 7/39.
- **Lỗi nặng (người Không hợp, agent Hợp): 14/55.** 4 ca do code (tr-053, tr-055, tr-029, tr-012; điểm 7,2–7,7, người đã
  quyết là Hợp điểm thấp). **10 ca do GPT**: trace-v0-007, 009, 044, 045, 052, 074, 079, 084, trace-kc-v0.2-027, 036;
  GPT cho điểm 7–9 (8 ca ở 7–8).
- Trên dữ liệu tìm luật p6 chỉ có 1/37 lỗi nặng; trên bộ test 10/34 ca Không hợp GPT chấm. Chênh lớn; chưa rõ do nhãn
  bộ test chấm gắt hơn nhãn dữ liệu tìm luật hay do các đoạn nới của p6. Phiên chạy này đã xem bộ test nên không sửa
  luật hay lời dặn theo kết quả này.

**Người quyết (12/12/2026):** giữ lời dặn p6 sau khi xem 10 ca GPT để lọt; không mở vòng 3. Bước tiếp: B5 chấm mù.

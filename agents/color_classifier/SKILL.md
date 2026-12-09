# Design Color Agent

Với mỗi cặp design × màu áo, agent trả lời một câu: **in design này lên áo màu này thì chữ chính và hình chính còn nhìn rõ không**. Không xét đẹp xấu hay có bán được không. Kết quả là gợi ý cho seller; agent không bật hay tắt màu.

## Khi nào dùng
- Kiểm tra một design hợp với những màu áo nào trước khi mở bán.
- Gọi qua lệnh trên máy hoặc qua API (mục Cách chạy).

## Đầu vào
File design PNG nền trong suốt, loại áo, một hoặc nhiều màu áo, và có gọi GPT cho ca khó hay không. Chi tiết: [dau-vao-dau-ra.md](references/dau-vao-dau-ra.md). Loại áo và màu nhận được: [mau-ban-chay-theo-loai-ao.md](references/mau-ban-chay-theo-loai-ao.md). Mã hex từng màu: [bang-mau-hex.md](references/bang-mau-hex.md).

## Đầu ra (mỗi màu)
| Nhãn | Nghĩa | Điểm |
|---|---|---|
| Hợp | Chữ và hình chính nổi rõ | 7–10 |
| Cân nhắc | Vẫn đọc được hết, nhưng một phần chính phải nhìn kỹ mới thấy | 4–6 |
| Không hợp | Một phần chính chìm vào màu áo, hoặc nền đặc lộ thành ô vuông | 0–3 |

Kèm mã lý do và câu lý do tiếng Việt (ca Hợp để trống), nguồn quyết định (code hoặc GPT) và số đo. Định dạng đầy đủ: [dau-vao-dau-ra.md](references/dau-vao-dau-ra.md).

## Cách quyết định
1. **Code đo** design trên từng mã hex của màu áo: bao nhiêu % phần in gần màu áo, bao nhiêu % là mảng gần màu áo lộ ra nền áo (không có viền bao), design to hay nhỏ.
2. **Code áp luật**, xét từ trên xuống, một dòng chỉ tính khi đúng với mọi mã hex của màu: rõ chìm thì Không hợp, rõ nổi thì Hợp, còn lại là ca khó. Luật và ngưỡng: [luat.md](references/luat.md).
3. **GPT xem ảnh ghép** (design đặt trên màu áo) chỉ cho ca khó, và chỉ khi người gọi bật gọi GPT.
4. **Kiểm câu trả lời GPT**: sai định dạng thì không nhận. GPT nói Hợp mà mảng lộ ra nền áo ở mức Không hợp thì hạ xuống Cân nhắc 5. GPT lỗi hoặc quá giờ thì ghi trạng thái lỗi, không tự gán Không hợp.

## Lời dặn GPT
- Chỉ xét chữ chính (dòng chữ lớn mang thông điệp) và hình chính (nhân vật hoặc vật thể lớn nhất). Chi tiết phụ như chữ ký, ký hiệu ®, chữ rất nhỏ, hoa văn, nét trang trí mảnh có chìm cũng không hạ nhãn.
- Mảng gần màu áo có viền màu khác bao quanh, hoặc nằm trong khung màu khác, vẫn giữ dáng: không tính là chìm.
- Mảng lớn của hình chính trùng màu áo mà không có viền: Không hợp. Viền mảnh hoặc đứt đoạn, phải nhìn kỹ mới thấy dáng: tối đa Cân nhắc.
- Một dòng chữ chìm đến mức không đọc được: Không hợp, dù phần hình còn rõ.
- Ảnh chụp hoặc tranh hình chữ nhật có chủ ý: khung không phải nền đặc, chỉ chấm nội dung bên trong.
- Chấm đúng như ảnh đang thấy, không suy đoán chuyện in nhỏ hay in mờ.
- An toàn trước: cho qua một màu bị chìm tệ hơn nhiều so với hạ nhầm một màu tốt. Nhãn phải khớp với câu lý do.

## Cách chạy
Cần Python 3.12+ và uv; gọi GPT thì cần thêm Codex CLI đã đăng nhập.
```bash
unzip design-color-agent-v0.1.0.zip && cd design-color-agent-v0.1.0
uv sync --frozen --no-dev
.venv/bin/python -m tools.measure_design --design a.png --style Hoodie --color BLACK --color WHITE [--send]
.venv/bin/python -m app.api.main          # API trên 127.0.0.1:8000, thử trên trình duyệt ở /docs
```
| API | Việc |
|---|---|
| `GET /health` | Phiên bản luật, lời dặn GPT, cách đo |
| `GET /v1/styles` | Loại áo và màu kiểm tra được |
| `POST /v1/checks` | JSON: `design_url`, `product_style`, `colors`, `use_gpt` |
| `POST /v1/checks/upload` | Form: `file` (PNG), `product_style`, `colors` (lặp lại), `use_gpt` |

Lỗi: 400 request sai (link lạ, loại áo hoặc màu không có, file không phải PNG), 422 thiếu trường, 502 tải design lỗi, 503 muốn gọi GPT mà máy chưa có Codex.

## Phạm vi và an toàn
- Chỉ ghi file kết quả và nhật ký trên máy (`data/evaluation/manual/`). Không ghi database; không sửa design, listing, file in hay dữ liệu tài chính.
- Ảnh chỉ gửi GPT khi người gọi bật gửi, và chỉ ca khó. Không gửi link, token hay dữ liệu shop.
- Link design chỉ nhận https từ máy chủ ảnh design của team. Kết quả và câu lỗi không chứa link.

## Tài liệu
| File | Nội dung |
|---|---|
| [luat.md](references/luat.md) | Luật quyết định, ngưỡng, ý nghĩa từng số đo |
| [dau-vao-dau-ra.md](references/dau-vao-dau-ra.md) | Trường nhận và trả, nhãn, điểm, trạng thái, mã lý do, ví dụ |
| [mau-ban-chay-theo-loai-ao.md](references/mau-ban-chay-theo-loai-ao.md) | Loại áo và màu nhận được, tone từng màu |
| [bang-mau-hex.md](references/bang-mau-hex.md) | Mã hex từng màu áo |
| [kiem-chung.md](references/kiem-chung.md) | Kết quả kiểm chứng trên bộ test 100 cặp và lỗi đã biết |

Phiên bản các thành phần và mã băm từng file: `release.json` trong bản xuất.

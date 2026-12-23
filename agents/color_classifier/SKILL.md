# Design Color Agent

Với mỗi cặp design × màu áo, agent trả lời một câu: **in design này lên áo màu này thì design có nổi rõ và trọn vẹn không**. Không xét đẹp xấu hay có bán được không. Kết quả là gợi ý cho seller; agent không bật hay tắt màu.

## Khi nào dùng
- Kiểm tra một design hợp với những màu áo nào trước khi mở bán.
- Gọi qua lệnh trên máy hoặc qua API (mục Cách chạy).

## Đầu vào
File design PNG nền trong suốt, mã kiểu áo (vd. `G18500`), một hoặc nhiều màu áo, và có gọi GPT cho ca khó hay không. Chi tiết: [dau-vao-dau-ra.md](references/dau-vao-dau-ra.md). Agent nhận mọi kiểu áo × màu trong bảng màu chuẩn: [bang-mau-hex.md](references/bang-mau-hex.md).

## Đầu ra (mỗi màu)
| Nhãn | Nghĩa | Điểm |
|---|---|---|
| Hợp | Design nổi rõ trên màu áo (7–8: in được nhưng không nổi bật) | 7–10 |
| Cân nhắc | Phần chính (chữ chính, hình chính) rõ; chỉ chi tiết phụ kém nổi, design vẫn trọn vẹn | 4–6 |
| Không hợp | Một phần chính chìm hoặc phải nhìn kỹ mới đọc được (kể cả khác màu mà gần cùng độ sáng với áo); hoặc chi tiết phụ chìm làm design không còn trọn vẹn; hoặc nền đặc lộ thành ô vuông | 0–3 |

Kèm mã lý do và câu lý do tiếng Việt (ca Hợp để trống), nguồn quyết định (code hoặc GPT) và số đo. Định dạng đầy đủ: [dau-vao-dau-ra.md](references/dau-vao-dau-ra.md).

## Seller thấy gì (chạy ngầm, người duyệt 13/12/2026)
Bản này **chưa qua mốc nghiệm thu** (V2.1: lỗi nặng 14/55 ca Không hợp bị cho Hợp), nên chạy ngầm:
- **Chỉ cảnh báo** màu mà **code** tự quyết Không hợp (`seller_view = canh_bao`; trên `trace-v0.4` đúng 17/17).
- **Không hiện** nhãn Hợp, Cân nhắc, hay bất kỳ nhãn nào của GPT (`seller_view = khong_hien`). Các nhãn này vẫn trả về và lưu để đối chiếu với lựa chọn thật của seller.
- Khi báo cho người dùng, không nói màu nào "Hợp"; chỉ nêu màu bị cảnh báo kèm lý do. Hàm: `contract.seller_view`.
- Hiện thêm nhãn chỉ khi có bản mới qua cổng cứng, không bình quân điểm: lỗi nặng ≤ 2% số ca Không hợp **và** bảo mật đạt (`tools.release.acceptance_failures`), đo một lần trên bộ test hai người chấm mù.

## Cách quyết định
1. **Code đo** design trên mã hex của màu áo: bao nhiêu % phần in gần màu áo, bao nhiêu % là mảng gần màu áo lộ ra nền áo (không có viền bao), design to hay nhỏ.
2. **Code áp luật**, xét từ trên xuống: rõ chìm thì Không hợp, rõ nổi thì Hợp, còn lại là ca khó. Luật và ngưỡng: [luat.md](references/luat.md).
3. **GPT xem ảnh** chỉ cho ca khó, và chỉ khi người gọi bật gọi GPT: design đặt trên mockup trơn của màu áo (Gildan 5000 mặt trước, `configs/mockups.csv`, ảnh ở `data/mockups/`; lời dặn p7). Màu tên khác mà cùng màu vải (ΔE ≤ 1) dùng chung mockup. Màu không có mockup đủ gần thì ca khó **không gửi GPT**, ghi "Chưa có mockup trơn"; không dùng ảnh ghép phẳng. Danh sách màu còn thiếu: `python -m tools.missing_mockups`.
4. **Kiểm câu trả lời GPT**: sai định dạng thì không nhận. GPT nói Hợp mà mảng lộ ra nền áo ở mức Không hợp thì hạ xuống Cân nhắc 5. GPT lỗi hoặc quá giờ thì ghi trạng thái lỗi, không tự gán Không hợp.

## Lời dặn GPT (bản p7, ảnh mockup trơn)
- Chấm gắt: cho qua một màu bị chìm tệ hơn nhiều so với hạ nhầm một màu tốt; phân vân thì chọn nhãn chặt hơn. Chỉ hạ nhãn vì thứ người mặc áo thật sự thấy thiếu hoặc khó đọc.
- Chỉ một thứ làm hạ nhãn: **màu** của một phần design không tách khỏi màu áo. Chữ nhỏ, nét mảnh, design nhiều chi tiết không phải lý do hạ. Chỉ chấm design, không chấm nếp vải hay dáng áo; in to hay nhỏ chấm như nhau.
- Một phần bị chìm khi gần trùng màu áo, hoặc khác màu nhưng gần cùng độ sáng với áo (tối trên áo tối, nhạt trên áo nhạt). Riêng áo đen: màu tươi (đỏ tươi, xanh lá, xanh dương, tím tươi, cam) đọc được ngay thì không chìm, Hợp điểm thấp; màu sẫm gần đen vẫn chìm.
- Viền mảnh không cứu được một phần chính đã chìm gần hết; chỉ viền dày, đậm, liền nét mới giữ được dáng.
- Chữ chính phải đọc được ngay, không có ngoại lệ. Một hai chữ cái kém nổi mà cả từ vẫn đọc ngay thì không tính là chìm. Chữ tô hoạ tiết: màu chiếm phần lớn thân chữ gần màu áo thì chìm.
- Tóc, quần áo, mảng tối của nhân vật lẫn vào áo tối không tính là chìm khi nhìn lướt vẫn nhận ra, mặt (mảng sáng) và chữ chính rõ. Cả con vật hoặc nhân vật tối trên áo tối thì vẫn chìm, phụ kiện màu nổi không cứu được.
- Phối màu theo áo: một phần của hình cố ý cùng tông áo mà vẫn nhận ra nhờ viền, ánh nhũ hoặc mảng tương phản thì không tính là chìm (mũ đỏ viền lông trắng trên áo đỏ). Không áp dụng cho chữ chính, hay mảng lớn của hình chính chỉ có viền mảnh.
- Chi tiết phụ chìm mà design còn trọn vẹn: Cân nhắc; không còn trọn vẹn: Không hợp. Không tính: hiệu ứng cố ý tan vào áo (quầng sáng, mép xước, mép mờ), viền ngoài cùng trùng màu áo, một hai chi tiết trang trí lẻ rất nhỏ.
- Ảnh chụp hoặc tranh hình chữ nhật có chủ ý: chấm nội dung bên trong; ảnh sáng cạnh thẳng đứng thành khối trên áo tối không phải lộ nền. Nền đặc ngoài ý muốn lộ thành ô vuông là Không hợp.
- Chấm đúng như ảnh đang thấy, không suy đoán chuyện in nhỏ hay in mờ. Nhãn phải khớp với câu lý do; lý do phải nói màu gì trên màu áo gì.

## Cách chạy
Cần Python 3.12+ và uv; gọi GPT thì cần biến môi trường `OPENAI_API_KEY` (OpenAI Responses API, model `gpt-6.2-sol`).
```bash
unzip design-color-agent-v<phiên bản>.zip && cd design-color-agent-v<phiên bản>
uv sync --frozen --no-dev
.venv/bin/python -m tools.measure_design --design a.png --style G18500 --color BLACK --color WHITE [--send]
AGENT_API_KEY=… .venv/bin/python -m app.api.main   # server nhận job trên 127.0.0.1:8000, thử ở /docs
```
Server cấu hình bằng biến môi trường (`.env.example`); chạy trên Debian bằng `deploy/debian/`. Mọi đường dẫn `/v1/*` cần header `Authorization: Bearer <AGENT_API_KEY>`.

| API | Việc |
|---|---|
| `GET /health` | Phiên bản luật, lời dặn GPT, cách đo (không cần khoá) |
| `GET /v1/styles` | Mã kiểu áo và màu kiểm tra được |
| `POST /v1/jobs` | Xếp hàng job, JSON: `design_url`, `product_style` (mã kiểu áo), `colors`, `use_gpt`, `callback_url`; header `Idempotency-Key` chống trùng. Trả 202 và `job_id` |
| `GET /v1/jobs/{job_id}` | `queued` / `running` / `completed` / `failed`, kèm kết quả hoặc lỗi |
| `POST /v1/checks`, `/v1/checks/upload` | Chấm ngay, đợi kết quả trong response (để thử tay) |

Lỗi: 401 sai khoá, 400 request sai (link lạ, kiểu áo hoặc màu không có trong bảng chuẩn, file không phải PNG, callback lạ), 409 `Idempotency-Key` đã dùng cho request khác, 422 thiếu trường, 502 tải design lỗi, 503 muốn gọi GPT mà máy chưa đặt `OPENAI_API_KEY`. Chi tiết: `docs/integration/nhung-agent-vao-inkmotion.md` trong repo nguồn.

## Phạm vi và an toàn
- Chỉ ghi file kết quả, nhật ký và hàng đợi job trên máy (`data/`). Không ghi database của hệ thống gọi; không sửa design, listing, file in hay dữ liệu tài chính.
- Ảnh chỉ gửi GPT khi người gọi bật gửi, và chỉ ca khó. Không gửi link, token hay dữ liệu shop.
- Link design chỉ nhận https từ máy chủ ảnh design của team hoặc máy chủ trong `AGENT_DESIGN_HOSTS`. Server không lưu link; kết quả và câu lỗi không chứa link.

## Tài liệu
| File | Nội dung |
|---|---|
| [luat.md](references/luat.md) | Luật quyết định, ngưỡng, ý nghĩa từng số đo |
| [dau-vao-dau-ra.md](references/dau-vao-dau-ra.md) | Trường nhận và trả, nhãn, điểm, trạng thái, mã lý do, ví dụ |
| [bang-mau-hex.md](references/bang-mau-hex.md) | Kiểu áo, màu và mã hex agent nhận (các cặp đang dùng) |
| [kiem-chung.md](references/kiem-chung.md) | Kết quả kiểm chứng trên bộ test, đạt hay chưa, và lỗi đã biết |

Phiên bản các thành phần và mã băm từng file: `release.json` trong bản xuất.

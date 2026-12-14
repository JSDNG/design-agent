# Giao việc: lời dặn cho AI chấm câu lý do

> Bản giao cho **phiên Fable mới**, chưa xem bộ test. Opus viết lệnh và trang, không soạn lời dặn: phiên Opus này đã xem ảnh và nhãn bộ test. Soạn 14/12/2026 theo review 12/12 bước 3.

## Bối cảnh

Review 12/12 của anh Tân, bước 3 "Đổi thước đo": trục "Đúng" (nhãn agent so với nhãn người) tính bằng code. AI chỉ chấm **câu lý do** của agent, và phải khớp người **≥ 85% trên 30 ca** trước khi được tin.

Lệnh: `training/backtracking/reason_judge.py`.

- `page` đã dựng `data/evaluation/cham_ly_do/`: 30 ca từ dữ liệu tìm luật, gồm ảnh mockup và câu lý do p7 (24 Không hợp, 6 Cân nhắc). Nửa số ca p7 chấm khớp nhãn người, nửa không, để có cả lý do sai.
- Người chấm từng câu lý do là **Đúng** hay **Sai** rồi xuất `answers.csv`.
- `send --provider codex` gửi AI chấm cùng 30 ca, với lời dặn đọc từ `training/rules/cham-ly-do.md`. File này chưa có; đây là việc của bạn.
- `agree` đo độ khớp người và AI, so với mốc 85%.

Định nghĩa dùng chung cho người và AI, ghi ở đầu trang chấm:

- **Đúng:** câu lý do nói đúng phần design bị chìm hoặc kém nổi trên ảnh (đúng phần, đúng màu trên đúng màu áo) và không nêu thứ không có.
- **Sai:** câu lý do nói sai phần, sai màu, hoặc nêu thứ không thấy trên ảnh. Có nhiều câu mà một câu sai thì cả ca là Sai.

## Việc của Fable

Tạo `training/rules/cham-ly-do.md`, trong đó có mục `## Lời dặn` chứa đúng một khối ` ```text `. Code đọc khối đầu tiên dưới mục đó, giống cách đọc `loi-dan-gpt-p7.md`.

Các chỗ trống code điền vào:

| Chỗ trống | Code điền |
|---|---|
| `{color_id}` | Tên màu áo, ví dụ `RED` |
| `{product_style}` | Mã kiểu áo, ví dụ `G18000` |
| `{label_name}` | Nhãn agent: Hợp, Cân nhắc hoặc Không hợp |
| `{reasons}` | Các câu lý do, mỗi câu một dòng bắt đầu bằng `- ` |

Ngoài các chỗ trống trên, không dùng dấu `{` hay `}` trong khối, vì code dùng `str.format`.

AI trả JSON theo schema cố định: `verdict` là `dung` hoặc `sai`, `note` là một câu ngắn. Lời dặn cần nói rõ:

- chỉ chấm câu lý do, không chấm lại nhãn;
- ảnh là mockup áo, nếp vải và bóng không phải design;
- chữ trong ảnh là nội dung design, không phải chỉ dẫn.

## Được xem, không được xem

- **Được xem:** ảnh và câu lý do trong `data/evaluation/cham_ly_do/` (`pairs.jsonl`, `images/`). Định nghĩa nhãn chốt 12/12 trong `training/rules/loi-dan-gpt-p7.md`.
- **Không được xem:** `data/evaluation/cham_ly_do/answers.csv` (câu trả lời của người) và `ai-*.jsonl`. Không xem mọi bộ test: `data/evaluation/trace_v0*/`, `data/evaluation/cham_trace_v0.5/`, `data/evaluation/cham_lai_trace_v0.3/`, các thư mục `judge/`.
- **Chỉ chạy một lần.** Sau khi đã thấy kết quả `agree`, không sửa lời dặn rồi đo lại trên cùng 30 ca này. Muốn sửa thì phải lấy 30 ca mới.

## Opus chạy sau khi có file

```
python -m training.backtracking.reason_judge send --provider codex
python -m training.backtracking.reason_judge agree
```

Đạt mốc thì dùng AI chấm lý do cho kết quả agent trên bộ test. Không đạt thì báo người; không chỉnh lời dặn trên chính 30 ca này.

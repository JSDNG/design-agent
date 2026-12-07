# Architecture

## Blueprint đề xuất
```mermaid
flowchart TD
 A[Ready / Listing form / Schedule] --> B[Async job]
 B --> C[Validate input and color scope]
 C --> D[Python Tool A: palette, Delta E, submerged area, background]
 D -->|Clear| F[Validated result]
 D -->|Borderline| E[GPT via Codex: mockup]
 E --> F
 F --> G[design_color_checks]
 G --> H[Design UI]
 G --> I[Listing UI]
```
**Sơ đồ đã được duyệt** (ghi nhận 07/12/2026 theo người triển khai báo). Không có đường ghi Design, Listing hoặc tài chính.

Tạm thời (07/12/2026): nhập input thủ công để test trước; các điểm kích hoạt tự động ở node A chưa làm. Sơ đồ này là luồng trong hệ thống; giai đoạn hiện tại theo [quy trình training](03-training-workflow.md): kết quả lưu ra file, không ghi database.

## Công nghệ đề xuất
Python 3.12 + uv, Pillow, NumPy, scikit-image, Pydantic, YAML, pytest, Ruff. OpenCV/Pandas nếu cần. Node/TypeScript adapter cho Codex SDK sau PoC. FastAPI, queue, Docker ở P10; chọn queue sau khi biết hạ tầng. Không cần GPU, vector DB, RAG hay fine-tuning.

## Module boundaries
`src/schemas`, `loaders`, `analyzers`, `rules`, `classifiers`, `providers`, `utils`; `agent/` adapter AI; `configs/` canonical rules; `data/` raw/processed/designs/evaluation; `tests/`; `skills/`. Giữ thư mục tương đương đã có. Python core không phụ thuộc DB hoặc Codex; provider interface nhận input tối thiểu và trả output validated. API/worker là lớp ngoài.

Repo hiện dùng `app/` (api, core, schemas, workers), `tools/`, `agents/`, `providers/`, `training/`, `evaluation/`, `integrations/`, khác layout `src/` ở trên. Cần chốt một cấu trúc trước P01-T03.

## Phân tích ảnh
Chuẩn hóa RGB/profile, alpha mask; đo CIEDE2000 trên Lab, lưu phân bố và tỷ lệ vùng chìm theo ngưỡng đã duyệt. Alpha bán trong suốt cần mô phỏng nền; công thức compositing và mẫu số diện tích phải được version hóa. Nền đặc chỉ là dấu hiệu, không phải lỗi chắc chắn. Preview phẳng không thay thế mockup thật. HEX theo supplier/style khi có; thiếu hoặc xung đột không đoán. Cách kết luận khi vẫn còn nhiều HEX chưa chốt ([Q06](decisions/README.md)). Không dùng tone nghiệp vụ thay cho độ sáng vật lý.

## Bảo mật và vận hành
Dữ liệu lọc theo team trước khi vào agent; file cục bộ được cấp quyền tối thiểu; không gửi URL nội bộ/token. Không cấp quyền DB rộng cho runtime AI. Writer riêng chỉ ghi bảng gợi ý; không xóa. Job idempotent theo design version/file hash, style/color, rule version; kết quả cũ không ghi đè kết quả mới. Lỗi provider là trạng thái kỹ thuật, không phải nhãn Không hợp. Log redact; tách phiên build/judge; giữ dataset và rules versioned.

## Quyết định chưa chốt
SDK/auth, host, queue, SLA, aggregation nhiều HEX, UI tắt sẵn và schema DB vật lý cần PoC/ADR/Tan duyệt. Kiến trúc mới đối chiếu repo ở mức cây thư mục.

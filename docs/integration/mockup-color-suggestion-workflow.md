# Mockup – Color Suggestion Workflow

## 1. Mục tiêu

Tự động đề xuất màu áo phù hợp với Design trước khi tạo Mockup chính thức, nhằm:

- Nâng cao chất lượng lựa chọn màu áo.
- Giảm thời gian tạo và lựa chọn Mockup.
- Tối ưu thời gian xử lý và chi phí token của Agent.
- Đảm bảo User có toàn quyền điều chỉnh danh sách màu cuối cùng.

## 2. Điểm kích hoạt

Luồng được kích hoạt tại Inkmotion trong hai trường hợp:

- Tạo Listing đến bước tạo Mockup.
- Thực hiện task tạo Mockup.

## 3. Luồng nghiệp vụ

### Bước A – Gửi Design kèm 10 màu sơ bộ (Inkmotion)

1. Lấy một mặt Design để phân tích.
2. Lấy 10 màu sơ bộ đầu tiên của Design.
3. Gửi kèm với Design 10 màu sơ bộ đó sang Agent trong một lần gửi.

Không dùng Tool lọc màu riêng. Danh sách 10 màu sơ bộ là danh sách Inkmotion gửi đi, không cần thêm bước lưu riêng. Giới hạn 10 màu để Agent không phải phân tích toàn bộ bảng màu.

### Bước B – Đánh giá chuyên sâu (Agent)

1. Nhận một mặt Design và 10 màu sơ bộ từ Inkmotion.
2. Ghép Design lên Mockup trơn tương ứng với từng màu để đánh giá trực quan.
3. Đánh giá mức độ phù hợp giữa Design và màu áo.
4. Loại bỏ những màu không phù hợp khỏi danh sách đề xuất.
5. Trả danh sách màu phù hợp về Inkmotion.

Agent chỉ đánh giá các màu được gửi sang. Số màu trả về có thể ít hơn 10. Mockup dùng trong bước này phục vụ phân tích, không phải Mockup chính thức.

### Bước C – Tạo Mockup chính thức (Inkmotion)

1. Nhận danh sách màu được Agent đề xuất.
2. Tự động tạo Mockup chính thức cho những màu được đề xuất.
3. Hiển thị kết quả Mockup cho User.
4. Giữ nguyên danh sách 10 màu sơ bộ, bao gồm cả những màu không được Agent đề xuất.

Những màu bị Agent loại không được tự động tạo Mockup nhưng vẫn có thể được User lựa chọn.

### Bước D – User điều chỉnh kết quả

User có thể:

- Giữ nguyên các màu được Agent đề xuất.
- Loại bỏ màu không mong muốn.
- Chọn lại màu đã bị Agent loại trong danh sách sơ bộ.
- Bổ sung màu mới từ bảng màu ngoài danh sách 10 màu sơ bộ.

Inkmotion tạo Mockup trực tiếp cho các màu được User bổ sung mà chưa có Mockup, không cần chạy lại Agent kiểm tra màu.

## 4. Sơ đồ luồng

```mermaid
flowchart TD
    A[Tạo Listing đến bước Mockup hoặc task tạo Mockup] --> B[Lấy một mặt Design và 10 màu]
    B --> D[Gửi chung một mặt Design và 10 màu sang Agent]
    D --> E[Agent ghép Mockup và đánh giá chuyên sâu]
    E --> F[Trả danh sách màu phù hợp về Inkmotion]
    F --> G[Tự động tạo Mockup cho màu được đề xuất]
    F --> H[Giữ nguyên 10 màu sơ bộ]
    G --> I[User xem và điều chỉnh]
    H --> I
    I --> J[Giữ hoặc bỏ màu đã chọn]
    I --> K[Chọn lại màu bị loại hoặc thêm màu mới]
    K --> L[Gen Mockup trực tiếp nếu chưa có]
    J --> M[Danh sách Mockup cuối cùng]
    L --> M
```

## 5. Trách nhiệm của từng thành phần

| Thành phần | Trách nhiệm |
|---|---|
| Inkmotion | Kích hoạt workflow, chọn 10 màu, gửi chung một mặt Design và 10 màu, nhận kết quả, tạo Mockup chính thức và quản lý lựa chọn của User. |
| Agent | Ghép Mockup phục vụ phân tích, đánh giá chuyên sâu và trả danh sách màu phù hợp. |
| User | Quyết định danh sách màu cuối cùng. |

## 6. Ví dụ nghiệp vụ

- Inkmotion gửi chung một mặt Design và 10 màu sang Agent.
- Agent đánh giá và đề xuất 6 màu, loại 4 màu khỏi danh sách đề xuất.
- Inkmotion tự động tạo Mockup cho 6 màu, vẫn giữ đủ 10 màu sơ bộ.
- User bỏ 1 trong 6 màu, chọn lại 2 trong 4 màu bị loại và bổ sung 1 màu mới ngoài danh sách sơ bộ.
- Inkmotion tạo Mockup trực tiếp cho 3 màu bổ sung nếu chưa có, không gọi lại Agent.
- Kết quả cuối cùng: 8 màu được chọn.

## 7. Nguyên tắc bắt buộc

- Chỉ sử dụng một mặt Design để phân tích màu.
- Inkmotion gửi chung một mặt Design và 10 màu trong một lần gửi, không qua Tool lọc màu.
- Agent chỉ đánh giá chuyên sâu trên 10 màu sơ bộ Inkmotion gửi.
- Không bổ sung bước lưu riêng cho danh sách 10 màu.
- Agent loại màu khỏi danh sách đề xuất, không xóa màu khỏi Inkmotion.
- Chỉ tự động tạo Mockup chính thức cho màu được Agent đề xuất.
- User có quyền chọn lại màu bị loại hoặc thêm màu ngoài danh sách sơ bộ.
- Không chạy lại Agent khi User điều chỉnh màu.

## 8. Tiêu chí nghiệm thu

- [ ] Workflow hoạt động tại cả hai điểm kích hoạt.
- [ ] Inkmotion gửi chung một mặt Design và 10 màu trong một lần gửi.
- [ ] Agent nhận đúng một mặt Design và danh sách 10 màu.
- [ ] Agent chỉ đánh giá các màu được gửi sang.
- [ ] Inkmotion tự động tạo Mockup cho màu được đề xuất.
- [ ] Danh sách 10 màu sơ bộ vẫn được giữ nguyên sau khi nhận kết quả.
- [ ] User có thể bỏ màu, chọn lại màu bị loại và thêm màu mới.
- [ ] Màu User bổ sung được tạo Mockup trực tiếp nếu chưa có, không gọi lại Agent.

## 9. Phạm vi chưa chốt

Tài liệu mô tả workflow nghiệp vụ, chưa quy định cách Inkmotion chọn 10 màu sơ bộ, tiêu chí chấm điểm của Agent, API contract, cấu trúc dữ liệu, cơ chế xử lý lỗi hoặc trường hợp không có đủ 10 màu khả dụng. Các nội dung này cần được xác định trong thiết kế kỹ thuật tiếp theo.

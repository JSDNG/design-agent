# Quy tắc làm việc trong Design Color Agent

Đọc `docs/00-master-plan.md`, `docs/01-architecture.md`, `docs/02-data-contracts.md`, yêu cầu gốc và file Phase được giao. Chỉ làm đúng task ID; kiểm kê repo trước khi tạo module, không ghi đè code/dữ liệu hiện có. Không dùng sub-agent nếu chưa được yêu cầu. Không triển khai phase sau, không tự chốt mục CẦN CHỐT.

Không đưa secret, URL nội bộ, PII hoặc dữ liệu ngoài team vào prompt/log. Agent chỉ gợi ý cấp 1; không sửa/xóa Design, Listing, file in, tài chính. Không push main. Không reset DB hoặc chạy migration production khi chưa được duyệt.

Viết test cho logic mới; chạy test/lint phù hợp; báo lệnh, kết quả thật, file thay đổi, blocker và quyết định. Không đánh dấu task đạt nếu chưa có bằng chứng. Cập nhật báo cáo và Master Plan sau duyệt. Build và judge tách phiên; judge không đọc code/hội thoại build. Tối đa 3 vòng mỗi mốc, chưa đạt báo Tan.

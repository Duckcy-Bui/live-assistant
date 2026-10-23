# Hội thoại giả T5.81

Tất cả tên phiên, mã marker, câu hỏi/lời đáp là fixture tự tạo từ thẻ công khai. Không phải hội thoại
chủ dự án. Git không lưu quyền0600 cho file không thực thi: test sao chép fixture vào file tạm0600
trong tests/, không chmod file nguồn hoặc đọc log thật. JSON mô phỏng format chép cục bộ T5.83; đây
chưa là bằng chứng frontend đã export/ghi marker đúng khi chạy thật. Plain text không có marker nên
mặc định UNMARKED, không tự map theo thứ tự hoặc theo chữ giống đáp án.

JSON/log dùng acceptance6 khoá đã chốt lead15:13 (kind card, auxiliary_id null), khác metadata4 khoá
của plan nháp302de3f. SHA256SUMS ghim ba nguồn giả; tests tạo thêm năm loại auxiliary (card_id=null),
log muộn/xung đột, marker lặp và quyết định nghĩa để thử ca âm. Không có text buổi G2 thật trong fixture.
Runner mới là bench/owner_content.py; nguồn/rubric/output/review của nó độc lập schema2 mốc/tiền
bench/owner_turns.py. Ghép bằng SID/turn/hash nguồn sau khi xác minh, không theo thứ tự.

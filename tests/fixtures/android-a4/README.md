# Fixture A4 — hoàn toàn giả

15 lượt dùng chữ nguồn PO công khai để kiểm chấm nghĩa; reviewer, thiết bị,
APK/config SHA, mốc âm và ledger/shop đều giả. 30 câu WER là corpus tự tạo
379 từ của dự án, không phải bản đọc của chủ dự án. GO JSON chỉ cho parser test,
không có quyền dùng API/adb/thiết bị; không chép vào app.

Các SHA liên kết rubric → mapping → review/timing và hội thoại phải đồng nhất.
Tệp trong Git không bắt buộc0600 vì không có dữ liệu cá nhân; test CLI chỉ đọc
bản sao0600 trong thư mục tạm riêng. Không đổi quyền tệp của người khác.

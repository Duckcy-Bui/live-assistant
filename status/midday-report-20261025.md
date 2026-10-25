# Báo cáo trưa 25/10 — NHÁP, chưa gửi chủ dự án

**Từ 11:30 tới trưa:** đã gộp các mục dưới đây vào main; mã đã gộp không tự cập nhật app trên A06.
- **Q8 đã mở nhãn và kiểm điểm** (`8993ec13`): B/BC/BCH đúng hướng dẫn lần lượt **9/10, 9/10, 10/10**; ca giới hạn **8/10, 10/10, 9/10**. Chưa đổi mặc định: còn lệnh sai, thiếu cách làm rõ hoặc câu cụt; mỗi cấu hình chỉ có 10 câu hướng dẫn.
- **Phân tích tốc độ L-57/T5.80** (`6d5188ca`): đã tách các khâu chậm và lỗi nội dung, làm cơ sở chọn việc cần thử tiếp.
- **T5.81 ghi lý do model kết thúc** (`72823f09`) và **chuẩn bị Q11** (`090cb308`): kiểm giả đã qua QA; chưa gọi trả tiền. Q11 so cách trả lời “đáp án trước, đủ ý, kết gọn” với bản đối chứng, 21 ca mỗi bên.
- **T6.2b** (`2c0ef568`): đã có bài đọc cáp kèm đo nhiệt 30 phút, sửa lỗi công cụ có thể bị treo. **T6.2c** (`b8cd6ffc`): đã có ghi pin/nhiệt khi rút cáp, mặc định tắt. Cả hai chưa có kết quả đo thật mới trên A06.
- **Cài đặt Android/T6.5a** (`65217555`, hướng dẫn `8faf9cd4`): chọn/lưu hồ sơ, xem trần tiền, xác nhận hai bước trước xóa key. **T6.5b** (`a80d6cb1`): đã nối hồ sơ vào cách trả lời từ phiên sau, nhưng cờ vẫn mặc định tắt; Chung giữ hành vi cũ.
- **Sửa ICU** (`b6008371`, gộp cùng T6.5a): sửa cách ghi cấu hình ghi âm trên Android; chưa có lượt WER mới để thay số cũ.

**Ba điều đã tìm ra:**
- Trong Q8, chờ phản hồi ban đầu từ dịch vụ, gồm cả kết nối/mạng, chiếm khoảng **70% thời gian trung bình tới byte âm đầu**. Chưa đủ chứng cứ nói giảm chữ/ảnh sẽ nhanh hơn bao nhiêu; đây chưa phải số đo tiếng tại loa.
- Cắt đoạn đọc ở ngưỡng 20/15 thay 25 chỉ nhanh hơn **18/118 lượt** trong mô phỏng; đa số không cải thiện. Giữ mặc định 25, báo cáo T5.82 đang chờ QA.
- VieNeu **đã được làm nóng trước khi báo sẵn sàng**, kể cả lúc tự khởi động lại. Lượt chậm của công cụ thử không đi qua bước này; T5.83 đang chờ QA, chưa kết luận phải sửa sản phẩm.

**Tiền hôm nay tới lúc soạn: 1.082,96đ / trần team 20.000đ.** Không có lượt trả tiền mới từ khi Q8 kết thúc; các việc sau đó là phân tích, kiểm trong máy và tài liệu.

**Cần chủ dự án trả lời/hẹn:**
- **Q10:** giữ hiện tại hay chọn cách câu đầu ngắn có điều kiện? Đề xuất giữ hiện tại vì lỗi nội dung còn mở.
- **Q11:** cho đo B2 so với BCH? Dự kiến **300–450đ**, trần xin duyệt **2.500đ**; sau đồng ý vẫn cần lead cấp GO riêng. Nếu thắng, B2 vẫn cần rút gọn đúng giới hạn trước khi bật sản phẩm.
- **Buổi cắm A06:** hẹn khoảng **40–50 phút** để cài APK từ main, đọc Q9 đủ 30 câu cáp, đo nhiệt và xem Cài đặt. Phần bắt buộc **0đ API**; thử hồ sơ bằng hỏi thật cần GO/trần riêng.

Nguồn để lead duyệt: `status/lead-checks.md`, bản hỏi Q10/Q11 và `status/next-phone-session-20261025.md`. Chưa gửi chủ dự án.

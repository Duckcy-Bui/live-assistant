# Dùng nhận giọng qua cáp trên A06 — bản nháp L-61

**CHƯA DÙNG ĐỂ CHẠY:** chờ sửa và review `cap-noi.sh` (khóa cổng 8771), cùng hook máy chủ `/stt` (dọn khi lỗi/dừng và xử lý lỗi mở cổng); lead báo bản sẵn sàng rồi mới làm.
Nguồn: [thiết kế chế độ cáp](../spike/android-stt-usb.md), PC `041e94b` + hook `5f0c6da`, app `228bb39`; bản A3 `2b40693` chưa có chế độ cáp.

1. Dùng đúng bản app có chế độ cáp do lead chốt; giữ điện thoại và máy tính của bạn ở gần nhau.
2. Nhờ team bật `enabled = true` trong mục `[app.usb_stt]` của `config/config.toml`; giữ cổng `8771`, chỉ nghe `127.0.0.1`.
3. Tại `~/work/live-assistant`, bật máy chủ PC: `.venv/bin/python -m server.app --config config/config.toml`, chờ sẵn sàng; nếu đã chạy thì không mở thêm bản thứ hai.
4. Cắm A06 bằng cáp, mở khóa điện thoại, bật **USB debugging (Gỡ lỗi USB)** và bấm **Allow/Cho phép** cho máy tính của bạn.
5. Từ thư mục dự án trên PC, chạy `android/tools/cap-noi.sh`; chờ báo **Đã nối cáp**. Không chép hoặc gửi mã kết nối qua chat.
6. Mở app, bấm **Bắt đầu** và xem nhãn nhận giọng: **Qua máy tính (cần cắm cáp)**. App tự chọn đường; chỉ có cáp chưa chứng minh đã nối được.
7. Nếu vẫn hiện **Trên điện thoại**, app đang dùng Google trên điện thoại, dễ sai từ kỹ thuật hơn; kiểm máy chủ/cáp hoặc báo team, không coi đây là lỗi đã được khắc phục.
8. Rút cáp → app chuyển sang **Trên điện thoại** khi Google đã sẵn sàng; câu đang nói dở có thể bị bỏ, chờ **Đang nghe** rồi hỏi lại. Chờ trợ lý nói xong một nhịp giữa các câu.
9. Ở chế độ cáp, âm thanh nhận giọng chỉ qua cáp tới Whisper trên máy tính của bạn, không lên mạng ngoài; chữ câu hỏi/hình cần thiết vẫn gửi ShopAIKey để trả lời và có tính tiền theo quỹ được duyệt.
10. Xong bấm **Dừng phiên**; giữ app/máy chủ tới khi yêu cầu đã gửi ghi tiền xong. Khi không thử nữa, tắt **USB debugging**, bật lại **Auto Blocker**; không tự thử trả tiền ngoài GO của lead.

# Dùng nhận giọng qua cáp trên A06 — bản nháp L-61

**CHƯA DÙNG — CHỜ LEAD CÀI BẢN ĐÃ QA:** main `099fdbf` đã có `cap-noi.sh` khóa 8771 (`8b9f4d0`) và hook `/stt` sửa hai P2. App cáp `la-android-a3-cap` `8cb7794` (APK debug `12ab4f2a…`, SHA đầy đủ ở [bảng bản tham chiếu](android-a3-a4.md)) chưa gộp main/chưa cài; QA bài thử `8f58b09` không thay QA APK ghép và kiểm A06.
Nguồn: [thiết kế cáp](../spike/android-stt-usb.md) trên main; `8cb7794:docs/spike/android-stt-usb-thu.md` tại nhánh app, chỉ nhận giọng.

1. Khi lead giao lượt máy, nhờ team chuẩn bị `.scratch/usb-stt.toml` trong dự án với `[app.usb_stt] enabled = true`, cổng `8771`, chỉ nghe `127.0.0.1`; không đổi cổng, giữ **`stt_hint` TẮT** theo lead 12:20.
2. Tại `~/work/live-assistant`, bật PC theo bài thử: `.venv/bin/python -m server.app --config .scratch/usb-stt.toml --brain fake --tts fake`; chờ sẵn sàng, không mở máy chủ thứ hai.
3. Cắm A06, mở khóa, bật **USB debugging (Gỡ lỗi USB)** và bấm **Allow/Cho phép** cho máy tính của bạn.
4. Từ thư mục dự án trên PC, chạy `android/tools/cap-noi.sh`; chờ **Đã nối cáp**. Không chép hoặc gửi mã kết nối qua chat.
5. **Bài thử cáp 0đ:** team nạp bộ câu theo kịch bản; chỉ mở **A2 giọng → 5. Đọc 30 câu qua cáp (Whisper trên máy tính)**. Đây là STT-only, không gọi model; **không mở phiên A3 để thử WER**.
6. Chỉ sau khi lead cho phép dùng thật, mới mở Live Assistant → **Bắt đầu** và kiểm nhãn **Qua máy tính (cần cắm cáp)**. Brain giả trên PC không chặn app Android gọi ShopAIKey.
7. App tự chọn đường: hiện **Trên điện thoại** là đang dùng Google, dễ sai từ kỹ thuật hơn. Rút cáp thì chuyển về Google khi sẵn sàng; câu dở có thể bị bỏ, chờ **Đang nghe** rồi hỏi lại.
8. Ở chế độ cáp, âm thanh nhận giọng chỉ tới Whisper trên máy tính của bạn, không lên mạng ngoài. Khi dùng A3 thật, chữ câu hỏi/hình cần thiết vẫn gửi ShopAIKey và có tính tiền theo GO/quỹ đã duyệt.
9. Dùng thật: chờ trợ lý nói xong một nhịp giữa các câu; xong bấm **Dừng phiên**, giữ app/PC để thu nốt tiền. Team dọn bài thử theo kịch bản, không tự dùng lượt thử để gọi model thêm.
10. Khi không thử nữa, tắt **USB debugging** và bật lại **Auto Blocker**; chưa có GO thì chỉ làm bài STT-only được lead giao.

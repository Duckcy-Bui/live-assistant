# Dùng nhận giọng qua cáp trên A06 — bản nháp L-61

**Tình trạng:** bài cáp đã chạy 24/10 lúc 22:35–22:41 trên `e724a924`/APK `948c76f0…`: 29/30 câu có chữ, WER **46/379 = 12,14%, CHƯA ĐẠT ≤10%**. Main `61aab39e` đã có sửa GUID/kiểm bắt tay và mã lý do bị từ chối; APK mới `3444605a…` chỉ ĐẠT nguồn/CPU/JVM, **chờ lead ghim/cài/đo lại**. Lượt cũ không kiểm chứng APK mới.
Nguồn: [thiết kế cáp](../spike/android-stt-usb.md), [kịch bản trên main](../spike/android-stt-usb-thu.md), [review ứng viên](../../bench/ANDROID-A4-CANDIDATE-REVIEW.md), [review mã lý do](../../server/voice/reviews/ANDROID-CAP-LYDO-6f08bc8.md). Dòng “chưa chạy trên máy” trong kịch bản là ghi chú lịch sử; SHA APK mới đầy đủ ở review mã lý do.

1. Khi lead giao lượt máy, nhờ team chuẩn bị `.scratch/usb-stt.toml` trong dự án với `[app.usb_stt] enabled = true`, cổng `8771`, chỉ nghe `127.0.0.1`; không đổi cổng, giữ **`stt_hint` TẮT** theo lead 12:20.
2. Tại `~/work/live-assistant`, bật PC theo bài thử: `.venv/bin/python -m server.app --config .scratch/usb-stt.toml --brain fake --tts fake`; chờ sẵn sàng, không mở máy chủ thứ hai.
3. Cắm A06, mở khóa, bật **USB debugging (Gỡ lỗi USB)** và bấm **Allow/Cho phép** cho máy tính của bạn.
4. Từ thư mục dự án trên PC, chạy `android/tools/cap-noi.sh`; chờ **Đã nối cáp**. Không chép hoặc gửi mã kết nối qua chat.
5. **Bài thử cáp 0đ:** team nạp bộ câu theo kịch bản; chỉ mở **A2 giọng → 5. Đọc 30 câu qua cáp (Whisper trên máy tính)**. Đây là STT-only, không gọi model; **không mở phiên A3 để thử WER**. Sau bài, team kéo/chấm theo kịch bản để xem mã câu/lý do bị từ chối; câu bị từ chối vẫn tính đủ vào WER. File cũ thiếu lý do giữ **chưa biết**, không đoán nguyên nhân.
6. Chỉ sau khi lead cho phép dùng thật, mới mở Live Assistant → **Bắt đầu** và kiểm nhãn **Qua máy tính (cần cắm cáp)**. Brain giả trên PC không chặn app Android gọi ShopAIKey.
7. App tự chọn đường: hiện **Trên điện thoại** là đang dùng Google, dễ sai từ kỹ thuật hơn. Rút cáp thì chuyển về Google khi sẵn sàng; câu dở có thể bị bỏ, chờ **Đang nghe** rồi hỏi lại.
8. Ở chế độ cáp, âm thanh nhận giọng chỉ tới Whisper trên máy tính của bạn, không lên mạng ngoài. Khi dùng A3 thật, chữ câu hỏi/hình cần thiết vẫn gửi ShopAIKey và có tính tiền theo GO/quỹ đã duyệt.
9. Dùng thật: chờ trợ lý nói xong một nhịp giữa các câu; xong bấm **Dừng phiên**, giữ app/PC để thu nốt tiền. Team dọn bài thử theo kịch bản, không tự dùng lượt thử để gọi model thêm.
10. Khi không thử nữa, tắt **USB debugging** và bật lại **Auto Blocker**; chưa có GO thì chỉ làm bài STT-only được lead giao.

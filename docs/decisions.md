# Quyết định của la-lead

| Mã | Ngày giờ | Quyết định | Lý do |
|---|---|---|---|
| L-01 | 22/10 19:2x | Mốc "bạn nói xong" = thời điểm của khung âm thanh có giọng cuối cùng (`speech_end_ms`, tức lúc VAD báo hết câu trừ đi cửa sổ im lặng 700 ms). Lúc VAD chốt lượt ghi riêng là `turn_final_ms`. Mọi độ trễ nghiệm thu (G2/G3) đều tính từ `speech_end_ms` | Nếu tính từ lúc VAD chốt thì độ trễ đo được thấp hơn thực tế khoảng 0,7 s |
| L-02 | 22/10 19:2x | Tầng `/ws` (FastAPI WebSocket, đọc/ghi khung nhị phân, điều phối sự kiện, kết nối lại) nằm ở `server/app/`, **la-frontend sở hữu**. Bộ điều phối lượt nói (gọi voice → brain → TTS) nằm trong `server/brain/`, **la-brain sở hữu** | la-frontend đã viết `websocket.md` và đang có thời gian. la-brain giữ phần logic hội thoại |
| L-03 | 22/10 19:2x | `frame_request` lúc `speech_start`: module voice chỉ phát sự kiện, tầng `/ws` gửi yêu cầu khung xuống trang | Giữ voice không phụ thuộc giao thức |
| L-04 | 22/10 19:2x | Các đề xuất của la-po (cỡ mẫu, độ đúng, phục hồi mạng ≤30 s, tạm dừng ≤0,5 s) được đưa vào bản thiết kế GĐ1 để **chủ dự án duyệt**, chưa coi là đã chốt | Đây là ngưỡng nghiệm thu, thuộc quyền duyệt của chủ dự án |
| L-05 | 22/10 19:3x | Giọng mặc định: `gpt-4o-mini-tts` coral, định dạng pcm. Chủ dự án nói "giọng nào cũng được". Gemini TTS để làm lựa chọn trong config | Rẻ nhất (~1.150đ/giờ), ra tiếng nhanh nhất (1,25–1,5 s), Whisper nghe lại đúng (WER 0,1) |
| L-06 | 22/10 19:3x | Việc cần chủ dự án (thử chia sẻ màn hình thật qua hộp thoại GNOME, giọng thật để đo WER) gộp vào buổi nghiệm thu GĐ2. Đo tiếng vọng do la-voice làm với loa và micro trong máy | Hộp thoại portal của GNOME bắt buộc có người bấm. Giọng thật thì không giả được |

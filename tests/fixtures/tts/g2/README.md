# Bộ 30 câu WER GĐ2 đọc bằng TTS (không phải giọng thật)

- Đọc bằng `gpt-4o-mini-tts` coral (giọng mặc định, L-05), dạng pcm 24 kHz, lưu thành mp3 64 kbit/s.
- Văn bản đã đọc nằm trong `texts.tsv`, chép từ `docs/spec/g2-wer-script.tsv` bản a7a4e61.
- Chỉ dùng để chạy thử `server/voice/wer_session.py`. Kết quả từ bộ này phải ghi `--speaker tts`, tách riêng với giọng thật của chủ dự án (theo `docs/spec/g2-owner-session.md` mục 3).

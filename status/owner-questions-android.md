# Câu hỏi Android cho chủ dự án (gom 23/10 23:4x, hỏi sáng 24/10)

Nguồn: docs/spike/android-stt-options.md (la-voice 41de5be), docs/spike/android-a2-voice.md (9115775), android-a2-screen.md (da7da35).

Số đo trên A06, cùng 27 câu tổng hợp, cùng wer.py: Google trên máy WER tạm **0,344** (chấm trên kết quả tạm); Whisper large-v3-turbo máy tính **0,150** (không prompt) / **0,117** (có prompt). Lỗi chủ yếu từ kỹ thuật tiếng Anh. Chốt câu p50 1,6 s.

1. **Nhận dạng mặc định cho A3:** dùng Google trên máy (0đ, âm không rời máy, kém từ kỹ thuật)? Đề xuất: **có**, kèm thử EXTRA_BIASING_STRINGS (0đ).
2. **Chế độ phụ Whisper qua cáp USB** (`adb reverse`, máy tính vẫn chỉ nghe 127.0.0.1): cần cho app quyền INTERNET (chỉ nối localhost) và dùng gỡ lỗi USB thường xuyên. Muốn có không?
3. **STT qua ShopAIKey:** giữ "không dùng"? (bảng giá 22/10: whisper ≈488đ/lượt ≈14.600đ/giờ ở 30 lượt, vượt trần 7.000đ/giờ; âm rời máy.) Đề xuất: **không dùng**.

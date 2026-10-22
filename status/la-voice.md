# Trạng thái la-voice

- 2026-10-22 18:35 bắt đầu T1.1 (faster-whisper/VAD/tiếng vọng) và T1.2 (thử TTS tiếng Việt)
- 2026-10-22 18:51 xong T1.2 (33 file TTS ở tests/fixtures/tts/, ~460đ) và phần Whisper + VAD của T1.1; báo cáo docs/spike/voice.md, commit be29da8 nhánh la-voice
- 2026-10-22 18:51 bị chặn một phần T1.1: đo tiếng vọng loa/tai nghe BT cần chủ dự án có mặt + kết nối tai nghe BT; script sẵn server/voice/spike/echo_probe.py. Chờ chủ dự án nghe và chọn giọng
- 2026-10-22 18:52 bắt đầu T2.1: docs/contracts/voice.md (nhánh la-voice)
- 2026-10-22 18:55 xong nháp T2.1: docs/contracts/voice.md, commit fe321df nhánh la-voice, chờ la-lead review
- 2026-10-22 18:56 bắt đầu cài lõi voice (StreamingVad, Stt + chặn ảo giác, TtsEngine fake/openai) + unit test; theo dõi websocket.md của la-frontend
- 2026-10-22 18:57 đối chiếu websocket.md (la-frontend df90354) với voice.md. Chỗ lệch, đã sửa voice.md theo websocket.md (commit e759ce7):
  (1) kind TTS: voice.md ghi 0x02, websocket.md ghi 0x81 (0x02 là FRAME_IN). Theo websocket.md.
  (2) header binary: voice.md 1 byte, websocket.md 16 byte chung + <IHH turn/seg/rate. Theo websocket.md.
  (3) tên message: tts.stop/tts.playing/tts.played/tts.stopped đổi thành tts_stop(+reason)/tts_state start|end|stopped; thêm tts_start/tts_end, interrupt.
  (4) state: listening/paused đổi thành user_speaking; tạm dừng nghe chuyển qua controls.listen.
  (5) mốc giờ: monotonic + client_delay_ms đổi thành t_ms Unix theo websocket.md.
  Còn mở, cần la-lead chốt:
  (a) assistant_done.timing.speech_end_ms phải là lúc thật sự nói xong (= lúc VAD báo − 700 ms); nếu không, độ trễ đo được thấp hơn thật ~0,7 s.
  (b) Ai viết /ws và quản lý phiên phía máy chủ (websocket.md §10.1).
  (c) frame_request lúc speech_start: websocket.md giao cho la-voice; đề xuất voice chỉ phát sự kiện user.speech_start, còn tầng /ws gửi frame_request.
- 2026-10-22 19:00 đo tiếng vọng loa theo L-06: KHÔNG ĐẠT. Micro tích hợp bão hoà (Capture 100% +30 dB, Internal Mic Boost +10 dB; nền −3,9 dBFS, 19% mẫu chạm trần). Whisper nghe lại giọng trợ lý (WER 0,21). Đề xuất half_duplex=true khi dùng loa; xin phép hạ Capture về ~50% rồi đo lại. BT chưa đo (chưa kết nối). Chi tiết ở docs/spike/voice.md mục 4
- 2026-10-22 19:01 L-09 trước khi tạm hạ mức thu: Capture = Front Left: Capture 63 [100%] [30.00dB] [on];Front Right: Capture 63 [100%] [30.00dB] [on]; Internal Mic Boost = Front Left: 1 [33%] [10.00dB];Front Right: 1 [33%] [10.00dB]; Lệnh trả về: amixer -c 1 sset Capture 63 (giá trị thô, tức 100%, +30 dB, on)
- 2026-10-22 19:02 L-09 đã đo lại ở Capture 50% (thô 32, +6,75 dB), rồi trả về bằng trap: amixer -c 1 -q sset Capture 63. Kiểm tra sau khi trả: Front Left/Right Capture 63 [100%] [30.00dB] [on]; Internal Mic Boost không đổi (1, +10 dB). Kết quả ở 50%: nền −27,6 dBFS, 0% chạm trần; Whisper vẫn nghe lại câu trợ lý (WER 0,21); VAD vẫn báo nhầm vì có tiếng Firefox đang phát ra loa
- 2026-10-22 19:06 xong đợt 1 lõi voice (commit 24007f3): StreamingVad, Stt + chặn ảo giác (thêm low_confidence, bắt từ lặp, chỉ nhiệt độ 0: chậm nhất 630 ms), TtsEngine fake/openai/fallback; 42/42 test pass (40 không cần GPU). Tiếp: gemini engine, splitter/speaker, session
- 2026-10-22 19:06 bắt đầu chế độ WER cục bộ cho buổi nghiệm thu GĐ2
- 2026-10-22 19:12 xong chế độ WER cục bộ (50948a2, f3b7584): python -m server.voice.wer_session; 50/50 test pass; chạy thử 30 câu bằng TTS coral: WER 6,6% (Code 3,0 · NestWidget 18,6 · Tài liệu 2,2 · Chung 1,1), STT ≤667 ms/câu; tốn ~160đ TTS. Cảnh báo: Capture đang 100% làm micro bão hoà, cần chốt mức thu trước khi chủ dự án đọc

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

# Trạng thái la-frontend

- 2026-10-22 18:36:24 +0700 — bắt đầu T1.4 (prototype trang Firefox: getDisplayMedia, khung hình khi màn hình đổi, micro PCM 16 kHz, phục vụ tĩnh 127.0.0.1)
- 2026-10-22 18:47:26 +0700 — T1.4 xong phần agent, chuyển review. Commit 032c8f6 trên la-frontend. Bằng chứng: 12/12 unit test, smoke Firefox 153 headless nguồn giả 10/10 đạt. Báo cáo + hướng dẫn mở thử: docs/spike/frontend.md. Còn chờ chủ dự án mở thử với cửa sổ/micro thật (con trỏ trên Wayland, tab nền, số khung/phút thật).
- 2026-10-22 18:52:58 +0700 — bắt đầu T2.3 (giao thức WebSocket, docs/contracts/websocket.md trên nhánh la-frontend, theo yêu cầu la-lead)
- 2026-10-22 18:56:29 +0700 — T2.3 xong bản nháp, chuyển review. docs/contracts/websocket.md, commit df90354 nhánh la-frontend. Layout nhị phân đã kiểm chéo JS DataView ↔ Python struct (3 loại gói khớp). 3 câu hỏi mở cho la-lead ở mục 10.
- 2026-10-22 18:58:27 +0700 — bắt đầu T2.7 (khung server/app/: /ws FastAPI, fake voice + fake brain, test) theo L-02/L-03
- 2026-10-22 19:08:27 +0700 — T2.7 xong phần khung với voice/brain giả (commit 8701535 nhánh la-frontend): /ws FastAPI 127.0.0.1, Origin 4003, hello/welcome, kết nối lại + giữ phiên 10 phút, thay kết nối 4001, im lặng 4008, frame_request lúc speech_start (L-03), tts_stop khi nói chen. 35/35 pytest (chạy 3 lần ổn định). Chờ: la-voice xác nhận 4 điểm và la-brain xác nhận BrainLike (server/app/README.md) để nối module thật.
- 2026-10-22 19:12:11 +0700 — bắt đầu sửa theo L-10 (ID hồ sơ, tách interrupt/session_stop) ở websocket.md, server/app, web/
- 2026-10-22 19:27:58 +0700 — bắt đầu T4.3 (server/app nối module thật, đồng bộ đồng hồ, playback_start_ms/outputLatency, chi phí UI). Đã merge main (74371dc).
- 2026-10-22 19:31:04 +0700 — giao diện /ws mong muốn cho la-voice (server/voice/bridge.py: make_voice(hooks, cfg, tts_engine) → feed_mic(pcm, t_ms đồng hồ máy chủ), set_listening, on_client(tts_state/interrupt), close; voice không gửi user_text, /ws map transcript_preview/utterance/rejected → user_text) và la-brain (on_client nhận thêm controls; ctx.latest_frame/request_frame/turn_timing) ghi ở docs/contracts/websocket.md mục 11 (nhánh la-frontend, sắp commit).

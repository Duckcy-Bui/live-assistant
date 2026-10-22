# Bàn giao la-frontend

Cập nhật: 2026-10-22 19:08:27 +0700

## Đang làm
T2.7: tầng `/ws` phía máy chủ ở `server/app/` (L-02, L-03). Nhánh `la-frontend`, commit `8701535`.
- Xong: khung chạy được với voice và brain giả. Gồm `protocol.py` (codec), `ws.py` (Hub: Origin, hello/welcome, vòng nhận, 4001/4003/4008, giữ phiên 10 phút), `session.py` (AppSession: controls, khung trong RAM, next_turn, frame_request), `fakes.py`, `__main__.py`. Có 35 test pytest dùng server uvicorn thật và client websockets.
- `docs/contracts/websocket.md` đã chỉnh cho khớp code: bỏ frame_request sau welcome, thêm notice `server_error`, nói rõ thứ tự message giữa voice và brain không cố định, `turn` dùng chung một bộ đếm.
- `server/app/README.md` mô tả giao diện đề xuất. Cần la-voice xác nhận 4 điểm (`next_turn`, VoiceSession sống theo phiên, `AudioOut`, trường của `user.utterance`). Cần la-brain xác nhận `BrainLike` cùng các hàm `ctx`.

## Bước tiếp theo
1. Khi contract brain có: viết adapter `voice_factory`/`brain_factory` thật trong `server/app/` (thêm cờ `--fake` / mặc định thật), test tích hợp với fake engine của voice.
2. `web/protocol.js` (codec JS, test chéo với `server/app/protocol.py`), nối trang vào `/ws`: gửi AUDIO_IN/FRAME_IN, phát TTS_OUT (AudioBuffer 24 kHz, đệm ≥100 ms), `tts_state`, kết nối lại với backoff, ô chữ, đèn trạng thái.
3. Smoke Firefox headless: trang (nguồn giả) ↔ `python -m server.app` (giả) đủ một lượt nói và một lần nói chen.

## Lệnh test
```bash
cd /home/duckcy/work/live-assistant/.worktrees/la-frontend
.venv/bin/pip install -r server/app/requirements.txt         # nếu chưa có .venv
.venv/bin/python -m pytest server/app/tests -q                # 35 test, ~10 s
.venv/bin/python -m server.app --port 8770                    # chạy thử (voice/brain giả), http://127.0.0.1:8770/
node --test web/tests/*.test.mjs                              # 12 unit test của trang
node web/tests/smoke-firefox.mjs                              # Firefox headless, nguồn giả (T1.4)
```
Không test nào gọi API thật hay dùng màn hình/micro thật.

## Đã xong trước đó
- T1.4 (`032c8f6`): prototype trang + `docs/spike/frontend.md`. Phần thử màn hình thật gộp vào nghiệm thu GĐ2 (L-06).
- T2.3 (`df90354`, đã chỉnh trong `8701535`): `docs/contracts/websocket.md`.

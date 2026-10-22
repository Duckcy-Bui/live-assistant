# server/app: tầng /ws (la-frontend sở hữu, quyết định L-02)

Máy chủ FastAPI chỉ nghe ở `127.0.0.1`. Nó phục vụ trang `web/` và endpoint `/ws` theo `docs/contracts/websocket.md`.
Giao diện với voice và brain nằm ở mục 11 của file đó.

## Chạy cho chủ dự án (T4.8)
```bash
bin/live-assistant            # khởi động máy chủ, chờ GET /ready, kiểm CSP, mở Firefox thường tới http://127.0.0.1:8770/
bin/live-assistant --fake     # thử không tốn tiền, không cần GPU
```
- Máy chủ chạy tới khi bấm Ctrl+C trong terminal đó. Log ghi ở `data/logs/server-YYYY-MM-DD.log` (đã gitignore, không có key).
- Đã có máy chủ sẵn sàng ở cổng đó thì script chỉ mở trình duyệt. Cổng bị chương trình khác chiếm thì script dừng.
- `/ready` trả 200 khi voice đã nạp và làm nóng (kể cả `degraded`). Mỗi phản hồi HTTP có CSP `default-src 'none'; script-src 'self'; connect-src 'self' ws://127.0.0.1:{port}…`: trang không tải gì từ bên ngoài.

## Chạy (L-24)
```bash
cd ~/work/live-assistant          # hoặc worktree la-frontend
.venv/bin/pip install -r server/app/requirements.txt                     # lần đầu
.venv/bin/python -m server.app --config config/config.toml               # module thật (mặc định)
.venv/bin/python -m server.app --config config/config.toml --fake        # voice + brain giả: không API, không GPU
.venv/bin/python -m server.app --config config/config.toml --brain fake --tts fake   # Whisper/VAD thật, còn lại giả
```
Mở `http://127.0.0.1:8770/` trong Firefox.
- `[app]`: `host` (chỉ được là `127.0.0.1`), `port` (8770), `idle_timeout_s`, `session_ttl_s`.
- `[voice]` và `[tts]`: đọc bằng `VoiceConfig.from_toml`, gồm cả `end_of_turn_silence_ms` (L-17) và `half_duplex` (nếu `true` thì trang không hứa "bạn có thể nói chen").
- `[app].privacy_llm`, `[app].privacy_tts`: tên nơi nhận dữ liệu hiện ở màn hình đầu (ui-copy mục 1). Không ghi thì máy chủ tự suy ra từ cấu hình.
- Voice thật cần venv có `faster-whisper` cùng thư viện CUDA (`nvidia-cublas-cu12`, `nvidia-cudnn-cu12`). Thiếu thì máy chủ báo lỗi rõ ràng và gợi ý dùng `--voice fake`.
- Brain thật: `RuntimeFactory.load(config)` của la-brain, chạy một lần lúc khởi động (nạp config + bảng giá công khai, không dùng key). Lỗi cấu hình hay không tải được bảng giá thì máy chủ dừng, báo rõ lý do, không mở phiên trả tiền.

## Test
```bash
.venv/bin/python -m pytest server/app/tests -q     # 48 test, ~20 s: server uvicorn thật + client websockets
node --test web/tests/*.test.mjs                   # 19 unit test JS (codec khớp Python, đồng hồ, backoff, khung, resampler)
node web/tests/smoke-ws-firefox.mjs                # Firefox 153 headless ↔ /ws ↔ voice/brain giả, 36 kiểm tra (gồm câu chữ ui-copy), ~45 s
node web/tests/smoke-firefox.mjs                   # prototype T1.4 (không /ws), 10 kiểm tra
```
`server/app/tests/test_voice_that.py` chạy **voice thật qua `server/voice/bridge.py`**: VAD Silero thật trên fixture giọng TTS, STT theo kịch bản, TTS giả, không cần GPU. Test tự bỏ qua nếu thiếu `faster-whisper` hoặc `ffmpeg`. Không test nào gọi API thật, dùng màn hình/micro thật hay phát ra loa.

## Các file
| File | Việc |
|---|---|
| `protocol.py` | Mã hoá và giải mã frame binary (`<BBHId`, `<HHHBBI`, `<IHH`), giới hạn, mã đóng kết nối |
| `ws.py` | `create_app()`, `Hub`: kiểm `Origin`, bắt tay `hello`/`welcome`, vòng nhận, 4001/4003/4008, giữ phiên 10 phút, ping/pong có `server_rx_ms`/`server_tx_ms` |
| `session.py` | `AppSession`: `controls`, phiên (L-10), `ClockSync` (quy giờ trang về giờ máy chủ, L-14), `Frame` (epoch, `last_confirmed_mono`, L-13), `turn_timing`, `frame_request`; `Conn` có một hàng đợi gửi, ghi mốc `tts_first_byte_ms` |
| `wiring.py` | Chọn voice/brain thật hay giả |
| `fakes.py` | `FakeVoice` (cư xử như bridge: VAD theo năng lượng, cửa sổ chốt lượt L-17, `turn_commit`, TTS sóng sin 24 kHz), `FakeBrain` |
| `__main__.py` | `python -m server.app` (L-24) |

## Mốc thời gian (L-14, đồng hồ máy chủ)
- Mọi `t_ms` từ trang (AUDIO_IN, FRAME_IN, `tts_state`) được quy về giờ máy chủ bằng offset đo qua ping trước khi chuyển cho voice/brain.
- `ctx.turn_timing(turn)` trả về: `speech_end_ms`, `turn_final_ms` (từ `user.utterance`), `tts_first_byte_ms` (lúc ghi gói TTS_OUT đầu xuống socket), `playback_start_ms` (`tts_state start` seg 0), `output_latency_ms`, `client_stopped_ms`.
- Số đo khi chạy test với voice giả: nói chen thì tầng /ws gửi `tts_stop` sau 2–5 ms (chưa tính thời gian VAD). Qua bridge với VAD thật và TTS giả: `playback_start − turn_final` khoảng 290 ms.

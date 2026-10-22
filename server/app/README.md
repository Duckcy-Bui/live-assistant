# server/app: tầng /ws (la-frontend sở hữu, quyết định L-02)

Máy chủ FastAPI chỉ nghe ở `127.0.0.1`. Nó phục vụ trang `web/` và endpoint `/ws` theo `docs/contracts/websocket.md`.
Hiện voice và brain là **bản giả** (`fakes.py`): không gọi mạng, không tốn tiền. Nối module thật khi contract voice/brain được duyệt.

## Chạy và test
```bash
cd ~/work/live-assistant/.worktrees/la-frontend
python3 -m venv .venv && .venv/bin/pip install -r server/app/requirements.txt   # lần đầu
.venv/bin/python -m server.app --port 8770          # mở http://127.0.0.1:8770/
.venv/bin/python -m pytest server/app/tests -q      # 35 test, ~10 s, server thật + client websockets
```

## Các file
| File | Việc |
|---|---|
| `protocol.py` | Mã hoá và giải mã frame binary (`<BBHId`, `<HHHBBI`, `<IHH`), giới hạn, mã đóng kết nối. Chỉ có hàm thuần |
| `ws.py` | `create_app()`, `Hub`: kiểm `Origin`, bắt tay `hello`/`welcome`, vòng nhận, đóng khi im lặng 15 s, kết nối mới thay kết nối cũ (4001), giữ phiên 10 phút, gom `notice` |
| `session.py` | `AppSession`: `controls`, khung mới nhất (chỉ trong RAM), bộ đếm `turn`, `frame_request`; `Conn`: một hàng đợi gửi và một task ghi duy nhất để giữ thứ tự |
| `fakes.py` | `FakeVoice` (VAD theo năng lượng, TTS sóng sin 24 kHz đúng nhịp), `FakeBrain` (trả lời cố định, nói chen, lịch sử, chi phí 0đ) |
| `__main__.py` | Chạy uvicorn ở `127.0.0.1`. Không có tuỳ chọn đổi host |

## Luồng
```
trang ──AUDIO_IN──▶ Hub ──▶ AppSession.on_audio ──▶ voice.feed_mic
trang ──FRAME_IN──▶ Hub ──▶ AppSession.on_frame (giữ 1 khung mới nhất nếu vision=on)
trang ──JSON──────▶ Hub: ping/controls tự xử lý; tts_state ▶ voice; interrupt ▶ voice + brain;
                         text_in/profile_set ▶ brain; frame_unavailable ▶ AppSession
voice.emit(ev) ──▶ AppSession: nếu user.speech_start thì gửi frame_request (L-03) ──▶ brain.on_voice_event
voice.send_control / brain ctx.send ──▶ Conn (JSON)      voice.send_audio ──▶ Conn (TTS_OUT)
```
Mất kết nối thì:
- xoá khung đang giữ;
- gọi `voice.set_listening(False)`;
- gọi `brain.on_disconnect()` để huỷ lượt đang chạy.

Phiên (gồm voice, brain, lịch sử) sống thêm `session_ttl_s` (600 s) để kết nối lại.

## Giao diện đề xuất cho module thật

### Cho la-voice (khớp `docs/contracts/voice.md`, thêm 4 điểm)
`VoiceHooks` = `emit`, `send_audio`, `send_control` (đúng như voice.md), thêm **`next_turn()`**. Bản thật nối bằng:
```python
voice_factory = lambda h: VoiceSession(cfg, h.emit, h.send_audio, h.send_control, next_turn=h.next_turn)
```
Bốn điểm cần la-voice xác nhận:
1. **Số lượt:** voice lấy `turn` bằng `next_turn()` lúc `speech_start`. Brain cũng dùng bộ đếm này cho `text_in`, nên hai nguồn không trùng số.
2. **Vòng đời:** một `VoiceSession` sống theo **phiên**, không theo kết nối. Khi mất kết nối, tầng /ws gọi `set_listening(False)`. Khi kết nối lại, nó gọi `set_listening(listen == "on")`.
3. **`AudioOut`:** có `turn` (hoặc `turn_id`), `seg`, `rate`, `pcm` (bytes s16le).
4. **`user.speech_start` / `user.utterance`:** là dict, hoặc object có thuộc tính `type`. `user.utterance` mang `turn`, `text`, `speech_end_ms` (giờ Unix, ms, theo L-01) và `stt_done_ms`.

### Cho la-brain (`BrainLike` trong `session.py`)
```python
brain_factory = lambda ctx, voice: BrainSession(ctx, voice, cfg)   # một brain cho mỗi AppSession

class BrainSession:
    def welcome_info(self) -> dict            # {"profile": {...}, "profiles": [...]} cho welcome
    def resume_messages(self) -> list[dict]   # [history, cost] gửi sau welcome khi resumed
    async def on_voice_event(self, ev)        # user.speech_start (huỷ LLM), user.utterance (bắt đầu lượt), voice.cost, …
    async def on_client(self, msg: dict)      # text_in, profile_set, interrupt
    async def on_disconnect(self)             # huỷ lượt đang chạy, lưu interrupted
    async def close(self)
```
`ctx` (`AppSession`) cho brain dùng:
| Hàm | Dùng để |
|---|---|
| `await ctx.send(msg)` | Gửi `assistant_text`, `assistant_done`, `cost`, `profile`, `notice`. Đang mất kết nối thì message bị bỏ |
| `ctx.latest_frame()` | Lấy `Frame` (jpeg, width, height, t_ms, reason) hoặc `None`. Trả `None` khi tạm dừng nhìn hoặc vừa mất kết nối |
| `await ctx.request_frame(reason, timeout)` | Xin khung mới và chờ (vd `observe` ở GĐ3). Trả `None` khi không có |
| `await ctx.set_controls(vision=…, listen=…, by="voice")` | Câu lệnh "tạm dừng nhìn". Tầng /ws tự gửi `controls` xuống trang |
| `ctx.next_turn()` | Lấy số lượt cho `text_in` |

## Số đo (test, voice/brain giả)
- Nói chen: từ lúc gửi xong 400 ms tiếng đến lúc nhận `tts_stop` mất **3–5 ms** trên localhost. Con số này chưa tính thời gian VAD cần để nhận ra tiếng (bản giả 300 ms; bản thật ~200–300 ms theo voice.md).
- Sau `tts_stop`, không còn gói TTS_OUT nào của lượt cũ (có test kiểm).

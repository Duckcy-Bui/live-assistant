# Bàn giao la-voice

Cập nhật: 2026-10-22 19:15

## Đang làm
Cài lõi module voice theo `docs/contracts/voice.md`. Nhánh `la-voice`, worktree `.worktrees/la-voice`, commit mới nhất 24007f3.

## Xong
- T1.1, T1.2 (review): báo cáo `docs/spike/voice.md`, 33 file TTS ở `tests/fixtures/tts/`.
- Tiếng vọng (L-06, L-09): đường thô không đạt.
  - Micro bão hoà ở Capture 100%. Ở 50% hết bão hoà, nhưng Whisper vẫn nghe lại được giọng trợ lý.
  - `half_duplex = true` mặc định khi dùng loa.
  - Mức thu đã trả về `Capture 63`. Đề xuất lâu dài ~50%, chờ chủ dự án quyết.
  - Chi tiết ở mục 4 báo cáo, kèm bài đo AEC của Firefox cho E2E GĐ2.
- T2.1: `docs/contracts/voice.md`, đã khớp `websocket.md` (0x81 TTS_OUT, `tts_stop`/`tts_state`).
- Lõi voice (`server/voice/`):
  - `config.py`: VoiceConfig/VadConfig/SttConfig/TtsConfig, `from_dict` đọc mục `[voice]`.
  - `vad.py`: StreamingVad, Silero ONNX. Có `speech_start`/`pause`/`resume`/`end`; `pause`/`end` kèm audio.
  - `stt.py`: `Stt` (faster-whisper, model dùng chung, chạy trong thread riêng) và `judge()` chặn ảo giác. Thư viện CUDA nạp bằng ctypes, không cần LD_LIBRARY_PATH.
  - `tts/`: Protocol `TtsEngine`, `FakeTts`, `OpenAiTts` (pcm, chờ byte đầu tối đa `timeout_s`), `FallbackTts`, `make_engine()` + `register()`. Mặc định gpt-4o-mini-tts coral (L-05), dự phòng tts-1 alloy.
  - `tests/`: 42 test (2 test cần GPU). Không gọi API thật; engine openai test bằng `httpx.MockTransport`.

## Bước tiếp theo
1. `tts/gemini.py` (streamGenerateContent SSE, cách gọi đã có trong `spike/tts_probe.py`), có test mock.
2. `textnorm.py` và `SentenceSplitter`, rồi `speaker.py` (SpeechStream: feed/end/cancel, `max_inflight`, gói ~100 ms, `spoken_text` theo `tts_state`).
3. `session.py` (VoiceSession: state, nói chen, `half_duplex`), `trace.py` (mốc theo L-01: `speech_end_ms`, `turn_final_ms`).

## Lệnh test
- `.venv/bin/python -m pytest server/voice/tests -q -p no:cacheprovider` (tất cả, khoảng 10 s, cần GPU)
- `.venv/bin/python -m pytest server/voice/tests -q -p no:cacheprovider -m "not gpu"` (không cần GPU, khoảng 1 s)

## Lưu ý
- Tỷ giá shop: 3.250đ = $1 credit. Xem số đã tiêu: GET `/v1/dashboard/billing/usage` (total_usage tính bằng cent).
- `data/` trong .gitignore chặn mọi thư mục tên `data`.
- PyAV 19 không hợp với `faster_whisper.decode_audio`. Giải mã bằng ffmpeg.
- `no_speech_prob` của large-v3-turbo gần như luôn bằng 0, nên chặn ảo giác dựa vào `avg_logprob`, `compression_ratio`, từ lặp và danh sách câu bịa quen thuộc.
- `read_shop_key()` trong `tts/base.py` là tạm. Khi brain có hàm đọc key dùng chung thì đổi sang hàm đó.

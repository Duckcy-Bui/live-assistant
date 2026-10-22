# Bàn giao la-voice

Cập nhật: 2026-10-22 19:49

## Đang làm
Cài lõi module voice theo `docs/contracts/voice.md`. Nhánh `la-voice`, worktree `.worktrees/la-voice`, commit mới nhất 5a175b5 (đã merge main).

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
  - `tests/`: 110 test (3 test cần GPU). Không gọi API thật; engine openai test bằng `httpx.MockTransport`.

## Chế độ WER cục bộ (xong, cho nghiệm thu GĐ2)
- `server/voice/wer.py`: chấm điểm theo `g2-owner-session.md` mục 3 (NFC, viết thường, bỏ dấu câu; WER tổng = tổng lỗi / tổng từ; kết quả theo hồ sơ; từ kỹ thuật nghe sai lấy theo `initial_prompt`).
- `server/voice/wer_session.py`: micro (pw-record) hoặc file → VAD (im lặng 1000 ms) → Whisper. Phím r/s/q. Kết quả JSON ở `data/wer/` của cây chính. Không lưu âm thanh, trừ khi bật `--save-audio DIR`.
- Chạy thử: `tests/fixtures/tts/g2/` (30 câu, TTS coral). Kết quả ở `docs/spike/voice-bench/g2-wer-tts-coral.json`: WER 6,6%.
- Buổi thật: `cd ~/work/live-assistant/.worktrees/la-voice && .venv/bin/python -m server.voice.wer_session --speaker owner`. Phải chạy trong terminal có người ngồi, vì cần đọc phím.

## Xong thêm
- `textnorm.py` (`for_tts`, `SentenceSplitter`), `speaker.py` (SpeechStream, BudgetGate, chuỗi dự phòng mỗi tầng một `tts_request_id`, hủy, `spoken_text` theo ack).
- `tts/gemini.py` và `tts/piper.py`. Chuỗi L-12: gpt-4o-mini-tts → Gemini → Piper `vi_VN-vais1000-medium` (`~/.cache/piper`).
- Contract: yêu cầu của brain (mốc L-01, `profile_epoch`, partial/resume, `voice.cost` có `tts_request_id`), tên mốc L-14.

- `session.py` (23d4dad): VoiceSession ghép VAD → STT sớm ở 450 ms (dùng lại khi chốt nếu không nói tiếp) → sự kiện `user.*`; `speak()` → SpeechStream; nói chen; `half_duplex`; tạm dừng nghe; prompt theo `profile_epoch`; quy mốc `speech_end_ms` theo `t_ms` của gói. Thêm event `user.transcript_preview` (chỉ để hiện chữ tạm trên trang).
- Mốc L-14: nằm trong `user.utterance` và `SpeechResult.timing`. Chưa viết JSONL trace riêng (brain/qa ghi).

## Xong sau 23d4dad
- `bridge.py` (319757f): VoiceLike cho server/app; `make_voice_factory`, `next_turn`, gửi `user_text`/`turn_pending`, `set_budget`, `commit`. Có test tích hợp với server/app thật.
- L-17/L-22 (c9a3295, contract mục 10):
  - cửa sổ 5 s, `turn_pending`;
  - gửi ngay bằng `turn_commit`, hoặc "xong"/"hết" đứng riêng ở cuối câu;
  - partial chỉ khi ngừng ≥700 ms và chữ đổi, tối đa 4 bản/lượt;
  - `speak(turn, prefetch, budget)` và `promote()`.
- GĐ3 (7ba5cb7): cờ full-duplex, trace xác suất VAD, `duplex_sweep`, engine `fixture`, `cue_prompter`. Kế hoạch đo ở `docs/spike/full-duplex-plan.md`.

## Đang làm (GĐ2: khởi động, health, chạy lâu)
- `health.py` (b2ac9dd): `warmup(cfg)` nạp và làm nóng Whisper, Silero, Piper; `health()` trả ready/degraded/error. `bridge.preload` / `bridge.voice_health`. Số đo ở `docs/spike/voice.md` mục 6.
- L-24: `VoiceConfig.from_toml` / `load_voice_config` đọc `[voice]` + `[tts]` (`[[tts.chain]]`). File mẫu: `server/voice/config.example.toml`. Đã gửi la-brain.
- `spike/soak.py`: đang chạy 30 phút (Whisper thật, TTS/brain giả), kết quả ghi `docs/spike/voice-bench/soak-30m.json`. Xong thì ghi số vào voice.md mục 7.

## Bước tiếp theo
1. Ghi kết quả soak (VRAM, RSS, task) vào voice.md mục 7, báo la-lead.
2. Chờ la-frontend nối bridge, rồi chạy thử end-to-end.
3. Đo GĐ3 full-duplex trong buổi nghiệm thu GĐ3 (L-lead).

## Lệnh test
- `.venv/bin/python -m pytest server/voice/tests -q -p no:cacheprovider` (tất cả, khoảng 10 s, cần GPU)
- `.venv/bin/python -m pytest server/voice/tests -q -p no:cacheprovider -m "not gpu"` (không cần GPU, khoảng 1 s)

## Lưu ý
- Tỷ giá shop: 3.250đ = $1 credit. Xem số đã tiêu: GET `/v1/dashboard/billing/usage` (total_usage tính bằng cent).
- `data/` trong .gitignore chặn mọi thư mục tên `data`.
- PyAV 19 không hợp với `faster_whisper.decode_audio`. Giải mã bằng ffmpeg.
- `no_speech_prob` của large-v3-turbo gần như luôn bằng 0, nên chặn ảo giác dựa vào `avg_logprob`, `compression_ratio`, từ lặp và danh sách câu bịa quen thuộc.
- `read_shop_key()` trong `tts/base.py` là tạm. Khi brain có hàm đọc key dùng chung thì đổi sang hàm đó.

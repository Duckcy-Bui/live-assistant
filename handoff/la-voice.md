# Bàn giao la-voice

Cập nhật: 2026-10-22 23:19

## Đang làm: T4.40 (L-37) engine vieneu_local
Nhánh `la-voice`, worktree `.worktrees/la-voice`. Commit mới nhất 644ddaf.
- Xong, có test offline:
  - `server/voice/vieneu_worker.py`: worker chạy bằng `~/.cache/la-voice-ttsr/venv-vieneu/bin/python`, Unix socket 0600, khung M/A/E/X, PCM 24 kHz, `--fake` cho test.
  - `server/voice/tts/vieneu_local.py`: supervisor (HF_HUB_OFFLINE=1, tự dậy sau 1/5/30 s, thiếu python thì failed) và engine (chưa ready thì `TtsError unavailable` ngay, 0đ).
  - Chuỗi mặc định và `config/config.toml`: vieneu_local (Ngọc Huyền) → openai coral → Piper, mốc `[1.0, 2.8]` / `[1.0, 5.0]`.
  - `health.py`: warmup khởi động worker, `health()['vieneu']`; `check_tts_chain` trả cảnh báo.
  - Test: `server/voice/tests/test_vieneu_local.py` (10 test). Voice 183 pass, app 86, tests/ 393 (bỏ test_live_selftest vì .venv thiếu PIL).
- Việc người khác: `server/brain/test_config.py:30` còn kỳ vọng `chain[0].voice == 'coral'` (của la-brain); đã báo la-lead.
- Bước tiếp: chờ la-lead cho dùng GPU, rồi chạy `.venv/bin/python -m server.voice.spike.vieneu_path_bench --out data/tts-bench/vieneu-path-<giờ>` ở worktree (30 câu, giết worker 1 lần để đo tự dậy, không gọi API). Sau đó viết mục mới vào `docs/contracts/voice.md` và `docs/spike/voice.md`.
- Lệnh test: `.venv/bin/python -m pytest server/voice/tests -q -p no:cacheprovider -m "not gpu"`.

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

## Đang làm: T4.37 (nghiên cứu TTS tiếng Việt chạy trong máy trên GPU)
- Ứng viên: VieNeu-TTS v3 Turbo (Apache-2.0, 0,1B, 23 giọng sẵn, streaming, 48 kHz); F5-TTS ViVoice của hynt (CC-BY-NC-SA-4.0, chỉ nghiên cứu phi thương mại, cần giọng mẫu); viXTTS (Coqui CPML phi thương mại, để sau).
- Venv riêng ở `~/.cache/la-voice-ttsr/` (`venv-vieneu`, `venv-f5`, `f5-src`, `f5-vivoice`). KHÔNG đụng `.venv` chung khi la-lead chưa duyệt.
- GPU: phải hỏi la-lead trước mỗi lần đo dài. Không gọi API trả tiền (L-36 đang HOLD).
- Đo: WER (Whisper nghe lại 30 câu WER), byte đầu/RTF, VRAM khi chạy chung với Whisper 2,2 GB, độ ổn định.

## Bước tiếp theo
1. Cài xong thì viết harness đo (chạy bằng python của từng venv), xin la-lead GPU, rồi đo.
2. Ghi kết quả vào voice.md mục 16 và đề xuất.

## Lệnh test
- `.venv/bin/python -m pytest server/voice/tests -q -p no:cacheprovider` (tất cả, khoảng 10 s, cần GPU)
- `.venv/bin/python -m pytest server/voice/tests -q -p no:cacheprovider -m "not gpu"` (không cần GPU, khoảng 1 s)

## Lưu ý
- Tỷ giá shop: 3.250đ = $1 credit. Xem số đã tiêu: GET `/v1/dashboard/billing/usage` (total_usage tính bằng cent).
- `data/` trong .gitignore chặn mọi thư mục tên `data`.
- PyAV 19 không hợp với `faster_whisper.decode_audio`. Giải mã bằng ffmpeg.
- `no_speech_prob` của large-v3-turbo gần như luôn bằng 0, nên chặn ảo giác dựa vào `avg_logprob`, `compression_ratio`, từ lặp và danh sách câu bịa quen thuộc.
- `read_shop_key()` trong `tts/base.py` là tạm. Khi brain có hàm đọc key dùng chung thì đổi sang hàm đó.

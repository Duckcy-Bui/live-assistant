# Bàn giao la-voice

Cập nhật: 2026-10-23 14:37

## Đang làm: chờ việc. G2 xong 14:01; được test CPU; CHƯA GPU/8770/Firefox/API tới khi chủ dự án tắt máy chủ
- 14:37: main 6325950 (HEAD 3950fdf) đã gộp T5.68, T5.72, T5.77 (và T5.75 trước đó); nhánh la-voice đã đưa về main. Việc mới tách từ main.
- CHỜ hash (la-lead 14:29): (a) la-qa cải thiện trang đo click → review bằng mô phỏng findClick: `node /tmp/claude-1000/-home-duckcy-work-live-assistant--worktrees-la-voice/3b9dec83-d876-4474-910f-a855cc1809d9/scratchpad/click_probe.mjs <đường dẫn dsp.mjs>` (biên độ 0,02–0,2, vang, nhiễu; sửa script nếu API đổi sang nhiều click). (b) la-frontend sửa T5.76 (frame_fresh gán lượt, age từ captured_ms, ảnh thu nhỏ theo tỉ lệ) → `node /tmp/claude-1000/-home-duckcy-work-live-assistant--worktrees-la-voice/3b9dec83-d876-4474-910f-a855cc1809d9/scratchpad/cursor_probe.mjs <đường dẫn frame-diff.js>` + test_frame_fresh + frame-diff.test.mjs. Mốc cũ: 2560 nền tối 296/676, 3840 nền tối 0/576. Script ở scratchpad có thể mất khi khởi động lại: viết lại theo mô tả ở status 14:22/14:28.
- T5.82 xong (không sửa): lệnh cho chủ dự án `cd ~/work/live-assistant && (timeout 600 python3 -m http.server 8774 --bind 127.0.0.1 --directory bench/calibration >/dev/null 2>&1 &) && firefox http://127.0.0.1:8774/`.
- Pane: la-lead w1:pH, la-brain w3:p2, la-frontend w3:p4, la-po w3:p6, la-qa w3:p7.
- T5.72 xong: 2de7a42 (sửa textnorm) + 6a94128 (test hiện trạng) + 7fc7024 (rủi ro "3 100"); gộp sau G2 theo thứ tự đó.
- T5.77 xong 7cced1d + d9e3bf9 (sau T5.72): viết tắt TP./TS.…, "Bước 1.", "v.v.", URL dài; for_tts đọc viết tắt.
- T5.68 = 50ff445 + 8bb6a9a (đã rebase; thay 7161df8 + d2bbda4), gộp sau G2: docs/spike/t5.68-commit-reuse.md; cờ [voice] commit_reuse_tail_voice_ms (mặc định 0); trường đo stt_source/stt_wait_ms. Treo: sau G2 lấy g = turn_final_ms − speech_end_ms của lượt key để điền tiết kiệm thật; la-brain chép thêm trường vào timing (server/brain/session.py:515).
- T5.71 xong 9e44c4a: `.venv/bin/python -m server.voice.spike.wer_compare <cũ.json> <mới.json>` (chỉ số + mã câu); test server/voice/tests/test_wer_compare.py.
- T5.65 (la-frontend) kiểm lại c8c3c28: đạt.
- Treo: nghe thử first_clause_min_chars 25→10 sau G2 (T5.58).
- T5.75 xong c06a3a6: conftest gpu_hidden()/has_gpu() + tự skip test @pytest.mark.gpu; test_gpu_gate.py.
- Test T5.68: `CUDA_VISIBLE_DEVICES= .venv/bin/python -m pytest -q -m "not gpu" server/voice/tests/test_commit_reuse.py server/voice/tests/test_session.py server/voice/tests/test_vad.py`

## Việc cũ
Nhánh `la-voice` (đã ff tới main 0b1ca6f). Hash cuối a7b5aac.
- T4.40 đã gộp main c2ff5de. Contract voice.md mục 14.
- T5.24 (7a389ee): `VoiceBridge.voice_catalog()` / `apply_settings({'tts_voice'})`; `tts.vieneu_local.VOICES` 25 giọng; contract mục 15.
- T5.25 (d836aad): test ghim STT_NOTICES theo ui-copy 12.
- T5.27 (caf2db7): bài đo nói chen M1–M4 cho L-37. Hướng dẫn `docs/spike/duplex-l37.md`; fixture `tests/fixtures/tts/g2-vieneu`; `server/voice/spike/duplex_score.py` (chấm), `duplex_dryrun.py` (chạy thử không người, `CUDA_VISIBLE_DEVICES=`). Buổi đo thật chờ GPU + người đọc.
- T4.43 (45512d3): tắt worker chắc chắn (handler SIGTERM/SIGHUP, PDEATHSIG, PID file, dọn worker cũ). Contract mục 16. Đo lại: `.venv/bin/python -m server.voice.spike.worker_shutdown_bench` (cần GPU trống).
- T4.59 (f51bfe7): textnorm theo câu trả lời thật A+B, báo cáo `docs/spike/textnorm-t4.59.md`; test_textnorm 61 ca. Chờ la-lead xác nhận đổi cắt câu đầu (không cắt giữa cụm từ, ≤2×trần). Tiếp theo: review chéo T4.51 khi la-brain gửi hash.
- T4.70 (825509e): wer_session sửa 5 lệch theo g2-owner-session; ghi chú `docs/spike/wer-g2-t4.70.md`. Đã chạy thật 04:03 (fec03dc): fixture VieNeu WER 2,4%.
- T4.86 (làm thay la-brain): nhánh `la-cand-haiku55` hash 8b428d0 (rebase lên a3d956b, chưa gộp). Máy CHƯA có ~/.config/shopaikey/live-assistant-brain.key.
- Review T4.85/L-47 (a6ec83d): brain ĐẠT; sửa voice 8c533b1 (tầng bị từ chối ngân sách sang tầng sau). App test `test_voice_that.py::test_voice_session_that_qua_ws` chập chờn khi chạy cả bộ, có sẵn trên main.
- T4.93 (f35777e): coral bị từ chối → 0đ final + rejected; 401/403 chỉ bỏ tầng shop. Chờ GO để chạy: `.venv/bin/python -m server.voice.spike.coral_probe --max-run-vnd 2 --out data/tts-bench/t4.93-coral-<giờ>.json`.
- T4.100 (5a72249, review ĐẠT bởi la-brain): còn treo việc đo trên GPU thật khi có GO: worker VieNeu thật dừng sinh bao nhanh khi client đóng (RealBackend chỉ dừng giữa các chunk), và dropped_queued khi bản soạn bị huỷ.
- T5.42 (bec7aa9, WIP): `.venv/bin/python -m server.voice.spike.bargein_bench --n 24 --out data/tts-bench/t5.42-<giờ>.json` khi la-lead cho dùng GPU lại; rồi điền kết quả vào docs/spike/t5.42-barge-in.md, gửi hash.
- L-43 (01:58): API chỉ chạy khi la-lead cấp GO, mỗi lúc một lần, bằng key riêng ~/.config/shopaikey/live-assistant.key; không dùng key cũ. GPU/8770 cũng phải có GO.
- Lệnh test: `CUDA_VISIBLE_DEVICES= .venv/bin/python -m pytest server/voice/tests -q -p no:cacheprovider -m "not gpu"`.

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

## Đang làm: chờ việc (T5.42 xong)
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

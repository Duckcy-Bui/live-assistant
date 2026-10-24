# Continuity la-voice 2026-10-24 22:47 (Claude → Codex)

- Đọc trước: AGENTS.md, handoff/la-voice.md mục 1 (dòng 22:47), memory rule: giờ lấy từ `date`, số test lấy từ kết quả chạy, không bịa hash.
- Trạng thái: mọi worktree la-voice* và la-android-voice* SẠCH, không WIP. la-voice HEAD 6948d3eb; la-android-voice-a3 009d58b5; la-voice-cap-guid e724a924; la-voice-stt-khoa 4b0cd083 (brain ĐẠT); la-voice-tai-gpu 1fd711a1.
- Việc 1 (lead 22:42, đang làm): W19 bị rejected — KHÔNG có lý do lưu ở đâu (BaiDocCap bỏ `e.lyDo` ở nhánh `SuKienCap.BoQua`; server không log mã/chỉ số; vad_trace tắt; không có âm). W19 = Whisper 22:39:14, audio 3,616 s, 13 từ. Ứng viên: low_confidence, hallucination (_echoes_prompt với prompt viet-tai-lieu, hoặc _max_run), no_speech. Chi tiết trong handoff.
- Bước tiếp việc 1: nhánh mới từ main (vd la-voice-cap-lydo):
  1. Android `BaiDocCap`: ghi lý do vào jsonl; `android/tools/cap_wer.py`: đếm theo lý do. Test JVM + pytest.
  2. Server (`server/voice/stt.py` judge / session `_final`): log mã từ chối + luật con (cr/phrase/run/echo/wps) + avg_logprob/no_speech/cr, KHÔNG ghi chữ. Test CPU.
  3. Doc kế hoạch A/B offline từ kỹ thuật (traceback, branch, websocket, heading, pdf, word): câu tổng hợp, prompt hồ sơ hiện tại vs rút gọn vs `SttConfig.hotwords`; cần GO GPU lead. Không đưa câu mẫu vào prompt.
  4. Gửi lead kế hoạch + hash.
- Việc 2: review frontend `la-android-a4-ws 997188ae` (sửa bắt tay WS, trên 96a45e2). Brain đã ĐẠT (server/brain/reviews/WS-HANDSHAKE-997188a-REVIEW.md). QA 22:50 cũng ĐẠT source/JVM (review e2471726, nhánh la-qa-a4-apk-review, bench/ANDROID-A4-CANDIDATE-REVIEW.md; 301 PASS, lint 0 lỗi/9 cảnh báo, APK 7d288a6d khớp; chưa chạy thiết bị). Gửi kết quả cho frontend w3:p4 + lead w1:pH.
- Lệnh test:
  - Python: `CUDA_VISIBLE_DEVICES= .venv/bin/python -m pytest -q -p no:cacheprovider -m 'not gpu' server/voice/tests`
  - Android: `cd android && ANDROID_HOME=$HOME/Android/Sdk JAVA_HOME=$HOME/Android/jdk-21 ./gradlew --no-daemon --offline -q clean assembleDebug testDebugUnitTest lintDebug`
- Quy tắc riêng:
  - A06: KHÔNG giữ máy; mọi adb install/run phải xin lead (L-59, một agent một lúc, chỉ vn.live.assistant*, ghi status).
  - GPU: KHÔNG giữ; chỉ chạy khi lead GO, một tiến trình, tắt sạch rồi kiểm `nvidia-smi` (~12 MiB).
  - Không API trả tiền khi chưa GO + `--max-run-vnd`. Không lưu âm owner. Không dùng data/wer.
  - Key chỉ ở ~/.config/shopaikey/live-assistant.key, không in/ghi. Server chỉ 127.0.0.1.
  - Không `pkill -f` (tự giết shell); dùng ps + PID. Heredoc dùng <<'EOF'.
  - Kết quả thô bài thử cáp ở scratchpad Claude (mode 600, có chữ owner đọc mẫu): /tmp/claude-1000/-home-duckcy-work-live-assistant--worktrees-la-voice/3b9dec83-d876-4474-910f-a855cc1809d9/scratchpad/cap-thu-ket-qua/ — KHÔNG commit.

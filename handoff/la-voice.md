# Bàn giao la-voice

Cập nhật: 2026-10-22 18:55

## Đang làm
T1.1 và T1.2 đã chuyển sang `review`. Nhánh `la-voice`, worktree `.worktrees/la-voice`, commit mới nhất be29da8.

## Xong đến đâu
- Báo cáo: `docs/spike/voice.md`. Số liệu thô: `docs/spike/voice-bench/*.json`.
- T1.2: 33 file TTS ở `tests/fixtures/tts/` cùng `manifest.json`. Đã chi ≈460đ theo billing.
- T1.1:
  - Whisper large-v3-turbo fp16 beam 5: ~0,5 s cho câu 5 s, VRAM 2,1 GB. WER ≈0 với giọng TTS đọc chuẩn.
  - VAD Silero ONNX streaming: chốt hết lượt ở 700 ms.
- `.venv` có faster-whisper, ctranslate2, nvidia-cublas/cudnn cu12. Không cài torch.
- Model Whisper nằm ở `/home/duckcy/work/live-assistant/models/`.

## Còn thiếu (cần chủ dự án)
1. Nghe và chọn giọng. Danh sách nghe trước ở mục 3 của báo cáo.
2. Đo tiếng vọng: kết nối tai nghe BT rồi chạy `.venv/bin/python server/voice/spike/echo_probe.py --yes-play --label loa`, sau đó chạy lại với `--label tai-nghe-bt`.
3. Thu vài câu giọng thật của chủ dự án để đo lại WER.

## T2.1 (xong nháp, chờ review)
`docs/contracts/voice.md` (commit fe321df). Điểm cần chốt với T2.2 và T2.3 nằm ở mục 9 của file.

## Bước tiếp theo nếu được giao
Khi contract được duyệt, làm GĐ2 theo cấu trúc ở mục 8 của contract. Thứ tự:
1. `vad.py` và `stt.py` (đã có code nền ở `spike/`).
2. `tts/` với engine `fake`, `openai`, `gemini`.
3. `speaker.py`.
4. `session.py`.

Mỗi phần viết test trước.

## Lệnh test
- `python3 server/voice/spike/tts_probe.py --plan main` (chỉ in kế hoạch, không gọi API; thêm `--run` mới gọi thật)
- `.venv/bin/python server/voice/spike/stt_bench.py --compute float16 --beam 5 --json /tmp/x.json`
- `.venv/bin/python server/voice/spike/vad_bench.py --silence-ms 700`

## Lưu ý
- Tỷ giá shop: 3.250đ = $1 credit. Xem số đã tiêu: GET `/v1/dashboard/billing/usage` (total_usage tính bằng cent).
- Bảng giá công khai: GET https://api.shopaikey.com/pricing
- `data/` trong .gitignore chặn mọi thư mục tên `data`. Không đặt kết quả vào `*/data/`.
- PyAV 19 không hợp với `faster_whisper.decode_audio`. Giải mã bằng ffmpeg (xem `stt_bench.load_pcm16k`).

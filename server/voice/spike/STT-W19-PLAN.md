# W19 và A/B từ kỹ thuật qua cáp

Nguồn: continuity la-voice 22:47 ngày 24/10/2026, plan đêm mục 3–4; lead đồng ý 22:54. Nền nhánh `la-voice-cap-lydo`: `a4a32632` theo lead 22:55.

## W19 lịch sử

Không có âm, mã luật hoặc chỉ số của W19 cũ được giữ lại. Vì vậy không thể xác định hồi tố vì sao bị loại; không dùng câu tổng hợp để gắn nguyên nhân cho giọng owner. Frontend phụ trách lưu mã `ly_do` vào bài thử cáp.

Server giữ nguyên ngưỡng/thứ tự judge. Mỗi kết quả có thêm `reject_rule`; API `judge` vẫn trả tuple 5 phần tử. Khi chốt kết quả rejected, VoiceSession gửi diagnostics nội bộ; `/stt` ghi một dòng JSON vào logger hiện có (không mở tệp log/cổng mới), không ghi text, prompt, cụm trùng hoặc audio. Gói gửi điện thoại vẫn `type/turn/reason`.

| Luật đầu tiên kích hoạt | Mã rule |
|---|---|
| Audio ngắn | min_audio |
| Không segment / không từ | empty_segments / empty_text |
| no_speech cao và logprob thấp | no_speech_logprob |
| Quá nhanh / compression cao | wps / cr |
| Cụm bịa / cụm lặp / chép prompt | phrase / run / echo |
| logprob thấp | avg_logprob |

Log kèm `turn`, `audio_ms`, `stt_ms`, `stt_source`, `commit_by`, avg_logprob/no_speech_prob/compression_ratio, số từ/từ mỗi giây và các ngưỡng. Đây là luật đầu tiên, không phải danh sách mọi điều kiện đồng thời. Chỉ số model được làm tròn 3 chữ số như trước, quyết định dùng số gốc. Khi đọc số sát biên, lấy mã rule làm bằng chứng nhánh đã chạy.

## A/B offline

Harness: `server.voice.spike.stt_profile_ab`. Không `--gpu` chỉ pin và in kế hoạch; `--gpu` chỉ chạy sau slot lead. Không đọc key, gọi API, dùng `data/wer` hoặc âm owner.

- 30 câu tổng hợp có sẵn, hai nguồn `tests/fixtures/tts/g2` (coral) và `g2-vieneu` (Ngọc Huyền); không sinh âm mới. Kiểm texts.tsv khớp bộ chuẩn, ghi SHA256 audio/reference/manifest.
- Bốn arm: current, current_hotwords, short, short_hotwords. Cùng một model large-v3-turbo, float16, beam5, temperature0, ngưỡng hiện tại, hotwords là cờ SttConfig thật. Xoay thứ tự arm theo câu; warmup bỏ khỏi điểm.
- Prompt rút gọn chỉ danh sách thuật ngữ, không có câu chuẩn: Code `Python, traceback, Git, commit, branch, WebSocket, API.`; Tài liệu `Markdown, Word, PDF, DOCX, heading.`. Hai hồ sơ khác giữ prompt. Chưa sửa profiles/manifest.toml (PO sở hữu).
- Một vòng = 240 lượt chấm điểm + 1 warmup không tính điểm (241 lần gọi model). Đo WER cộng tổng lỗi/tổng từ; rejected tính hypothesis rỗng. Báo thêm raw WER để phân biệt nhận dạng sai và guard loại cả câu, rejected theo rule, lỗi branch/heading/pdf/traceback/websocket/word. JSON chỉ mã/chỉ số/hash, không lưu chữ nghe được.
- Chạy thẳng STT trên âm tổng hợp đầy đủ; không đo VAD/cáp/micro, không chứng minh A4 ≤10% trên owner. Báo riêng theo nguồn/hồ sơ trước khi đề xuất đổi mặc định. Không hạ guard để làm đẹp WER.

Lệnh sau slot lead:

```
CUDA_VISIBLE_DEVICES=0 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 /home/duckcy/work/live-assistant/.venv/bin/python -m server.voice.spike.stt_profile_ab --gpu --out /tmp/la-voice-w19/stt-profile-ab.json
```

CPU:

```
CUDA_VISIBLE_DEVICES= /home/duckcy/work/live-assistant/.venv/bin/python -m pytest -q -p no:cacheprovider -m 'not gpu' server/voice/tests
```

## Sau A/B: tải lệch 1 giây

Dùng harness nhánh `la-voice-tai-gpu` (8c6e3e8, bổ sung 1fd711a1 cho `--shared-lock`) ghép với source shared_lock `4b0cd083` đã nằm trên nền main. Không lấy mẫu nvidia-smi liên tục trong lần tái hiện; hint=0. Chạy tuần tự một tiến trình mỗi lần, 3 lần lặp, cùng âm/số câu/cấu hình, có baseline một phiên và hai phiên lệch 1 s; lần hai thêm `--shared-lock`, không dùng wrapper `--khoa-chung` làm thay cờ thật. Báo số co_utt/timeout/voice_error, p50/p90 Enter và preview, thời gian Whisper. Lượt lỗi dừng kiểm trạng thái, không tự chạy lại GPU treo. Kiểm GPU trống trước/sau bằng nvidia-smi có timeout; không đụng dịch vụ/app khác.

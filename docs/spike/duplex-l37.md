# Bài đo nói chen GĐ3 (M1–M4) với chuỗi L-37: VieNeu phát qua loa

T5.27, la-voice, 23/10/2026. Kế hoạch gốc: [`full-duplex-plan.md`](full-duplex-plan.md) (điều kiện A/B/C, ngưỡng đạt, cách quyết định). Trang này chỉ ghi phần đổi cho L-37 và các lệnh. **0đ:** TTS phát file có sẵn, brain giả, STT chạy trong máy.

## Đổi gì so với kế hoạch gốc
- **Tiếng loa là VieNeu Ngọc Huyền**, không còn là coral. Engine `fixture` phát lần lượt 30 câu G2 trong `tests/fixtures/tts/g2-vieneu/`. Các file này lấy từ đúng đường phát thật của T4.40 (worker → socket → SpeechStream), xem README trong thư mục. Không cần GPU cho TTS; GPU chỉ dùng cho Whisper. Mọi điều kiện nghe cùng một âm thanh, nên so được với nhau.
- **Tuỳ chọn, cần GPU cho cả VieNeu:** chạy VieNeu thật bằng `--tts vieneu_local` thay cho `--tts fixture`. `--tts` bỏ các tầng dự phòng nên không có shop, vẫn 0đ. Chỉ dùng khi muốn xác nhận lần cuối.
- **M3 chấm được tự động:** khi bật `log_text`, trace có mốc `utterance` kèm chữ nghe được; file cue có mã câu (`t_ms<TAB>W07`).
- Script chấm `duplex_score` gom M1–M4 và chọn cấu hình theo mục 5 của kế hoạch.

## Trước khi đo
- la-lead báo GPU trống (không có soak). Firefox, trang `http://127.0.0.1:8770`. Mức thu Capture 50% (L-20). Không đổi âm lượng hay mức thu trong buổi đo. Tắt mọi tiếng khác.
- Mỗi bài chạy máy chủ riêng với trace riêng: dừng máy chủ (Ctrl+C) giữa các bài. `X` là A, B hoặc C.

```bash
cd ~/work/live-assistant
CHUNG=(--config config/config.toml --brain fake --tts fixture --voice-set half_duplex=false
       --voice-set 'tts_fixture_dir="tests/fixtures/tts/g2-vieneu"')
X=A    # B: mở trang với ?aec=0 ; C: tai nghe Bluetooth
```

## M1. Tự ngắt lời (không cần người nói, khoảng 4 phút)
1. `bin/live-assistant "${CHUNG[@]}" --voice-set "vad_trace_path=\"data/traces/l37-$X-m1.jsonl\""`
2. Trên trang, chọn "Tôi đang dùng tai nghe" chỉ ở điều kiện C. Dán vào ô hỏi đoạn sau rồi gửi (trợ lý đọc 50 câu, khoảng 3,5 phút):
   `python3 -c "print(' '.join(f'Câu đọc thử số {i}.' for i in range(1, 51)))"`
3. Ngồi im cho tới khi trợ lý đọc xong. Nếu trợ lý tự dừng giữa chừng (tự ngắt lời), gửi lại đoạn trên cho đủ ≥3 phút. Dừng máy chủ.

## M2 + M3. Nói chen (cần người đọc, khoảng 5 phút)
1. Chạy máy chủ như M1 nhưng thêm chữ: `bin/live-assistant "${CHUNG[@]}" --voice-set log_text=true --voice-set "vad_trace_path=\"data/traces/l37-$X-m2.jsonl\""`
   (`log_text` chỉ bật trong bài này; câu đọc là câu mẫu, không có dữ liệu riêng.)
2. Gửi đoạn 50 câu như M1 để trợ lý đọc liên tục.
3. Ở một terminal đặt cạnh Firefox: `.venv/bin/python -m server.voice.spike.cue_prompter --out data/traces/l37-$X-cues.txt --n 10 --min-s 8 --max-s 12`
4. **Người đọc:** mỗi khi terminal hiện `NÓI CHEN NGAY [Wxx]`, đọc to, rõ câu hiện ra, giọng bình thường, không đọc mã câu. Đọc xong thì im, chờ cue tiếp theo. Trợ lý dừng là đúng; khi trợ lý trả lời xong mà chưa hết cue thì gửi lại đoạn 50 câu.
5. Hết 10 cue thì dừng máy chủ.
6. Cần WER của chính người đó khi đọc trong im lặng: dùng file JSON của buổi WER cục bộ GĐ2 (`data/wer/<giờ>-owner.json`). Chưa có thì đo: `.venv/bin/python -m server.voice.wer_session --speaker owner`.

## M4 (tuỳ chọn). Tiếng video tab khác, 2 phút
`bin/live-assistant "${CHUNG[@]}" --voice-set "vad_trace_path=\"data/traces/l37-$X-m4.jsonl\""`. Không hỏi gì. Mở một video có lời trong tab khác của Firefox, để chạy 2 phút, không nói. Dừng máy chủ.

## Chấm (không cần GPU)
```bash
.venv/bin/python -m server.voice.spike.duplex_score --cond $X \
  --m1 data/traces/l37-$X-m1.jsonl --m2 data/traces/l37-$X-m2.jsonl --cues data/traces/l37-$X-cues.txt \
  --baseline-wer data/wer/<giờ>-owner.json --m4 data/traces/l37-$X-m4.jsonl --out data/traces/l37-$X-score
```
- Quét lưới `threshold_while_speaking` × `min_speech_ms_while_speaking` bằng cách phát lại trace qua đúng `StreamingVad`.
- Đạt khi:
  - **M1:** 0 lần tự ngắt trong ≥3 phút.
  - **M2:** ≥9/10 cue được bắt, và thời gian dừng hệ thống ≤0,5 s (lúc trang báo đã dừng − (lúc VAD báo − `min_speech_ms_while_speaking`)).
  - **M3:** WER câu nói chen ≤ WER lúc im lặng + 5 điểm %.
  - **M4:** chỉ đếm, không có ngưỡng đạt.
- Chọn cấu hình theo kế hoạch mục 5: M1 = 0 và M2 cao nhất; hoà thì chọn cấu hình độ trễ thấp hơn. Ở điều kiện A mà không đạt cả M1 lẫn M2 thì giữ `half_duplex=true` khi dùng loa.
- Kết quả nằm ở `<out>.md` (bảng) và `<out>.json`. la-voice ghi số vào `docs/spike/voice.md` mục 4; la-lead chốt bằng mã L-.
- M2 và M4 chạy máy chủ với VAD mặc định (0,5 / 300 ms). Nếu đổi lúc chạy thì truyền `--th`, `--ms` cho khớp, vì thời gian dừng hệ thống dùng `min_speech_ms_while_speaking` lúc chạy.

## Chạy thử không cần người (đã làm, 23/10)
`CUDA_VISIBLE_DEVICES= .venv/bin/python -m server.voice.spike.duplex_dryrun --out data/traces/dryrun-l37-<giờ>` rồi chấm như trên.
- Script dựng VoiceSession thật (VAD Silero trên CPU, full-duplex, trace) và phát bộ VieNeu.
- Có "trang + loa" giả: báo `tts_state` đúng nhịp, trộn tiếng vọng vào micro, cộng nhiễu nền −60 dBFS.
- Người nói chen là giọng mẫu coral đọc đúng câu cue; STT theo kịch bản.
- **Số ở đây chỉ kiểm đường ống, không phải số đo AEC.**

| Tiếng vọng lọt vào micro | M1 (0,65 phút) | M2 bắt được (0,5/300) | Dừng hệ thống | M3 WER | M4 |
|---|---|---|---|---|---|
| −60 dB (coi như AEC tốt) | 0 lần tự ngắt | 4/4 | 300 ms | 0 | 1 lần |
| −30 dB (gần điều kiện B) | 2 lần tự ngắt | 0/4 | 300 ms | chưa đo | 1 lần |

Mức −30 dB cho thấy Silero vẫn nghe tiếng vọng nhỏ là tiếng nói. Khi đó "lượt người nói" không kết thúc được, nên các câu nói chen thật bị gộp vào và trượt. Đây đúng là rủi ro mà M1 và M2 phải đo trên loa thật. Script chấm báo không đạt đúng như mong đợi. Thời gian dừng 300 ms là giả lập, vì trang giả dừng ngay lập tức. Trace và kết quả: `data/traces/dryrun-l37-*`.

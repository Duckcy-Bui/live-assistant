# Kế hoạch đo chế độ full-duplex (GĐ3): nói chen khi dùng loa, dựa vào AEC của Firefox

Người viết: la-voice. Ngày 22/10/2026. Trạng thái: **kế hoạch, chưa đo**. Chế độ này nằm sau cờ và mặc định tắt (`half_duplex = true` khi dùng loa, L-09).

## 1. Vì sao phải đo trước
- Ở đường thu thô (chưa có AEC), Whisper nghe lại được giọng trợ lý phát ra loa (WER 0,21), và VAD báo nói chen ngay khi trợ lý đang nói. Kết quả này đo ở cả Capture 100% lẫn 50% (`docs/spike/voice.md` mục 4).
- Firefox có bật `echoCancellation`, nhưng **chưa ai đo** xem sau AEC còn bao nhiêu tiếng vọng lọt lại.
- Chủ dự án đã hạ mức thu xuống 50% (L-20).
- Câu hỏi cần trả lời: có cấu hình VAD nào **không tự ngắt lời mình** nhưng **vẫn bắt được** khi người dùng nói chen không?

## 2. Cờ và tham số (đã có ở commit này)
| Khoá `[voice]` | Ý nghĩa | Mặc định |
|---|---|---|
| `half_duplex` | `true`: không nghe khi đang nói. `false`: full-duplex | `true` |
| `vad.threshold_while_speaking` | Ngưỡng xác suất để báo bắt đầu nói **khi trợ lý đang nói** (`null` = dùng `threshold` 0,5) | `null` |
| `vad.min_speech_ms_while_speaking` | Thời lượng tiếng tối thiểu khi trợ lý đang nói | 300 |
| `echo_tail_ms` | Sau khi trang báo phát xong (`tts_state end/stopped`), coi như loa còn kêu thêm chừng này. Half-duplex thì bỏ qua VAD trong khoảng này; full-duplex thì dùng ngưỡng khi-đang-nói. Có thể quét giá trị này trong M1 | 300 |
| `set_half_duplex(on)` (runtime) | Đổi chế độ khi đang chạy, ví dụ trang báo đã chuyển sang tai nghe. Bridge có hàm cùng tên | — |
| `vad_trace_path` | **Cờ đo:** ghi xác suất VAD của mỗi khối 32 ms ra JSONL cục bộ, kèm mốc `tts` và `speech_start`. **Chỉ có số**, không audio, không chữ | `null` |

Công cụ, đều không tốn tiền:
- `server/voice/spike/duplex_sweep.py`: phát lại trace qua **đúng** bộ máy trạng thái của `StreamingVad`, theo lưới `threshold_while_speaking` ∈ {0,5; 0,6; 0,7; 0,8; 0,9} × `min_speech_ms_while_speaking` ∈ {200; 300; 400; 500}. Đầu ra là số lần tự ngắt/phút, số cue bắt được, độ trễ. Test đã kiểm phát lại cho đúng sự kiện như chạy trên audio thật.
- Engine TTS `fixture`: phát lần lượt 30 file trong `tests/fixtures/tts/g2/` (giọng coral thật), không gọi API, **0đ**.
- `server/voice/spike/cue_prompter.py`: in "NÓI CHEN NGAY" kèm một câu mẫu ở thời điểm ngẫu nhiên, ghi giờ (đồng hồ máy chủ) vào file cue.

Nhờ trace chỉ có xác suất, ta quét được mọi ngưỡng **sau** buổi đo mà không cần lưu giọng nói.

## 3. Ma trận điều kiện
| # | Thiết bị | AEC Firefox | Ghi chú |
|---|---|---|---|
| A | Loa và micro tích hợp, Capture 50% | bật | Trường hợp cần quyết |
| B | Loa và micro tích hợp, Capture 50% | **tắt** (`echoCancellation:false`, chỉ để đối chứng) | Biết AEC giúp được bao nhiêu |
| C | Tai nghe Bluetooth | bật | Khi chủ dự án kết nối tai nghe |

Không đổi âm lượng hay mức thu của máy trong lúc đo (R2/L-20). Tắt mọi nguồn tiếng khác trong Firefox.

## 4. Các bài đo
Mọi bài đo chạy trên trang thật của la-frontend, `server/app` + VoiceBridge. Cấu hình đo: `half_duplex=false`, `tts.engine="fixture"`, `vad_trace_path=data/traces/duplex-<điều kiện>.jsonl`. Brain có thể là FakeBrain (0đ).

**M1. Tự ngắt lời (không người nói)**
1. Cho trợ lý đọc liên tục khoảng 3 phút (30 file `fixture`). Người dùng im lặng, phòng như lúc làm việc bình thường.
2. Kết quả: `false_per_min` cho từng cấu hình trong lưới.
3. Đạt khi: **0 lần** trong ≥3 phút audio ở cấu hình được chọn.

**M2. Bắt được nói chen**
1. Trợ lý đọc như M1. Chạy `cue_prompter --n 10`. Mỗi lần thấy "NÓI CHEN NGAY", người đọc đọc câu mẫu hiện ra.
2. Kết quả:
   - `detected/cues`.
   - Độ trễ phát hiện = `speech_start` − cue. Số này gồm cả thời gian người phản ứng, khoảng 0,3–0,6 s.
   - Thời gian dừng của hệ thống = `client_stopped_ms` − (lúc VAD báo − `min_speech_ms_while_speaking`).
3. Đạt khi: ≥9/10 lần được phát hiện, và thời gian dừng của hệ thống ≤0,5 s (ngưỡng L-04/L-18).

**M3. Độ đúng của câu nói chen**
1. Các câu đọc ở M2 lấy từ TSV WER. Phần đầu mỗi câu trùng với lúc loa còn kêu (trước khi `tts_stop` có tác dụng).
2. Chỉ trong buổi đo này, bật `log_text=true` để so chữ nghe được với câu chuẩn. Câu đều là câu mẫu, không có dữ liệu riêng.
3. So với WER của chính người đó khi đọc trong im lặng (chế độ WER cục bộ).
4. Đạt khi: WER của câu nói chen ≤ WER lúc im lặng + 5 điểm %.

**M4 (tuỳ chọn). Tiếng media khác**
- Mở một video trong tab khác của Firefox trong 2 phút, không nói gì. Đếm số `speech_start` khi trợ lý đang `idle`.
- Mục đích: biết AEC có trừ cả tiếng của tab khác không.

## 5. Quyết định sau khi đo
1. Chọn cấu hình có M1 = 0 và M2 cao nhất; nếu hoà thì chọn cấu hình có độ trễ thấp hơn. Ghi số vào `docs/spike/voice.md` mục 4, rồi la-lead chốt bằng một mã L-.
2. Không có cấu hình nào đạt M1 = 0 với M2 ≥9/10 ở điều kiện A: **giữ `half_duplex=true` khi dùng loa**. Full-duplex chỉ bật khi dùng tai nghe (C), và thiết bị được nhận ra qua `getSettings()`/tên thiết bị do trang báo.
3. Bước tiếp, nếu A gần đạt: thêm bước xác nhận bằng STT tạm trước khi dừng hẳn. Ví dụ hạ âm lượng ngay khi VAD báo, chỉ dừng khi Whisper ra chữ hợp lệ trong ~0,5 s. Đây là thiết kế mới, phải duyệt riêng.

## 6. Ai làm, mất bao lâu
| Việc | Người |
|---|---|
| Cờ, trace, `duplex_sweep`, engine `fixture`, `cue_prompter` | la-voice (**đã xong**, có test) |
| Tham số URL `aec=0` cho điều kiện B; truyền `t_ms` của AUDIO_IN | la-frontend |
| Chạy M1, M4 (không cần người nói) | la-qa hoặc la-verify, khoảng 10 phút mỗi điều kiện |
| M2, M3 (cần giọng thật) | chủ dự án, khoảng 5 phút mỗi điều kiện, gộp vào buổi nghiệm thu |
| Chấm bằng `duplex_sweep`, viết kết quả | la-voice |

Chi phí API: **0đ** (TTS `fixture`, STT chạy trong máy, brain giả). Riêng tư: trace chỉ có số; `log_text` chỉ bật trong M3 với câu mẫu; không lưu âm thanh.

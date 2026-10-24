# W19: review 74de9c6 + c46da05

Pin server `74de9c659a6f246a788cbc4fff04e2351cf5743f`, harness
`c46da053ad7c1a154b4c884825752c6e9e20cdcc`, nền a4a32632.
**ĐẠT source/CPU trong phạm vi được giao; không thấy lỗi chặn.**
Không sửa voice, không GPU/Whisper thật/key/API/ADB/listener. Chưa kết luận
nguyên nhân W19 của owner; không có âm/chỉ số lịch sử để xác định hồi tố.

## Judge và log

- `stt.py:88–128`: judge vẫn trả tuple5; wrapper lấy5 phần đầu của judge_with_rule.
  Thứ tự min_audio → empty → no_speech/logprob → wps → cr → phrase → run → echo
  → avg_logprob giữ nguyên phép OR/short-circuit cũ. Ngưỡng không đổi, mã là
  luật đầu tiên, không phải mọi luật đồng thời.
- Probe độc lập nạp **hàm judge nguyên bản từ 74de9c6^**, không dùng wrapper
  mới làm oracle: **4.000 tổ hợp seed1974 khớp tuple5**, gồm không segment,
  nhiều segment/weight, biên thời lượng/logprob/no_speech/cr/wps, prompt echo,
  phrase/run trùng nhau và kết quả nhận. Chỉ miền đầu vào số hữu hạn/model giả.
- `Stt.transcribe_sync`: thêm rule cuối SttResult, giữ reject/text/chỉ số và
  lock_wait_ms; chỉ số log vẫn làm tròn như trước, judge dùng số gốc.
- `session.py:575–577`, `stt.py:131–140`: dựng metadata nội bộ theo trường rõ
  ràng; không đưa transcript/prompt/đoạn trùng luật/âm vào diagnostics.
  `/stt` `usb_stt.py:192–198` ghi mã/số/ngưỡng, wire vẫn đúng3 khóa
  `{type,turn,reason}`. Sentinel riêng tư trong event text/prompt không vào log.
  Probe logger INFO và WARNING cho cùng wire; không đổi nhận dạng khi log tắt.

**Làm rõ “không bật chẩn đoán”:** không có cờ config chẩn đoán riêng trong hai
commit; metadata được dựng cho rejected, dòng log phát ở INFO theo logger.
Tắt logger không tắt việc dựng metadata, nhưng không đổi judge/wire/ngưỡng.
Không mô tả patch là có feature flag mặc địnhfalse. Điều này không chặn phạm
vi log mã/số được giao; nếu cần cờ độc lập thì giao việc riêng.

Producer hiện tại chỉ đưa rule cố định và số. Sink mở rộng dict nội bộ trực
tiếp; kết luận không lộ chữ dựa trên producer đã kiểm, không coi đây là bộ lọc
cho event tùy ý từ nguồn không tin cậy. Không có đường trang gửi diagnostics
vào sink trong diff này.

## Harness tổng hợp

- Plan-only không nạp model; tests ghim60 file/30câu ×2 nguồn, texts.tsv khớp
  reference, SHA audio/manifest. Bốn arm chỉ đổi prompt/hotwords, một model
  tuần tự, xoay thứ tự. Không sửa manifest sản phẩm hoặc tạo TTS trả tiền.
- `measure`: rejected dùng hypothesis rỗng → tính đủ deletion; raw WER giữ
  riêng. Tổng WER là tổng lỗi/tổng từ, không trung bình tỷ lệ. Terms là sáu
  thuật ngữ fixture cố định, không chép từ nghe được tùy ý vào report.
- Probe fake SttError sau warmup: dừng ngay, complete=false, error chỉ mã
  timeout, không mở arm tiếp; gọi close; message lỗi/reference riêng tư không
  vào JSON. Không kết luận đã cleanup CUDA thật từ fixture này.
- JSON rows không có transcript/âm; manifest có **prompt cấu hình công khai**
  (`short_prompts/current_prompts`, :87). Câu tài liệu “chỉ mã/số/hash” nên hiểu
  là kết quả nhận dạng/log, không toàn bộ JSON. Không coi các prompt đó là lời
  owner hoặc key, không đưa prompt riêng tư vào harness này.

Hai lưu ý thấp cho báo cáo đo:

1. `stt_profile_ab.py:54–70` summary hiện chỉ gom theo arm; rows có source và
   profile nên đủ để phân tầng sau đo. Cần thực sự báo riêng nguồn/hồ sơ như
   plan, đừng chỉ dùng summary gộp để chọn prompt.
2. `:113` warmup thêm một lần giải mã ngoài240 mẫu chấm/vòng. Với repeats1:
   **240 scored +1 warmup**, không gọi240 là tổng số lần model được gọi.
   Warmup chưa có row; không dùng nó làm mẫu WER hoặc chứng minh đầu vào cold.

## Bằng chứng và giới hạn

**22 PASS, 0,32s**, gồm15 owner diagnostics +4 harness +3 brain độc lập:

```bash
CUDA_VISIBLE_DEVICES= PYTHONDONTWRITEBYTECODE=1 \
/home/duckcy/work/live-assistant/.venv/bin/python -m pytest -q -p no:cacheprovider -m 'not gpu' \
  server/brain/reviews/test_w19_diagnostics_review.py \
  server/voice/tests/test_stt_rejection_diagnostics.py \
  server/voice/tests/test_stt_profile_ab.py
```

Brain test emit gọi trực tiếp `_Phien` với gui giả/caplog, không mở cổng.
Không chạy owner test_usb_stt loopback/full556, không chạy harness `--gpu`.
Không nghiệm thu WER≤10%, tiếng owner/cáp/VAD, GPU lock hoặc lỗi W19 lịch sử.
Các đề xuất prompt chưa được chọn làm mặc định; lần đoGPU vẫn theo slot lead.

## Bổ sung: hai điểm thấp đã khép ở 542323a

Pin `542323a55fcf3a55ce08f1cdce9f22891affa4db`: đọc diff, không chạy model/GPU.
Harness thêm stratified_summary theo source/profile, cùng phép cộng lỗi/từ;
scored/warmup/total ghi riêng. Test fake có assertion mới, số4PASS là voice
báo, reviewer không chạy lại. Tự đọc artifact gốc và JSON dẫn xuất: SHA gốc
`753435fba067fdc2b3dde7014399f1dd3f8ce6706ff6297ebf5b348dd9d30506` khớp;
24 ô source/profile ×arm khớp số mẫu, tổng từ, lỗi và WER khi cộng lại từ rows.
240 scored,1 warmup,241 tổng được ghi rõ. Khép hai lưu ý thấp mức source và
đối chiếu artifact; không nhận GPU của voice thành runtime của reviewer, không
suy nguyên nhân W19 owner hoặc thay prompt/cờ. Bộ đếm dựa trên decode hoàn tất;
run lỗi phải đọc complete/error, không dùng tổng đó chứng minh mọi call thử đều
đã được đếm.

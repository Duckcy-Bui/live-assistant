# Chấm A4 offline

`python -m bench.android_a4` đọc dữ liệu đã lấy về; không adb, HTTP/GET, key,
model, GPU, loa hay micro. Không cấp GO và không tự nghiệm thu A4.
Ngưỡng theo L-60/L-61 và `docs/spec/android-a4-cases.md` của PO.

## Phần tái dùng

- Reader/ghi tệp0600, JSON chống khóa trùng và ghép hội thoại SID/turn:
  `bench.owner_content`. Không tự chmod dữ liệu thật hoặc chép text vào report.
- WER: chính `server.voice.wer`, NFC/chữ thường/bỏ dấu câu, giữ dấu tiếng Việt;
  cộng tổng thay/bỏ/thêm trên **379 từ**, không trung bình30tỷ lệ.
- Tiền: gọi **`android.tools.a3_doi_soat.compare`**, không chép công thức.
  Nền main **26167462** đã có bản brain **d1dd1b6 + 1bceb064** với
  expected_cap_vnd/max_requests. Nhánh `la-qa-a4-clean` dùng module mặc định
  của chính nền này, không dùng stub hoặc bản scratch. Bản A3 cũ chỉ300đ/5request
  không đủ; nếu chạy trên nền cũ thiếu dependency, CLI BLOCKED, test đối soát
  được skip rõ, không suy PASS.

## Tệp đầu vào

Mọi JSON đầu vào là tệp thường của người chạy,0600, một hardlink, trong project;
không symlink/FIFO. Thư mục buổi0700. Không commit hội thoại thật; fixture trong
`tests/fixtures/android-a4` là **chữ/phiếu/số đo/tiền tự tạo**, không bằng chứng
đã có buổi A4 hoặc GO hợp lệ để dùng thiết bị.

- `rubric.json`: schema_version1, run_id/device_id/android_revision/pc_revision,
  android_apk_sha256/pc_config_sha256/wer_reference_sha256, cost_max_requests
  đã ghim trước buổi (đếm cả request TTS0đ; không lấy15câu làm15request),15cases đúng A4-G01..10/L01..05; mỗi ca profile `chung`,
  expected/setup lấy nguyên ý PO. Không tự tăng mẫu request sau khi chạy.
- `conversation.json`: schema_version1, messages gồm session_id/turn/role/text,
  acceptance có thể null. Chữ là lời thực sự nghe/chép, không sửa STT để đẹp số.
- `mapping.json`: SHA hội thoại/rubric và items `{case_id,session_id,turn,
  attempt_id,marked_before_question,setup_confirmed}`. ID phải xác nhận trước
  khi hỏi; thiếu không suy theo thứ tự. G01/G02 giữ cùng SID, G01 trước G02.
  `setup_confirmed` chỉ true khi người vận hành kiểm đúng nguồn/chia sẻ/overlay
  và cùng seq/request của khung đã gửi, không tự suy từ tên asset hoặc timestamp.
  Mỗi binding phải thêm `frame_evidence`: session_id/turn/attempt_id khớp binding,
  seq (int dương), request_id (mã `yeu_cau` của dòng khung), khung_sau_doi_anh_ms,
  gan_nhat (tên asset không `.png`), hoa (int), gap, khop_anh (số JSON).
  Cổng theo **lead22:23 ngày24/10**: sau vẽ≥0ms, gan_nhat đúng ảnh của ca,
  duy nhất/hoa=0, gap≥0,00010, khop_anh≥0,99990. **Bỏ sàn300ms**: màn tĩnh
  có thể chỉ phát một khung ở57–241ms, không được đợi một khung không tồn tại.
  Đủ pixel vẫn cần đúng nguồn/overlay/seq/request do người vận hành xác nhận.
  Thiếu số, sai identity/ảnh, khung âm, hoà hoặc dưới ngưỡng → frame_gate
  UNASSESSED và setup CHƯA ĐỦ BẰNG CHỨNG, không cộng model đạt/trượt.
  Thiếu setup giữ false/null, không dùng fixture true cho buổi thật.
- `review.json` tùy chọn: SHA hội thoại/rubric/mapping, reviewer và decisions
  theo case/SID/turn/attempt/answer_sha256, identity_confirmed/setup_valid/
  answer_complete/meaning=pass|fail|unassessed/critical_error. Thiếu người chấm
  không auto PASS dù lời trùng nguyên đáp án; `content.review_template` tạo
  khung trống. 9/10 hướng dẫn vẫn FAIL nếu có một lỗi nghiêm trọng; giới hạn5/5.
  Không trả lời/mất/cụt/STT sai có thể chấm fail khi đủ chứng cứ; không bỏ mẫu.
- `wer.json`: cùng run/device/APK/PC/config/referenceSHA, speaker `owner`,30
  sentences `{id,text,mode,source,owner_read_confirmed}`. mode `usb_whisper`
  chấm ngưỡng≤10%; `google_on_device` báo riêng. source final|partial|segments|
  none ghi nguồn đã có, không che lỗi. Câu nghe rỗng vẫn tính lỗi bỏ từ; thiếu
  ID giữ CHƯA ĐỦ BẰNG CHỨNG, không hạ mẫu số nghiệm thu. 37/379đạt,38/379trượt.
- `timing.json` tùy chọn: device/APK/mappingSHA,15records case/SID/turn/attempt,
  clock=`a06_monotonic`, clock_alignment_confirmed, turn_final_ms,
  tts_on_start_ms, useful_first_sentence_confirmed, uncertainty_ms.
  Từ log app dba1bcc: `chot_ms` → turn_final_ms, `am_dau_cb_ms` →
  tts_on_start_ms. Cả hai là elapsedRealtime A06; callback không phải tiếng loa.
  `chu_nhan_cuoi_ms` không phải mốc hết tiếng. Người vận hành phải ghép đúng
  SID/lượt/attempt; không đoán thứ tự qua lần khởi động lại.
  Hai phương pháp:
  - `method=physical_audio`: thêm first_audible_ms, evidence_sha256. Đây là
    metadata người đo xác nhận; công cụ không tự thu âm. Nếu có cả hai loại,
    đặt chứng cứ vật lý trong `physical_audio: {...}` với clock, xác nhận đồng
    hồ, first_audible_ms, evidence_sha256, uncertainty_ms và xác nhận câu đầu
    hữu ích. Chứng cứ vật lý được ưu tiên, không tự rơi về callback khi nó thiếu.
  - `method=calibrated_callback`: mỗi lượt có voice_id/audio_route đúng rubric;
    timing có calibration_sha256 ghim nguyên byte tệp `--calibration`.
    Ước tính = callback − turn_final + callback_to_audio_ms. Biên sai số cộng
    bảo thủ uncertainty của hiệu chỉnh và của lượt; không lấy callback làm âm thật.
  Theo chốt lead 21:37 ngày24/10: biên trên≤6000ms → PASS; biên dưới>6000ms →
  FAIL; còn lại UNASSESSED. Callback hiệu chỉnh luôn ghi measurement=ESTIMATED;
  physical ghi MEASURED. Mốc âm ngược/thiếu giữ UNASSESSED, không ép0.
  Không audio: chứng cứ physical có audio_absent_confirmed và
  observation_until_ms≥final+6000, không cần xác nhận câu hữu ích đã tồn tại.
- `calibration.json` tùy chọn, chỉ số/định danh, không âm thanh/chữ hội thoại:
  đúng các khóa schema_version=1, device_id, android_apk_sha256, voice_id,
  audio_route, owner_consented=true, clock_alignment_confirmed=true,
  callback_to_audio_ms (cho phép âm), uncertainty_ms≥0, measured_at (ISO có
  múi giờ), samples≥1, evidence_sha256. Bốn định danh phải khớp rubric và
  voice/route từng lượt phải khớp; khác A06/APK/giọng/route thì không dùng.
  Log dba1bcc không cung cấp đủ giọng/route hoặc chứng cứ vật lý: người đo phải
  xác nhận từ buổi thực và hiệu chỉnh được chủ dự án đồng ý; không tự điền từ
  fixture. Hiệu chỉnh PC không thay hiệu chỉnh A06. Tệp ví dụ trong
  `tests/fixtures/android-a4-calibrated/` hoàn toàn giả, không cấp GO.
- `ledger.json`, `before.json`, `after.json`, `go.json`: đúng whitelist/schema
  của a3_doi_soat; toàn bộ request/run, pending/unknown giữ tiền. Cap1000,
  max_requests theo plan; cùng ngày, cents gốc×rate Decimal. Lead xác nhận
  cùng key, PC HOLD, đã drain/usage cập nhật. JSON không tự chứng minh key/EOF.

## Lệnh sau khi dữ liệu đã có

```sh
python -m bench.android_a4 \
 --rubric "$RUN/rubric.json" --conversation "$RUN/conversation.json" \
 --mapping "$RUN/mapping.json" --review "$RUN/review.json" \
 --wer "$RUN/wer.json" --timing "$RUN/timing.json" \
 --calibration "$RUN/calibration.json" \
 --ledger "$RUN/ledger.json" --before "$RUN/usage-before.json" \
 --after "$RUN/usage-after.json" --go "$RUN/go.json" --out "$RUN/a4-result.json"
```

Lần đầu có thể bỏ --review/--timing để lập phiếu, nhưng output mới bằng O_EXCL;
lần chấm tiếp chọn đường output khác, không ghi đè bằng chứng. stdout chỉ trạng
thái, lỗi chỉ tên lớp; report không text/câu nói, có SHA và mã ca.
Exit0 = đủ năm ngưỡng theo tệp đã xác nhận,3 = FAIL/chưa đủ,2 = BLOCKED input.
`full_a4_acceptance=UNASSESSED` luôn giữ vì riêng tư/điều khiển P01–P08 và số đo
thiết bị phải do lead/người nghiệm thu kiểm riêng. Không chạy trả tiền từ lệnh này.

## Kiểm CPU

```sh
CUDA_VISIBLE_DEVICES= .venv/bin/python -m pytest -q \
 tests/test_android_a4.py tests/test_android_a4_calibrated.py tests/test_android_a4_frame.py
```

Đã kiểm trên nền26167462 sau cổng ảnh22:23:42 PASS +4 subtest, không skip; module đối soát mặc
định, không biến QA_A4_RECONCILE_MODULE. Biến này chỉ dành review nền cũ trước
khi brain ghép; không lấy đường module Python từ tệp trao đổi hoặc nguồn không
tin cậy.
Fixture được stage vào thư mục QA mới và chmod600 cho kiểm CLI; không sửa quyền
file thật hoặc gọi adb. Test không chứng minh A06/TLS/ảnh/giọng thật đã đạt.

## Nguồn hiệu chỉnh cổng ảnh

Lead22:23 báo hiệu chỉnh A06 trên APK24d8865e, log
`bench/results/a4-hieu-chinh-20261024-2222.log`: khung sau vẽ khớp1, nearest
đúng/hoa0; gap nhỏ nhất0,00039931. Đó là bằng chứng lead cung cấp, QA chưa chạy
thiết bị hoặc tự chấm lại log này. Lead báo G03/G04/G10 còn thiếu khung hợp lệ,
đang cho làm lại; tool không tự điền bằng chứng cho ba ca đó.

Fixture pixel trong tests/fixtures/android-a4 là số GIẢ để kiểm quy tắc, không
phải sao lưu log thật hoặc xác nhận cả15ca đã hiệu chỉnh. Không thay các báo cáo
mô phỏng lịch sử dùng300ms; chốt22:23 này thay điều kiện tuổi khung cho A4 mới.

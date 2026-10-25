# L-63 — runner Q7/Q8, phạm vi CPU giả

Nền kế hoạch: `3343b45`, QA `b123e9d`; lead cho cài mã lúc 08:48/08:54
ngày 25/10. Đây là ứng viên để review, chưa có GO chạy thật. HOLD GPU/key
trong lúc A06 chạy A4 vẫn có hiệu lực.

## Manifest và đường chạy

- `t570_cli --prepare --study q7`: đúng L02, thứ tự B/A như run3; mỗi arm
  có prelude và đích, không mồi LLM. Tổng 4 payload, 932đ/run, 468đ/arm.
- `--study q8`: B / BC / BCH, cùng câu dặn B; BC bật cache, BCH bật cache
  và `stt_hint_ms=250`. Mỗi điều kiện có 1 mồi D02:key, 3 prelude và 20
  đích Enter. Tổng 72 payload. Trần 1.000đ/điều kiện, 3.000đ/run.
- Số payload của lịch không bảo đảm số POST thật: revision soạn sẵn có thể
  tạo thêm attempt dù hedge tắt. Mọi attempt vẫn phải giữ chỗ qua cùng quỹ;
  bảng cận trên một primary/payload không phải lời hứa chạy đủ dưới trần.
- Lịch, caps, điều kiện, prefix prompt, fixture, mã và đường output/fence
  đều nằm trong plan/SHA. `--study` chỉ có ở bước chuẩn bị; lúc chạy lấy
  điều kiện từ plan đã duyệt. Đổi manifest rồi tự tính lại SHA vẫn bị kiểm
  lịch/điều kiện đóng từ chối.
- Không đổi TOML sản phẩm. RAM harness vẫn VieNeu-only, hedge OFF, history
  nguyên trạng, observe/memory/voice_commands OFF, phẩy 25/any_comma=false.
  Q8 giữ early-STT 450ms và shared_lock=false; chỉ BCH đổi hint thành 250ms.
- Dùng lại GO JSON/SHA công bố, cổng giá chuẩn hoá và raw SHA provenance,
  slot chung, parent/child, fence riêng, readiness/GPU guard, drain, settle
  0/30/120 và chính sách provider_error thứ ba. Không retry hoặc tự nhả slot.

## Cache và metadata

Prefix được lấy từ catalog B **trước khi tạo AsyncProvider** cho BC/BCH;
không lấy prefix A rồi đổi catalog sau. Mỗi request kiểm prefix khớp system,
ghi SHA/độ dài prefix, condition và hint_ms. Chỉ system/profile có marker;
history/ảnh/câu hỏi vẫn sau breakpoint. B không có marker. Giá giữ chỗ vẫn
theo cận trên chưa trúng cache; usage thật mới cho biết cacheRead/cacheWrite.

Voice factory của mỗi điều kiện dùng bản sao cấu hình riêng và cùng model/
worker/socket đã nạp; không reload model giữa điều kiện. Binding kiểm hint
và shared_lock thực tế. Metadata chấp nhận `stt_source=hint` và trường bool
`stt_hint_used`, gắn theo SID/turn/condition gốc kể cả khi event đến muộn.
Producer không gửi hint giữ đúng shape bốn trường cũ.

## Kiểm chứng và giới hạn

`test_t570_full_schedule.py` chạy qua entrypoint, adapter QA, frame/pause/
resume, history, BrainSession, AsyncProvider, SQLite, SpeechStream và ACK.
HTTP SSE, câu nói/STT, PCM VieNeu, health/GPU và usage đều giả; không mở cổng.
Ba lịch là 69 lượt cũ, Q7 đủ 4 payload và Q8 đủ 72 payload. L02 kiểm ACK tạm
dừng nhìn trước đổi cửa sổ cục bộ, không gửi ảnh B; L03 kiểm nối lại cùng SID.
Q8 kiểm marker cache, prefix B và cấu hình hint từng condition.

Lệnh audit: `CUDA_VISIBLE_DEVICES= PYTHONDONTWRITEBYTECODE=1
/home/duckcy/work/live-assistant/.venv/bin/python -m
server.brain.reviews.check_l63_runner_offline` (viết liền một dòng).
Audit chặn socket và mở key/data thật; kết quả ở `.review-l63-runner/`.
Không lấy thời gian fake làm số latency; không suy cache hit thật hoặc
Whisper dùng lại hint thật từ fixture phát event hint.

Q8 xuất ba so sánh BC−B, BCH−BC, BCH−B. Chỉ thống kê cặp DONE đủ timing và
được review setup/history/provenance; báo rõ FAILED/UNRUN và mẫu bị loại.
`latency_gate=null`, chất lượng chưa chấm, không tự nghiệm thu GĐ3. TTS_OUT
vẫn là mốc máy chủ/ACK giả, không phải thời gian loa thật. Q7 chỉ bù L02,
không sửa điểm run3 hay ghép thay dữ liệu lịch sử.

Sau QA và lead gộp mới lập plan/GO theo HEAD đóng băng, giá và đường ra mới.
Q8 cận trên lịch có thể vượt 1.000đ/điều kiện: guard được phép dừng/UNRUN;
không rút history, không thêm tiền hoặc tăng số mẫu tự động.

## Kết quả owner ngày 25/10, chưa phải QA

- Toàn brain: **729 passed + 3163 subtests, 1 failed**, 263,37s; audit `[]`.
  Lỗi tại test vision cũ `test_no_ack_drops_cached_a_then_valid_unchanged_restores_image`:
  SQLite tạm báo `database is locked` ở `ledger.snapshot()` ngay lượt đầu.
  Chạy riêng: **1 passed**, 0,65s. Chưa xác định gốc; không sửa ledger hoặc
  test vision và không gọi toàn bộ suite là xanh.
- Cả ba lịch fake đã hoàn tất: 69 cũ; Q7 4 payload/2 đích; Q8 72 payload/
  60 đích. Cổng drain sạch, reserved/unknown bằng 0, settle 0/30/120, tiền
  fixture khớp. Không retry, không ảnh B sau pause L02.
- File test L63 gồm 12 ca: manifest/caps, không vay quỹ condition, high-water,
  unknown, metadata hint/shape cũ, slot/restore ba owner, thống kê có loại
  FAILED, cấu hình voice riêng, prefix/hint sai bị chặn trước request.
- Hai lần kiểm trước có lỗi helper audit (dir_fd và HOME giả), đã sửa; không
  coi các lần đó là bằng chứng product FAIL hay full PASS. Một lần dừng sớm
  để sửa import/patch fixture mới trước khi chạy lại; không nới guard.
- Chứng cứ: `reviews/L63-RUNNER-EVIDENCE.json`, `reviews/l63-runner/` gồm
  ba summary fake và traceback/recheck của ca SQLite. JSON có SHA source
  đã thử; các số thời gian giả không dùng để nghiệm thu.

## Hồi quy iterator giả sau báo sớm của QA

QA trên `e9d6bc5` hoàn tất Q7/Q8 nhưng lịch 69 dừng tại L09A. Artifact
`.worktrees/la-qa/.scratch/l63-e2e/legacy69/result.json` ghi
`reader_error=TimeoutError`; attempt `9af3f497-31b8-4c6d-a215-15ba2295ffeb`
không có attempt_start, kết thúc `cancelled_before_send` sau 3001,115ms.
Khoản unknown 21,33625đ được giữ; đây là tiền giả, không phải phí thật.

IteratorSocket đã kế thừa timeout chờ tin 3s của MemorySocket unit. Reader
WebSocket thật không có timeout idle này: adapter giữ deadline ca 120s,
test toàn lịch giữ deadline 180s. Sửa **chỉ iterator fixture** để chờ tin
đến hoặc bị huỷ, giữ nguyên timeout của các unit dùng MemorySocket.
Không sửa admission, ledger, deadline sản phẩm hay xử lý unknown.

Hồi quy CPU nhỏ `IteratorSocketTests`: trước sửa **1 fail / 1 pass**;
sau sửa **2 pass, 0,27s**. Ca âm chặn mọi wait_for trong iterator, kiểm
reader vẫn chờ trước tin; ca còn lại kiểm huỷ, binary và packet sai.
Không sleep 3s, không chạy lại lịch 69/toàn suite. Kết quả này xác nhận
fixture có timeout riêng không đúng đường đọc thật; **chưa chứng minh**
gốc giữ chỗ chậm, event loop/callback 1,98s hay lỗi SQLite trước đó.
Full PASS và kết luận regression vẫn chờ QA điều tra riêng.

## Tách lịch tích hợp dài khỏi suite mặc định (lead 09:54)

Trên nhánh `5889e1df`, đo riêng không tái hiện treo hơn 500s: lịch 69 mất
58,54s, Q7 mất 3,77s, Q8 mất 61,24s; cả file **5 pass / 123,76s**.
Adapter `bench/live_selftest.py::run_case` giữ sleep 0,5s trước hỏi và 0,2s
sau trả lời: 145 payload có ít nhất 101,5s chờ thật, chưa kể các bước khác.
Đây là test tích hợp toàn lịch có chủ ý giữ cadence adapter, không phải unit.

Ba test `FullScheduleTests` có marker `l63_schedule`, mặc định **SKIP có lý
do**. Bật bằng `--run-l63-schedules`; không giảm số lượt hoặc thay guard.
Hai test iterator và mọi unit policy/tiền/metadata vẫn chạy mặc định.
Helper `reviews.check_l63_runner_offline` luôn truyền cờ này, nên audit
toàn lịch vẫn kiểm đầy đủ. Lệnh chạy riêng:

```sh
CUDA_VISIBLE_DEVICES= PYTHONDONTWRITEBYTECODE=1 /home/duckcy/work/live-assistant/.venv/bin/python -m pytest -q -p no:cacheprovider --run-l63-schedules --durations=20 server/brain/test_t570_full_schedule.py
```

Kiểm sau sửa lựa chọn test: file mặc định **2 pass / 3 skip / 0,21s**;
Q7 opt-in **1 pass / 4,27s**; toàn brain mặc định **729 pass + 3163 subtests,
3 skip / 76,03s**. Không chạy lại hai lịch dài chỉ để lấy số xanh mới.

Giữ bằng chứng âm: lần toàn brain `-x` trước đó dừng ở observe cũ
`test_no_stuck_inference_from_live_assistant_page_interaction` (chờ fixture
2s; 320 pass + 276 subtests, 1 fail / 28,63s). Chưa rõ gốc; lần sau pass
không chứng minh lỗi đã sửa. Không đổi observe/ledger/timeout sản phẩm.
Việc tách lịch giải quyết phần chờ hơn hai phút đã đo được; **không khẳng
định giải thích toàn bộ lần treo >500s của lead** hoặc lỗi SQLite trước.
Log rút gọn, SHA và số đo ở `reviews/l63-slow-schedules/evidence.json`.

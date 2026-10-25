# Review runner L-63 Q7/Q8

Ghi báo cáo: 2026-10-25T09:38:44.100174+07:00

Cập nhật đợt điều tra bổ sung ngày25/10 lúc14:11: đã khép theo chốt lead với kết luận **“không tái hiện, chưa xác định holder”**, không sửa ledger/timeout và không tuyên bố fix gốc. Xem [báo cáo và toàn bộ giới hạn](SQLITE-LOCK-DIAGNOSIS.md); các nhận định “MỞ” phía dưới là trạng thái tại lần review09:38.

Pin chính `e9d6bc5e103b7e6ec70deeac17169bb8c76aa614`, cha plan `3343b45ed549db1dcbf38613334a7127f5d63813`; sửa iterator `5889e1dfead8de0e71d71643eb4af4b2c70998b8`. Checkout QA ghim riêng `/tmp/laqa-l63-runner-e9d6bc5` và `/tmp/laqa-l63-runner-5889e1d`. Theo lead09:20/09:29, ngày25/10/2026.

**ĐẠT phần mã L63/source và CPU tập trung của chuỗi e9d6bc5+5889e1d**; chưa thấy blocker mới trong phần lịch, prefix/hint, tiền/GO. Lỗi legacy69 do timeout riêng của iterator đã khép bằng lịch69 thật của fixture trên5889. **Điều tra SQLite vẫn MỞ**: chưa tái hiện hoặc xác định writer gây `database is locked` trong full suite owner. Không gọi toàn bộ brain xanh, không kết luận GO/runtime/GPU/thiết bị hoặc nghiệm thu.

## Lịch, cấu hình và cổng tiền

| Chỗ kiểm | Kết quả source/CPU |
|---|---|
| `t570_study.py:12–94` | Manifest đóng: Q7 đúng L02 B→A,2prelude/2đích/0mồi; Q8 đúng B/BC/BCH,20Enter×3+9prelude+3mồi. Strict bool/int, cap và lịch/condition phải khớp dù reseal SHA. |
| `t570_plan.py`, `t570_preflight.py` | Pin thêm module study, catalog/schedule/warmups/caps vào plan SHA. Preload gồm warmups+targets, prelude `previous-image:key` vẫn do API preload chung. Không nhận subset tuỳ ý ngoài Q7/Q8. |
| `t570_binding.py:19–72,134–198` | Prefix catalog B đi vào partial AsyncProvider **trước** RuntimeFactory tạo session/provider; thay catalog sau không làm provider lấy prefix A. Mỗi request kiểm prefix hợp system, lưu SHA/byte/condition/hint. Provider sai prefix bị chặn trước request. BC/BCH body có một marker, B không marker. |
| `t570_startup.py:88–141`, `t570_binding.py:107–132` | Config mới theo session, cùng supervisor/model đã load; hint0 cho Q7/B/BC,250 chỉ BCH; shared_lock=false. Binding kiểm giá trị thật trên voice session. Không mutate session cũ còn drain; hint sai chặn trước request. |
| `stt_metadata.py:8–58`, binding origin | Thêm source hint/bool hint_used có điều kiện, producer off giữ shape bốn trường. Origin giữ SID/arm cũ; cùng turn ở SID mới không ăn event cũ; conflict không được ghép số đẹp. `arm` là mã condition, không suy từ condition đang active. |
| `t570_budget.py:36–185`, approval/CLI/parent/slot | Q7 cap932/468; Q8 cap3000/1000 chỉ khi study hợp lệ. Một quỹ tổng/ngày/slot; không vay arm, không reset khi đổi condition. Request muộn giữ owner cũ, unknown chặn, exposure giữ high-water. Cap3000 không mở cho legacy A/B/T5.40. |
| `runner_t570.py:120–260` | Cổng admitted áp dụng chung trước/sau chọn condition, mồi/prelude/đích và sau drain+usage. Ba lỗi provider đếm toàn run, SID/turn dedup; không retry. ACK/connection/unknown/tiền vẫn dừng ngay trước request kế, không chờ đủ ba lỗi. |

TOML sản phẩm, `ledger.py`, `usage_estimation.py`, provider-error policy, finalizer, semantic-pricing helpers không đổi so3343. Hedge OFF, history4/12000 giữ, H5.5/max240, VieNeu-only/feature overrides RAM giữ. CLI True đã có từ nền; **không phải quyền chạy mới**: GO JSON/SHA công bố/ngày/ref/plan/pins/raw+semantic price/run_paths/slot vẫn bắt buộc. Plan/GO cũ không tự hợp lệ với study/code mới.

## Kết quả QA CPU

Không cộng các lần lặp thành một full-suite PASS; giữ riêng phạm vi và pin:

| Lần kiểm | Pin | Kết quả |
|---|---|---|
| Study+vision ban đầu | e9d6bc5 |17 PASS,3,83s |
| Ba lịch entrypoint/QA adapters/ASGI/SSE/TTS giả | e9d6bc5 | Q7/Q8 PASS; legacy69 FAIL, tổng2PASS/1FAIL80,81s; giữ nguyên artifact FAIL |
| Chính lịch69 sau iterator fix |5889e1d|1PASS59,93s;69POST giả/60đích+8prelude+1mồi; không patch driver trả row giả |
| Final focused: study,metadata,provider-policy,iterator,CLI-enabled |5889e1d|**52 PASS+7subtest**,14,02s; JUnit gộp thành59node, không gọi59test độc lập |
| Probe QA riêng:3mồi toàn run/ACK/connection/unknown/metadata muộn |5889e1d|5PASS1,62s |
| SQL trace và overlap tạm |5889e1d|7pytest PASS9,53s; gồm5vision gốc+1probe lặp40ca no_ack+1probe300reserve |

Mọi audit của các lần hợp lệ: `blocked_attempts=[]`. Không API/key/GPU/adb/socket/listener thật. Fake mic/STT, HTTP SSE, TTS, health và usage không phải bằng chứng hiệu năng/cache hit/hint reuse/loa thật.

| Lịch đã hoàn tất | Payload/POST giả | Mồi/prelude/đích | Tiền ledger=shop giả | Unknown/reserved/pending |
|---|---:|---|---:|---|
|69 cũ,5889|69|1/8/60|33,63750đ|0/0/[] |
|Q7,e9|4|0/2/2|1,95000đ|0/0/[] |
|Q8,e9|72|3/9/60|35,10000đ|0/0/[] |

Cả ba đường đã hoàn tất đều settle0/30/120 sau controller/voice close. Q7/Q8 L02 có ACK pause trước localB, không FRAME_IN B/không image đích; L03 giữ resume đúng SID/no-new-frame. Prefix/marker/hint trong body/config được assert; fixture phát hint event không chứng minh Whisper thật đã dùng lại kết quả.

## Legacy69 — lỗi đã khép theo đúng scope

Lần QA e9 dừng L09A sau4POST giả: `reader_error=TimeoutError`, attempt `9af3f497-31b8-4c6d-a215-15ba2295ffeb` không attempt_start, `cancelled_before_send` sau3001,115ms. Unknown21,33625đ giữ đúng; snapshot giả0/30/120 đủ, không ép unknown thành0. Guard dừng là hành vi an toàn, chưa phải bằng chứng mất tiền.

`test_t570_full_schedule.py` iterator đã kế thừa `MemorySocket.recv()` (`test_t570_entrypoint.py:53–57`) dùng `wait_for(outbox.get(),3)`. Reader thật của QA không có idle3s này; adapter120s/test180s vẫn có hạn.5889 chỉ đổi iterator fixture thành chờ event/cancel, thêm2unit; không sửa tiền hoặc deadline sản phẩm. Chính lịch69 trên5889 hoàn tất. Không dùng sửa này để giải thích ngược nguồn SQLite hay mọi callback1,98s.

## SQLite no_ack — chưa xác định gốc

Owner full brain báo729PASS+3163sub/1FAIL,263,37s; lỗi tại `test_vision_context.py:112` → `_finish/_send_cost` → `cost_tracker.snapshot` → `ledger.snapshot():136`, SELECT báo database locked. Lần riêng owner1PASS không xoá failure. QA không lặp full729 để tìm xanh.

Đã khoanh phạm vi: `test_session.py:80–85` tạo TemporaryDirectory/ledger riêng; vision kế thừa fixture này. Writer khả dĩ của chính fixture là LLM admission và FakeSpeech.synthesize TTS (`test_session.py:44–47`), không có bằng chứng ledger thật/A4 hoặc process khác giữ khoá. `ledger._connect():41–49` timeout5s, WAL lúc init, transaction context và finally close; reserve chuyển `_reserve` sang worker thread, còn snapshot đồng bộ. Không thấy handle/transaction cố ý giữ mở trong source này, chưa có witness thread/connection đang giữ lock ở lần full FAIL.

Trace40lần no_ack đúng source pin: **1280connection/5680operation**,0SQLite error,3thread; thao tác chậm nhất là close88,792ms. SELECT reader không chồng khoảng BEGIN→close của writer trong trace này, nên không lấy40PASS để chứng minh contention an toàn. Probe bổ sung thật trên DBtạm: **300reserve/6325snapshot**, mỗi reserve ở worker trong khi reader snapshot/yield;0error. Các con số này không tái hiện tải/lịch full suite, không chứng minh đã hết race.

Chưa có `sqlite_errorcode/name` hay trace các connection của đúng lần FAIL; **không đủ chứng cứ gọi tên writer gây khoá**. Giữ investigation mở, cung cấp probe/trace để dùng cho bước điều tra tiếp nếu lead giao. Không tăng busy_timeout, retry đọc, đổi ledger/admission, xoá DB hoặc sửa test vision để che lỗi.

## Giới hạn báo cáo và cách tái lập

Q8 analysis hiện xuất ba contrast trên cặp DONE/đủ timing **đã review provenance**; mặc định thiếu review thì eligible0/null, không phải đo được0ms. Không lấy `within_3500` của cohort paired làm tỷ lệ tất cả DONE độc lập. Báo thêm số mẫu/cặp/triple thiếu khi chấm, giữ quality UNASSESSED/latency_gate=null; P/Q/R protocol và GO riêng còn phải ghim. Không chọn B/cache/hint mặc định từ fake pass.

Một batch probe QA mới ban đầu bị pytest chọn `tests/pytest.ini` ở worktree QA (`pythonpath=..`) và import mã cũ:5FAIL/22PASS+7sub. **Loại cả batch đó khỏi kết quả candidate.** Một lần assert import tiếp theo cũng chặn đúng trước test. Guard cuối ghim `-c <peer>/pytest.ini`, importlib mode và probe tự assert đường module==peer; số5PASS/7PASS ở bảng là các lần sau khi sửa guard. SQL trace sơ bộ trước đó cũng không được dùng; bundle chỉ giữ trace pin đúng.

Lệnh mẫu từ worktree QA, không cấp GO:

```sh
CUDA_VISIBLE_DEVICES= PYTHONDONTWRITEBYTECODE=1 \
 /home/duckcy/work/live-assistant/.venv/bin/python \
 tests/fixtures/l63-runner-review/cpu_guard.py /tmp/laqa-l63-runner-5889e1d \
 -q -p no:cacheprovider server/brain/test_t570_study.py \
 server/brain/test_stt_metadata.py server/brain/test_t570_provider_policy.py \
 server/brain/test_t570_full_schedule.py::IteratorSocketTests server/brain/test_t570_cli_enabled.py
```

Evidence: `bench/results/l63-runner-review/summary.json`, gzip raw fixture reports/JUnit/trace và SHA256.json; probes ở `tests/fixtures/l63-runner-review/`. Raw đầy đủ còn ở owned `.scratch/l63-*`; không đổi artifact owner. Chỉ kết luận mã L63/fixture và các kiểm nêu trên; lỗi SQLite full suite vẫn mở, A4 dừng theo L-64 được ghi báo cáo riêng.

Probe riêng dùng tên `qa_conditions.py`/`qa_sqlite_trace.py`, chỉ chạy bằng pytest explicit qua CPU guard; không tự collect trong full suite thông thường. Đổi tên sau lần đo, bytes code không đổi; JUnit vẫn giữ tên file tại lúc chạy.

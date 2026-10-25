# Census brain lô 5 — chờ đúng tín hiệu fixture

Nền `2ba116c993235b0201458caf37318e11ad914e0e`, nhánh `la-brain-waits-lot5`. Rà đủ năm file còn lại trong census voice; không sửa 16 file thuộc lô 1–4. Không đổi code sản phẩm, ledger, deadline hoặc nhịp byte giả.

| File sau sửa | Xử lý |
|---|---|
| `test_runtime.py:84` | Ca cancel/drain dùng `ManualTimers`, đợi primary admission và timer hedge đã đăng ký rồi tiến 41 ms; đợi `two_active` trước cancel. Giữ hedge40ms, tổng400ms, provider10s và mọi phép kiểm tiền. Outer10s chỉ chống fixture treo; lỗi barrier vẫn cancel/gather task. |
| `test_runtime.py:181` | `HangingStream.reading` báo đã đọc ping và đang chờ byte; ca cancel đợi tín hiệu thay sleep10ms. `finally` cancel/gather reader và đóng generator cả khi barrier lỗi. Giữ pause byte10s. |
| `test_session.py:252` | Ca âm đầu đợi chính `_watch_audio` kết thúc sau cancel/notice thay sleep5ms; giữ final_audio_timeout30ms. |
| `test_session.py:271` | Ca promote không reset hạn dùng clock thủ công: đợi hạn chữ400ms đã đăng ký, tiến100ms, promote, tiến301ms. Phải hết ở hạn gốc400ms, chưa tới500ms nếu bị đặt lại. Giữ nguyên assertion và release/settle cuối ca. |
| `test_after_text_deadline.py:22` | Giữ polling1ms có predicate + outer30s; nhường CPU cho SQLite worker, không làm ManualTimers tiến. Chỉ thêm chú thích census. |
| `test_fallback.py:24` | Giữ polling1ms + outer10s/ManualTimers; không biến thành busy-loop hoặc nới deadline. Chỉ chú thích. |
| `test_t570_full_schedule.py:162` | Giữ nhịp mic giả polling queue1ms và outer180s, bốn lịch dài vẫn opt-in. Chỉ chú thích; không chạy lại lịch/API. |

Checker `check_waits_lot5.py` so AST: **326 assertion** giữ nguyên; mọi call `Policy`/`SessionPolicy`/`replace` nguyên. Ba file chỉ chú thích có toàn AST bằng nền. 16 file loại trừ được ghim trong checker.

Phản ví dụ CPU: gọi chính ca promote mới hai lần trên fixture. Bản đúng qua hai bước `.1/.301` và đạt; giả lập timer bị dời `.4 → .5` đi qua cả hai bước nhưng bị watchdog chặn. Không nhận timeout trước admission là kết quả âm hợp lệ. Tài nguyên fixture đều đóng trong finally. Không sửa engine để chạy probe.

## Kết quả

| Kiểm | Kết quả |
|---|---|
| Tập trung | 65 PASS +21 subtest, 4 skip; 4,41s |
| Brain thường trên cây bất biến | 787 PASS +3194 subtest, 4 skip; 121,20s |
| Brain dưới tải 2 worker/4 CPU chung | 787 PASS +3194 subtest, 4 skip; 147,78s |

Audit cả hai suite cuối `blocked_attempts=[]`. Hai worker còn sống hết suite, mỗi worker dùng khoảng148s CPU, đã terminate/wait exit0; không kill cưỡng bức. Bốn skip là lịch dài có sẵn, không thêm skip để né lỗi.

**Giữ lỗi lượt thường ban đầu:** 786 PASS/1 FAIL, 156,17s, `EntryTests.test_health_lost_after_server_blocks_before_usage` báo `source_code_changed_since_plan`. Owner tạo checker `.py` lúc14:23:09 trong lúc suite đang ghim nguồn; cổng kiểm nguồn bắt thay đổi. Đã báo lead, giữ log/XML lỗi, đóng băng mã rồi chạy lại lượt thường duy nhất ở bảng trên. Không nhận lỗi này là flake SQLite hoặc sản phẩm, không bỏ log đỏ. Không chỉnh production hay guard để lấy xanh.

`waits-lot5/summary.json`, manifest, log/JUnit nén và source probe ghim đủ bằng chứng. Checker/controller đã tồn tại trước lượt tải và lượt thường cuối; không đổi code trong hai lượt đó.

Lệnh:

```sh
CUDA_VISIBLE_DEVICES= PYTHONDONTWRITEBYTECODE=1 /home/duckcy/work/live-assistant/.venv/bin/python server/brain/reviews/check_waits_lot5.py /tmp/lot5-source-new.json
CUDA_VISIBLE_DEVICES= PYTHONDONTWRITEBYTECODE=1 /home/duckcy/work/live-assistant/.venv/bin/python server/brain/reviews/run_waits_lot5.py /tmp/lot5-full-new
```

Lượt tải có hai worker tính số do controller tạo, cùng affinity 4 CPU với pytest; luôn terminate/wait trong finally. Audit chỉ áp cho tiến trình pytest (key/data thật/socket), không tuyên bố audit toàn hệ điều hành. Không GPU/API/adb/model/key thật, không coi suite dưới tải là đo latency sản phẩm hay bằng chứng toàn bộ repo hết flake.

## Bổ sung watchdog probe sau review QA

QA tái hiện helper patch1s hết trước admission (`steps=[]`), không phải test chính10s. Helper nay dùng10s như fixture; giữ nguyên điều kiện phải qua cả advance100/301ms để công nhận phản ví dụ. Chạy lại riêng checker: hai ca đạt,326 assertion/policy nguyên. Không chạy lại suite; kết quả/log cũ giữ nguyên. Evidence mới `waits-lot5/source-probe-10s.json`; không thay source-probe lịch sử.

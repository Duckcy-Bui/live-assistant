# Điều tra SQLite L63 — đã khép đợt chẩn đoán

Theo lead ngày 25/10/2026: chỉ chẩn đoán, không sửa peer/ledger/timeout, không API/GPU/adb. Lần lỗi gốc ở pin `e9d6bc5e103b7e6ec70deeac17169bb8c76aa614`; main đối chiếu `2b5ace4bd850e7c01c76a87005b830038c9d7d5c`. Theo chốt lead14:01, sau đúng một full pin cũ thì dừng.

**Kết luận: không tái hiện, chưa xác định holder. Đợt điều tra đã khép; không tuyên bố đã sửa lỗi SQLite.** Lượt cuối hoàn tất14:11, không chạy lại. Không có bằng chứng test khác hoặc process khác giữ khóa ghi trên DB của ca vision gốc.

Đã hoàn tất 250 lần thực thi test vision nguyên nguồn: 50 pin cũ thường, 100 pin cũ dưới tải và 100 main dưới tải. Trace 6.000 kết nối/250 DB tạm riêng; không lỗi SQLite, không kết nối còn mở sau các ca. SQLite `_connect`, observe/memory accounting và file vision không đổi giữa hai pin; fixture SessionTests đã đổi chờ sự kiện nên không coi hai full suite hoàn toàn tương đương.

20 ca barrier giữ transaction reserve thật đang mở, hủy caller rồi đọc snapshot trên WAL đều PASS; callback giữ unknown đủ reserve hoặc final 0 của hedge chưa gửi. 6.000 snapshot đua writer ghi thật/đóng kết nối (3.000 không keeper + 3.000 có keeper control) không BUSY. Keeper chỉ là control, không đề xuất đổi runtime. Control nhân tạo EXCLUSIVE giữ kết nối tạo được SQLITE_BUSY/code5 sau5,004s và đọc lại PASS sau đóng; sản phẩm không đặt chế độ này, không dùng control làm lời giải thích lỗi gốc.

Lượt full main phụ: một lượt bị dừng do guard QA nhận nhầm `data` với dir_fd; lượt sửa guard chạm watchdog600s trước vision, chưa hoàn tất. Không dùng chúng làm verdict full suite/SQLite0. Hai timeout mới quan sát là money_pipeline qua helper final3s và observe provider1s; lead xác nhận thuộc lô frontend sửa, QA không đuổi tiếp. Raw và lỗi guard giữ nguyên.

## Full pin lịch sử cuối — không tái hiện

Chạy nguyên bộ `server/brain` trên e9d6bc5, có cả ba lịch L63 giả (khác main hiện tại mặc định skip), `CUDA_VISIBLE_DEVICES=`, `-m 'not gpu'`. Một worker số học cùng hai core10–11:348,69CPU-s, còn sống tới cuối suite; parent đã terminate+wait, exit−15. Python test đã thoát; không còn process QA của lượt này.

| Kiểm | Kết quả |
|---|---|
| Pytest full lịch sử | **727 PASS, 3 FAIL, 3.141 subtest PASS / 358,85s**; không gọi full suite xanh |
| Ba FAIL | Logger QA ghi node report bằng `Path.open` trong lúc ba test no-I/O đang mock chính `Path.open`: `test_config::test_dedicated_key_only_for_brain_tts_and_nested_paths_without_reading`; `test_credentials::test_exact_two_paths_only_for_brain_and_defaults_unchanged`; `test_model_catalog::test_stat_only_and_missing_empty_directory`. Không phải lỗi peer/SQLite; raw giữ nguyên, không chạy lại. 22 subtest ít hơn owner vì các ca bị logger cắt sớm. |
| SQL metadata | **18.957 kết nối,90.455 thao tác,542 đường DB**,0 lỗi ở execute/context/close đã instrument; audit parent `blocked_attempts=[]` |
| Ca vision gốc | `VisionContextTests::test_no_ack_drops_cached_a_then_valid_unchanged_restores_image`: setup/call/teardown PASS; call0,196s; đúng32 kết nối của DB riêng, tất cả explicit close |
| Dùng chung DB giữa test |0 đường DB có nhiều node test trong trace parent. Đây không phải census các process ngoài lượt test. |
| Vòng đời kết nối |18.802 explicit close;155 kết nối không close rõ ràng mà tới callback GC, trạng thái transaction cuối đều false;0 wrapper còn sống khi tổng kết. Không lấy callback GC làm phép đo riêng thời điểm đóng FD SQLite. |

Trace chỉ lưu kiểu SQL/caller/thread/PID/đường DB tạm, không giá trị bind/nội dung hội thoại. Audit không kế thừa sang subprocess; source subprocess của bộ cũ chỉ thấy Git/Node replay/FIFO fixture/mocks, không thấy nhánh dùng DB vision ở process khác. Không dùng kết quả này chứng minh mọi tải hoặc mọi process đều an toàn.

## Đường ghi và vòng đời source

`ledger.py:46–53` mở `sqlite3.connect(path,timeout=5)`, commit/rollback qua context và **close trong finally**. Constructor đặt WAL; controls đọc được `journal_mode=wal`, `busy_timeout=5000`, `locking_mode=normal`. Không tìm thấy source bật shared cache, locking_mode exclusive hoặc đổi rollback journal trong các bộ đã rà.

- LLM/TTS admission: `reserve_with_reason`→`asyncio.to_thread(_reserve)` (`ledger.py:64–99`); `_reserve` giữ BEGIN IMMEDIATE tới commit/close. Không await trong transaction đồng bộ.
- Settle/tag/unknown: `ledger.py:101–131` ghi đồng bộ bằng cùng `_connect`; callback admission bị hủy ở :74–78 chỉ chạy settle/mark_unknown khi worker trả về. Dấu callback trong log cũ chưa chứng minh nó là holder lúc SELECT lỗi.
- Writer của fixture vision: `test_session.py:44–47` FakeSpeech.synthesize reserve TTS rồi settle/emit cost; `SessionTests.setUp` tại :80–85 tạo TemporaryDirectory riêng. SID fixture giống nhau không có nghĩa cùng đường DB.
- Reader lỗi gốc: `BrainSession._finish`→`_send_cost`→`CostTracker.snapshot`→`BudgetLedger.snapshot` (`ledger.py:133–136`). Log owner chỉ có thông báo `database is locked`, thiếu errorcode/name và connection/thread holder; cả task mất5,791s, không có thời gian riêng SELECT. Vì vậy không suy loại lock hay thủ phạm từ thông báo này.

Repeat250 ca không ghi nhận SELECT chồng BEGIN→commit của connection khác trong trace; không dùng250PASS để khẳng định đã ép tranh chấp. Barrier20 ca riêng xác nhận có transaction reserve chưa commit trong lúc snapshot đọc, cả hai nhánh cancel thường/hedge vẫn đúng tiền. Race ghi/close có barrier riêng. Tất cả là SQLite tạm; không sửa busy_timeout, không retry đọc hoặc hạ unknown.

## Điểm vệ sinh tìm được, chưa phải nguyên nhân khóa

155 GC-only nằm đúng ba chỗ:

| Source | Số kết nối trong lượt cuối | Ý nghĩa |
|---|---:|---|
| `t540_guards.py:24 ledger_admission` |111|Kết nối `mode=ro`, fetch xong; `with sqlite3.connect(...)` không explicit close |
| `t570_entrypoint.py:56 ledger_admission` |43|Tương tự, đọc reserved/amount; không transaction ghi còn mở trong trace |
| `test_observe_budget.py:151 test_legacy_requests_unknown_timestamp_are_not_free_hour` |1|Tạo DB legacy trong fixture riêng; context đã commit, chưa explicit close trước BudgetLedger mở lại |

Đề xuất riêng cho owner: dùng `contextlib.closing` hoặc try/finally close ở ba đường này để kết thúc handle trước dọn thư mục tạm. **Không gọi đây là fix gốc SQLite**, không quy các reader RO thành writer giữ khóa. Chưa thấy hai test dùng chung DB cần đổi tên/cô lập lại; nếu lần sau có witness shared-path thì mới tách tmp_path/TemporaryDirectory theo test/process, không dùng chung ledger mặc định.

## Bằng chứng và trạng thái dừng

`bench/results/sqlite-lock-diagnosis/final-summary.json` dẫn xuất số và đối chiếu ca gốc; raw JUnit/full stdout/nodes live/SQL error channel/connection states, ba trace repeat, controls, lỗi guard và các lượt chưa hoàn tất đều giữ nguyên bytes trong gzip, ghim `SHA256.json`. `source-inventory.json` ghim hai pin và vị trí source; `original-owner-failure.txt.gz` giữ artifact lỗi gốc từ Git, SHA `fc2f4720de1d0098d7e6a01f96b6109acd786aba2a1ab8e050d46a12531e07b0`.

Probes ở `tests/fixtures/sqlite-lock-diagnosis/` là mã chẩn đoán explicit, không tự collect như test thường. Không dùng các lượt invalid/incomplete làm full-suite verdict. Có dump stack120s và log ngay mỗi node/lỗi SQL trong lượt cuối. Source tracked của cả hai checkout peer không đổi; các thư mục fixture còn lại của batch guard lỗi giữ nguyên trong checkout QA tạm, không dọn dữ liệu người khác.

**DỪNG test sau lượt lịch sử cuối theo lead.** Không đuổi hai timeout frontend đang sửa, không chạy thêm để tìm xanh. Thiếu witness của đúng lần lỗi cũ nên không xác định được holder; đợt chẩn đoán đã hoàn tất ở kết luận giới hạn này.

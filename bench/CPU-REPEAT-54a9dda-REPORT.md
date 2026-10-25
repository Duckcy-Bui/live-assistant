# Hai lượt CPU trên main 54a9dda3

Ghim `54a9dda3070b8e7e30738b7ee75e4461a23e262f`; detached `/tmp/laqa-cpu-repeat-54a9dda`. Hai lượt tuần tự từ 11:38:38 đến 11:50:55 ngày 25/10/2026 (+07), không sửa code peer, không retry. **12/12 suite exit 0; không thấy PASS/FAIL/ERROR/SKIP đổi giữa hai lượt.** Mỗi lượt 2572 PASS + 4 SKIP + 3296 subtest PASS; voice thêm 4 deselected.

| Bộ | PASS mỗi lượt | Giây lượt 1 | Giây lượt 2 |
|---|---:|---:|---:|
| brain | 736 | 104.563 | 122.736 |
| app | 191 | 71.155 | 71.478 |
| voice | 647 | 137.998 | 143.238 |
| tests | 800 | 36.897 | 45.111 |
| ops | 105 | 0.615 | 0.615 |
| android-tools | 93 | 1.166 | 1.266 |

## Test vượt 10 giây

Ngưỡng là tổng setup+call+teardown của node, không cộng lại thời gian subtest lồng; cột dưới là hai lượt. Tất cả node này PASS/PASS.

| Node | Lượt 1 (s) | Lượt 2 (s) |
|---|---:|---:|
| `test_limits_runner.py::test_all_limits_send_correct_setup_and_server_drops_old_frame` | 24.526633 | 24.521323 |
| `server/voice/tests/test_bridge.py::test_barge_in_through_ws_full_duplex` | 16.292185 | 16.324891 |
| `server/voice/tests/test_vieneu_local.py::test_five_long_sentences_all_vieneu_zero_shop_calls` | 12.934532 | 12.944068 |
| `server/brain/test_usage_corrections.py::UsageCorrectionsTests::test_random_event_orders_never_reduce_exposure_or_admit_over_cap` | 12.807292 | 6.593087 |
| `server/voice/tests/test_stt_hint.py::test_bat_co_ban_tam_toi_brain_som_hon` | 11.971152 | 11.949608 |

Đọc nguồn của các node chậm:

- `tests/test_limits_runner.py:13`: chạy 10 ca + 2 prelude qua AppSession/WebSocket thật, brain/voice giả. Đây là test trong `tests/` đi qua `bench/live_selftest.py`; khoảng 24,52 s ổn định ở cả hai lượt, chưa thấy lỗi chập chờn.
- `server/voice/tests/test_bridge.py:118`: nói chen bằng PCM realtime và đường WebSocket; có chủ đích chờ theo thời gian thật.
- `server/voice/tests/test_vieneu_local.py:278`: worker **--fake/cpu**, 5 câu dài, fake RTF 0,6 và ACK phát realtime; không phải đo GPU/VieNeu thật.
- `server/brain/test_usage_corrections.py:108`: 64 seed × 40 sự kiện/SQLite/property, vẫn đủ coverage và PASS hai lượt. 12,81→6,59 s chỉ là dao động quan sát, không kết luận hồi quy hoặc nguồn khóa SQLite.
- `server/voice/tests/test_stt_hint.py:148`: hai nhánh on/off, PCM realtime + STT giả 300 ms, assertion chênh 120–320 ms. Test nhạy scheduler về mặt nguồn; hai lượt này chưa làm nó đổi kết quả.

## Đối chiếu và giới hạn

- `comparison.json` ghi 2576 node mỗi lượt, cùng inventory sau chuẩn hóa duy nhất nhóm `test_protocol.py::test_goi_sai_bi_tu_choi`. 6/8 tham số chứa timestamp `now_ms()` khi collect nên raw ID đổi dù kết quả không đổi: 12 raw ID missing/add, không phải 12 test lỗi. Checker giải mã packet, chỉ zero đúng 8 byte timestamp header [8:16], giữ các byte còn lại + mã lỗi bằng SHA256; 14 raw ID tổng thành 8 ID ổn định, không collision. Không chuẩn hóa test khác.
- Đếm outcome subtest theo parent; toàn bộ subtest hai lượt đều PASS, số lượng bằng nhau. Không cộng thời gian subtest vào parent lần hai.
- Brain mặc định bỏ đúng 3 FullScheduleTests opt-in dài; không thêm `--run-l63-schedules`. Voice skip một test resolve model offline vì checkout tách không có model. Đây không phải khẳng định máy không có model.
- `CUDA_VISIBLE_DEVICES=` cho tất cả, brain/app/voice `-m "not gpu"`, tests `not gpu and not live_api`; giữ cấu hình marker/asyncio của peer. Không chạy GPU/API/key thật/ADB/Firefox. Các fixture loopback/Unix socket và fake worker được phép, không rào cổng ephemeral.
- Audit mỗi pytest `blocked_attempts=[]`, chặn key/main data/remote network/adb thật trong tiến trình đó; không khẳng định audit hook tự truyền sang subprocess. Cây detached không có tracked diff sau hai lượt.
- Main đã tiến lên trong lúc đo; kết quả chỉ đúng pin 54a9dda3. Có công việc CPU khác của team, và review T5.80 nhỏ khoảng 3 s trong lượt 2; không benchmark máy cô lập, không gán nguyên nhân dao động thời gian.
- Phạm vi sáu bộ Python theo lệnh chuẩn lead; Node web/bench, JVM/Android build, 3 lịch fake dài và mọi runtime nghiệm thu không nằm trong hai lượt này. Chỉ hai lần chưa chứng minh không bao giờ flaky; SQLite no_ack/treo lịch sử vẫn OPEN nếu chưa có stack tái hiện.

Không sửa test/production của peer. Nếu cần rút smoke nhanh, đề xuất owner tách test realtime/property sang nhóm tích hợp rõ ràng, giữ coverage/assertion; chưa áp thay đổi.

## Tái lập và bằng chứng

`tests/fixtures/cpu-repeat-54a9dda/run_twice.py` ghi lệnh đủ, JSONL từng phase/subtest, JUnit và console vào `.scratch/cpu-repeat-54a9dda`; `compare.py` tính lại/đóng gói. Không tự chạy lại khi đã có thư mục kết quả (mkdir fail-closed). `bench/results/cpu-repeat-54a9dda/` giữ bản gzip nguyên byte + SHA256 compressed/raw, `comparison.json`, và summary. Kết quả lỗi từ comparator raw-ID đầu không phải lỗi pytest; đã hiệu chỉnh danh tính như mô tả, không chạy lại suite để làm xanh.

Đính chính checker sau khi đọc report subtest ở đợt săn: tên class thực là `SubtestReport`, khác chữ hoa so chuỗi cũ `SubTestReport`. Đã chuyển sang nhận diện `subtest is not None`, tính lại từ **raw cũ**, không chạy test mới. Kết luận, timing và comparison JSON không đổi:5node chậm/0outcome đổi/0subtest-count đổi (subtest duration trong raw bằng0). Bản console dẫn xuất và manifest gzip được cập nhật; raw JSONL/JUnit/stdout của12suite giữ nguyên SHA.

# Hai ca flake có tên — chưa tái hiện qua 20 lượt/ca dưới tải

Nguồn `adffde737d7adebc530cd86846a783ba05b39845` đúng ứng viên T6.5a; không sửa peer. Hai tiến trình brain+voice của QA chạy song song trên cùng CPU0; các lượt riêng cũng ghim đúng CPU0 (chỉ owned process). `CUDA_VISIBLE_DEVICES=`, `-m "not gpu" -rf`, guard key/main-data/remote/adb thật; không GPU/API/ADB.

| Ca | Lượt hợp lệ | FAIL | Call min–max |
|---|---:|---:|---:|
| `server/brain/test_fallback_metadata.py::MetadataTests::test_fallback_winner_resume_notice_catalog_and_no_direct_selection` | 20 | 0 | 0,108–0,267 s |
| `tests/test_voice_command_attacks.py::test_confusing_examples_real_session_side_effects[Đừng tạm dừng nghe]` | 20 | 0 | 0,076–1,217 s |

Giờ fallback20:12:06:25–12:06:59, chồng hoàn toàn lượt1 brain/voice đang chạy từ12:04:52. Ca command20 hợp lệ chạy trong lượt2 của đợt tải. Thời gian ở bảng là pytest call; summary JSON giữ cả process elapsed (import/collect/setup/teardown). Audit tất cả lượt hợp lệ `blocked_attempts=[]`. Source file fallback có blob `5081f3fb8ba599aa0cecd4fe582df3161845ea8e`, giống trên main pin `fa52b689` của các bộ đầy đủ.

Đọc nguồn thấy những chỗ phụ thuộc wall time, **chưa có traceback FAIL của lead để quy nguyên nhân**:

- `test_fallback_metadata.py:30–32` mượn `SessionTests.final`; `test_session.py:123` dùng `wait_for(shield(draft.task),3)` với timer thật; fixture provider trả ngay nhưng SQLite/thread scheduling vẫn thực. Timeout helper có thể hết trước task khi máy bận. Chưa tái hiện nên không khẳng định cùng lỗi FrameHint cũ hoặc đổi timeout.
- `tests/test_voice_command_attacks.py:49–55/68–70`: Rig.drain/final có nhiều wait_for 3 s; policy fixture ở92–93 có first-text2 s/total3 s, FakeProvider dùng delay0,001 s bằng giờ thật. Có thể lỗi ở guard theo thời gian hoặc assertion side effects khác; **không có bằng chứng để chọn một nguyên nhân**. Parser/metadata/tiền không được sửa hoặc nới guard.

Một lỗi setup QA đã loại: lượt đầu ca command dùng Unicode hiển thị, trong khi pytest ID escape `\u0110...`; cả20 invocation exit4/**0 test chạy**, không phải20 FAIL của test. Giữ stdout/XML của batch không hợp lệ riêng. Runner đã lấy/kiểm exact escaped ID bằng collect-only **1 test collected** trước20 lượt hợp lệ; không thay dữ liệu/nguồn để làm xanh.

Evidence nguyên stdout/JUnit/phase JSONL gzip + raw/compressed SHA ở `bench/results/focused-flakes-adffde7/`. Runner ở `tests/fixtures/fallback-flake-adffde7/run_twenty.py` và `tests/fixtures/command-flake-adffde7/run_twenty.py`; thư mục output đã tồn tại thì chặn, không tự ghi đè. Không lấy kết quả PASS để xóa lần FAIL lead đã quan sát, không chứng minh hết flaky. Đợt voice đầy đủ5 lượt là báo cáo khác, chưa gộp số này thành số suite hoặc nghiệm thu runtime.

# Săn flake dưới tải — 3 lượt đầy đủ, dừng theo ưu tiên Q11

Ghim main `fa52b689dd29609355415bb17f9ba92208857d90`, detached `/tmp/laqa-voice-flake-fa52b68`. Tree voice `03484a8ddce20fe6308d1643778c5457f4a81156` bằng cả ứng viên T5.81 `5edd4100`/`9311fcb3`. Không sửa code/test peer, không GPU/key/API/ADB. `CUDA_VISIBLE_DEVICES=`, voice chạy đúng `server/voice/tests -m 'not gpu' -rf`; brain chạy song song cùng CPU0 bằng affinity của **owned processes**, không thay affinity peer. Không bơm tải GPU.

| Lượt đầy đủ | Voice | Voice elapsed | Brain tải | Brain elapsed |
|---|---|---:|---|---:|
| 1 | 642PASS/1SKIP/4deselected |162,025s|759PASS/3SKIP/3180sub|204,040s|
| 2 | 642PASS/1SKIP/4deselected |161,049s|759PASS/3SKIP/3180sub|205,058s|
| 3 | 642PASS/1SKIP/4deselected |153,017s|758PASS/1FAIL/3SKIP/3180sub|171,023s|

**Chưa tái hiện flake voice trong 3 lượt đầy đủ (1926 PASS tổng), không chứng minh hết flaky.** Một skip là kiểm model offline trong checkout tách. Không có tên/traceback FAIL voice ban đầu của lead để khẳng định cùng lỗi.

FAIL quan sát thật ở brain lượt3: `server/brain/test_memory_runtime.py::MemoryTests::test_source_bounds_and_missing_ack_are_explicit`, call6,075371s. Trace ngắn:

```text
test_memory_runtime.py:178 result=await self.request('summarize')
test_memory_runtime.py:67 await wait_for(shield(task),3)
asyncio/tasks.py:519 -> TimeoutError
asyncio WARNING: MemoryController._run() ... took 3.140 seconds
```

Đây là wall3s của fixture; log cũng có callback reserve_memory1,309s. Có bằng chứng event loop chậm dưới tải, **chưa xác định SQLite/writer/root cause** và chưa chứng minh lỗi semantics/tiền sản phẩm. Đã báo lead/brain ngay; không retry xóa dấu FAIL.

Hai ca có tên lead bổ sung đã kiểm riêng20lượt/ca dưới cùng tải: fallback metadata20PASS, “Đừng tạm dừng nghe”20PASS; report/hash `73b3c2dd` ở `bench/FOCUSED-FLAKES-ADFFDE7-REPORT.md`. Không cộng chúng vào1926PASS voice suite. Batch selector Unicode không collect0test đã loại rõ.

## Lệnh dừng mới và lượt không đủ

Định chạy5lượt; lúc **12:16:51+07** lead yêu cầu dừng ngay để ưu tiên Q11. QA SIGSTOP parent owned để không mở lượt mới, SIGINT đúng2child owned đã kiểm cmdline/PPID, rồi SIGTERM parent trước SIGCONT sau khi cả2child đã exit/zombie.12:17:19 ps xác nhận3PID không còn; không đụng tiến trình người khác.

- Lượt4 voice báo604PASS/1skip rồi KeyboardInterrupt: **INTERRUPTED, không coi suitePASS hoặc flake**.
- Lượt4 brain nhận CancelledError ở property reserve do SIGINT; unittest subTest tiếp tục và tạo18`checkpoint_pending` assertion, tổng19subfailure. Giữ raw; đây là **batch bị ngắt có dấu signal**, loại khỏi thống kê flake tự nhiên, không giấu hoặc gọi full xanh.
- Lượt5 **UNRUN**. Không có5suite hoàn tất; yêu cầu dừng mới thay lệnh đủ5. Không chạy thêm sau dừng.

## Danh sách nguồn timeout ≤5giây — không chạy/sửa test

`wall-timeouts.csv`/`wall-timeouts.json` ở `bench/results/voice-flake-fa52b68/` ghi đầy đủ **file:dòng, hàm, lời gọi, biểu thức, giá trị và cách suy** cho130vị trí từ206module test/conftest Git tại pinfa52b689:

| Phạm vi | Số vị trí≤5s |
|---|---:|
| server/brain |59|
| server/voice/tests |13|
| server/app/tests |11|
| tests |47|

Phân loại109lời gọi asyncio wall rõ ràng +9subprocess timeout; **12helper/timer cần owner xác nhận**, không tự nhận timer giả thành wall thật. Một biểu thức động `server/brain/test_runtime.py:31 self.delays[index]` giữ riêng ở `wall-timeouts-unresolved.csv`, không suy là≤5. Parameter default được đánh dấu `parameter_default_only`, chưa chứng minh call nào dùng default. Source call có thể bị mock/skip/GPU hoặc ở fixture lưu trữ; AST không chứng minh được thực thi, không phải danh sách130test đã FAIL. Giữ SHA từng module để owner rà test-only sauQ11. Không liệt kê timeouts cấu hình sản phẩm như thể đều là fixture wall.

Các điểm đã có tín hiệu: `test_session.py:123`/fallback metadata mượn helper3s; `test_memory_runtime.py:67`3s đãFAIL; `tests/test_voice_command_attacks.py:49–55/68–70`3s và fixture policy2/3s. Không tự tăng hạn, bỏ guard, giảm coverage hoặc chuyển clock sản phẩm.

Evidence stdout/JSONL/JUnit của6job đầy đủ và2job bị ngắt, stoprecord, raw/compressed SHA ở cùng thư mục. `summary.json` tách partial19subfailure. `tests/fixtures/voice-flake-fa52b68/` chứa runner/guard/summarizer/source scanner. Audit những lượt ghi được đều[], không khẳng định hook tự truyền mọi subprocess. Không có test QA còn chạy hoặc sửa peer; mọi kết luận chỉ source/CPU, không nghiệm thu runtime.

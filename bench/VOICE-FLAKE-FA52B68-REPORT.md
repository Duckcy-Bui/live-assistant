# Săn flake dưới tải — báo cáo cuối

Pin `fa52b689dd29609355415bb17f9ba92208857d90`. CPU0 chung cho các tiến trình QA, `CUDA_VISIBLE_DEVICES=`, voice `-m 'not gpu' -rf`; không sửa peer, không GPU/API/key/ADB.

| Ca đã được báo thấy | Kiểm của QA | Kết luận |
|---|---|---|
| `test_fallback_metadata.py::MetadataTests::test_fallback_winner_resume_notice_catalog_and_no_direct_selection` | 20/20 PASS dưới tải | Chưa tái hiện. Helper `test_session.py:123` chờ wall 3 s; thiếu traceback FAIL của lead để khẳng định nguyên nhân. |
| `tests/test_voice_command_attacks.py::test_confusing_examples_real_session_side_effects[Đừng tạm dừng nghe]` | 20/20 PASS dưới tải | Chưa tái hiện. Rig dùng chờ wall 3 s; chưa đủ bằng chứng quy lỗi semantics/guard. |
| `test_memory_runtime.py::MemoryTests::test_source_bounds_and_missing_ack_are_explicit` | FAIL thật ở brain lượt 3, call 6,075 s | `:178 → request :67 → wait_for(shield(task),3) → TimeoutError`; log `_run()` giữ loop 3,140 s. |

Mẫu xác nhận là **fixture chờ wall 3 s có thể hết hạn khi máy bận**. Chưa chứng minh SQLite/writer là gốc hoặc sản phẩm sai. Hai ca đầu không được gọi là QA đã tái hiện; voice FAIL vô danh ban đầu vẫn chưa xác định tên.

Ba lượt voice đầy đủ đều **642 PASS / 1 SKIP / 4 deselected** (tổng 1926 PASS), không FAIL; brain hai lượt đầu 759 PASS, lượt 3 là 758 PASS / 1 FAIL (mỗi lượt 3 skip, 3180 subtest). Không suy hết flaky. Hai lượt 20/20 riêng không cộng vào số suite.

Đã dừng theo ưu tiên Q11 lúc 12:16:51+07:00: lượt 4 INTERRUPTED (voice 604 PASS trước SIGINT; brain có 19 subfailure sau CancelledError do tín hiệu, loại khỏi flake tự nhiên), lượt 5 UNRUN. 12:17:19 xác nhận mọi PID QA đã thoát. Không săn thêm.

Giữ nguyên raw stdout/JSONL/JUnit gzip, stop record, summary và SHA tại `bench/results/voice-flake-fa52b68/`; hai ca riêng ở `bench/FOCUSED-FLAKES-ADFFDE7-REPORT.md` (`73b3c2dd`). **Bỏ census timeout theo chốt lead mới**; T5.84/84b/84c do owner sửa test-only và QA review hash sau. Không sửa test/production peer trong đợt chẩn đoán này.

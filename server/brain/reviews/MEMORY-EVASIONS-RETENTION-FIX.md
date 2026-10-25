# E01–E04: xóa và hết hạn độc lập bộ lọc nội dung

Nền 684f0b2f; sửa P2 QA 7826553bd4420baba62c1da8144dcc7d5eeb6895, theo AM2/L-67. Chỉ thay `memory_store.py` và test PC; Kotlin, vector v1/v2/v3 và prompt không đổi.

`_record(..., for_removal=True)` vẫn kiểm JSON có giới hạn, schema ngoài, ID/tên tệp/hồ sơ, thời gian, scope, quyền/uid/nlink và O_NOFOLLOW. Đường này bỏ trường content khỏi kết quả, không chạy bộ lọc content. Chỉ delete, cleanup và prune dùng đường đó. list/get/previous/save vẫn lọc như trước; không hiển thị/gửi note unsafe. Không sửa timestamp hoặc nội dung note cũ.

Xóa vẫn cần xác nhận + epoch đúng, khóa flock, tăng epoch trước unlink, fsync và kiểm sau xóa. Tắt tính năng vẫn xóa/dọn được. TTL dùng expires_at hiện có (30 ngày); quota tối đa cũng đếm note bị bộ lọc chặn. Tệp sai metadata/symlink/hardlink/quyền/oversize vẫn không bị xóa. Note chưa quá hạn/chưa vượt quota không bị tự xóa chỉ vì bộ lọc mới.

## Kiểm CPU, kho tạm

- Trước sửa: test mới **5 FAIL / 10 PASS**, tái hiện hidden-note delete, expiry, quota và content parser bị gọi ở delete/cleanup.
- Sau sửa: **72 PASS + 168 subtest, 4,59 s**, audit `blocked_attempts=[]`. Gồm 15 ca mới và toàn bộ test memory_store/secret_labels/runtime/budget.
- Fixture legacy cùng nội dung giả của QA: CCCD fullwidth. Kiểm đọc bị chặn, byte giữ trước delete/TTL, safe sibling nguyên byte, epoch/listener, disabled, biên hết hạn, quota, malformed content, confirmation/stale epoch và 8 guard tệp/metadata.
- Lần gọi đầu suite sau sửa có tên file test không tồn tại nên collected 0/exit4; loại khỏi số PASS. Lệnh đúng bên dưới.

```sh
CUDA_VISIBLE_DEVICES= PYTHONDONTWRITEBYTECODE=1 /home/duckcy/work/live-assistant/.venv/bin/python -m server.brain.reviews.check_t584c_offline .scratch/retention-recheck server/brain/test_memory_unsafe_retention.py server/brain/test_memory_store.py server/brain/test_memory_secret_labels.py server/brain/test_memory_runtime.py server/brain/test_memory_budget.py
```

SHA log/JUnit/audit lưu ở `MEMORY-EVASIONS-RETENTION-EVIDENCE.json` (đường .scratch của worktree la-brain-memory-evasion). Không mở kho người dùng/API/GPU/adb. Chưa QA kiểm lại, chưa gộp main.

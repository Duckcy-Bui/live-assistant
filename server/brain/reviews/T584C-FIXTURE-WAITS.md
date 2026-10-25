# T5.84c — chờ fixture brain khi máy bận

ĐẠT kiểm CPU trên nền `7e4c3cc0e5ebc07ae2a1dc44078c8d64416e0d71`, nhánh `la-brain-t584c`. Chỉ sửa test và công cụ/bằng chứng kiểm test; không sửa code sản phẩm, config, admission, ledger hay tiền.

Lỗi đầu vào do QA báo: `test_source_bounds_and_missing_ack_are_explicit` chờ `shield(memory.task)` với wall 3 s nhưng ca mất 6,075 s dưới tải; metadata dự phòng dùng cùng hạn 3 s của `SessionTests.final`. Đây là bằng chứng hạn fixture quá ngắn; chưa đủ trace để kết luận SQLite bị khoá hoặc xác định nguồn chiếm CPU.

## Thay đổi

- `server/brain/test_session.py:46`: fake speech phát `end_called` đúng lúc `end()`. `draft_ready` (:122) chờ sự kiện của **đúng draft** hoặc task generation kết thúc; nếu generation lỗi trước `end`, assertion báo lỗi ngay. Sau đó chờ task TTS. Waiter sự kiện luôn được cancel/gather, kể cả khi fixture bị huỷ/quá hạn. Không polling 500 × 2 ms.
- `server/brain/test_session.py:139`: `final` chụp draft sau final rồi chờ task và TTS cùng lượt. Chốt chống treo `FIXTURE_TIMEOUT_S=10` (:21) thay wall 3 s; không đổi deadline nghiệp vụ. Teardown (:100) mở cổng provider giả trước close/drain và có cùng chốt chống treo. Những wait ngắn còn lại trong file dùng để chờ bắt đầu/hoàn tất fixture cũng dùng chốt này; các mốc hedge/chữ đầu/âm đầu đang kiểm vẫn giữ nguyên.
- `server/brain/test_memory_runtime.py:49`: engine của `MemoryTests` dùng `ManualTimers`: đây là ca kiểm nguồn, ACK, kho nhớ và tiền, không đo độ trễ. Helper request (:65) chờ task đã chụp và các task TTS dưới chốt 10 s. Các chờ `started`/memory completion khác cùng file dùng cùng chốt; không bỏ cancel/drain hoặc làm miễn phí request lỗi.
- `server/brain/test_fallback_metadata.py:41` và :139: cả engine bật/tắt dự phòng dùng `ManualTimers`; circuit/notice vẫn theo `FakeClock` và bước advance sẵn có. Teardown vẫn release/close/drain, được bọc chốt 10 s.

Giữ nguyên AST của **218 assertion trong thân test hiện có** (94 session, 86 memory, 38 metadata), không bỏ test hay thêm skip. Không sửa các clock/deadline sản phẩm. Đây là sửa các fixture được giao, không phải tăng đồng loạt mọi timeout trong repo.

## Kiểm chứng

| Lượt | Kết quả | Thời gian pytest |
|---|---|---:|
| Tập trung Session/Memory/fallback metadata/FrameHint | 58 pass + 11 subtest | 6,44 s |
| Toàn `server/brain`, lượt 1 | 759 pass + 3.180 subtest; 3 skip có sẵn | 149,00 s |
| Toàn `server/brain`, lượt 2 | 759 pass + 3.180 subtest; 3 skip có sẵn | 126,80 s |
| Toàn `server/brain`, có tải CPU | 759 pass + 3.180 subtest; 3 skip có sẵn | 322,77 s |

Lượt có tải: pytest và một tiến trình tính toán riêng cùng affinity `{11}`; tiến trình tải còn sống đến hết suite, dùng 188,64 s user + 0,09 s system CPU. Controller đã terminate và wait đúng tiến trình của mình (exit `-15`), không để tải chạy nền. Ba skip là ba lịch dài L63 đang opt-in, không phải skip mới. Không chạy app suite/GPU/adb/API/key thật.

Ba lượt chạy qua `check_t584c_offline.py`: audit trong tiến trình pytest chặn key ShopAIKey, data thật và socket I/O; `blocked_attempts=[]`. Audit này không được trình bày như audit toàn hệ điều hành/tiến trình con. Các tiến trình con do test tạo vẫn là fixture hiện có (git/CPU/FIFO), không chạy worker/model thật.

Sau suite chỉ sửa một **chú thích** để tránh suy diễn nguyên nhân SQLite; AST các file chạy không đổi. Evidence lưu SHA trước/sau và SHA AST. Lần dựng evidence đầu nhầm `tests` trong JUnit không gồm subtest; đã sửa bộ đếm thành 3.942 = 762 + 3.180, không chạy lại suite và không đổi XML.

Bằng chứng: `t584c/EVIDENCE.json`, `manifest.json`, ba log/JUnit nén, audit, thống kê tải và đối chiếu assertion. Raw giữ ở `/tmp/la-brain-t584c-evidence`. Ba lượt này không chứng minh không còn flake dưới mọi mức tải; không kết luận về độ trễ thật hay nguyên nhân SQLite của lỗi cũ.

## Chạy lại

Từ worktree cần kiểm (output mới, ngoài cây mã):

```bash
CUDA_VISIBLE_DEVICES= PYTHONDONTWRITEBYTECODE=1 \
  /home/duckcy/work/live-assistant/.venv/bin/python \
  -m server.brain.reviews.check_t584c_offline /tmp/t584c-run-moi
```

Lượt tải có script nguyên bản ở `t584c/run-under-load.py.txt` (đường dẫn của lần kiểm được ghim; đổi worktree/output trước khi tái dùng). Không cần chạy lại paid runner hoặc mở GO để kiểm patch này.

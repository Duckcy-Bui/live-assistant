# Hook /stt — hai P2 đã khép ở CPU

2026-10-24T11:38:23+07:00. Bản ghép riêng nền7447c95: app `a3f807e808f8721e2df729e0978c2ffd4396591c` + voice `7c1c381598a0ad605e42ca4fe28501bcda1bb817`, HEAD nguồn `cc242c4`. Không merge main.

P2-2 khép: `server/voice/usb_stt.py:316–331` bọc serve và đổi SystemExit thành RuntimeError ngay trong task; caller thu exception task và trả lỗi thường. Hook app bắt được, vẫn khởi động máy chủ chính. Chạy **nguyên probe** từ dd0aae3 với create_server giả ném OSError98: trước exit3, nay exit0 và có đủ `MAIN_LIFESPAN_READY`, `MAIN_LIFESPAN_STOPPED`; không còn unhandled task SystemExit.

P2-1 vẫn khép: kiểm lại 4 ca của brain (RuntimeError/actual task.cancel × stopper thường/lỗi) trên bản ghép. Stopper, poller, hub cleanup/cờoff/server_stop vẫn đúng; ngoại lệ gốc truyền ra.

**15 passed in 0.89s** =10hook owner +4probe brain +1test bind owner. Test không mở listener: TestClient ASGI, stopper giả, bind fake trong tiến trình con. Không token thật/model/GPU/API/ADB. Không lặp toàn voice hoặc smoke. Không có blocker mới trong hai diff sửa; kết luận phạm vi lifecycle/security CPU, chưa nghiệm thu USB/Android thật.

Nguồn tái hiện: `test_stt_hook_p1_review.py`, `stt_hook_bind_failure_probe.py`. Log/SHA ở `stt-bind-fixed-evidence.json`.

```sh
CUDA_VISIBLE_DEVICES= PYTHONDONTWRITEBYTECODE=1 /home/duckcy/work/live-assistant/.venv/bin/python -m server.brain.reviews.stt_hook_bind_failure_probe
CUDA_VISIBLE_DEVICES= PYTHONDONTWRITEBYTECODE=1 /home/duckcy/work/live-assistant/.venv/bin/python -m pytest -q -p no:cacheprovider server/app/tests/test_usb_stt_hook.py server/brain/reviews/test_stt_hook_p1_review.py server/voice/tests/test_usb_stt.py::test_bind_loi_la_loi_thuong_may_chu_chinh_song
```

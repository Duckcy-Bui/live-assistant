# Kiểm lại P2-1 hook /stt — ĐẠT CPU

2026-10-24T11:30:50+07:00. Pin `a3f807e808f8721e2df729e0978c2ffd4396591c`, nền main `7447c95` + hook `fad565c` + `3d45a55`. Báo cáo gốc `dd0aae3`.

P2-1 **khép**: `server/app/ws.py:600–624` đưa startup/yield vào try/finally; khi lỗi hoặc hủy task, đặt usb_stt_on=false, gọi stopper, hủy poller, tắt hub và ghi server_stop. Stopper ném RuntimeError chỉ ghi tên loại lỗi; vẫn dọn hub/poller và ngoại lệ gốc truyền ra.

**14 passed in 0.27s** = 10 ca owner + 4 ca độc lập. Probe brain dùng ValueError từ thân lifespan hoặc task.cancel() thật, kết hợp stopper bình thường/ném RuntimeError. Mỗi ca kiểm thứ tự start→stop→hub_shutdown đúng một lần, poller đã kết thúc (Event trong finally), cờ off, server_stop và không đưa chuỗi bí mật giả trong exception vào event. Không chỉ kiểm việc gửi yêu cầu cancel.

Test: `test_stt_hook_p1_review.py`; log `stt-hook-p1-tests.txt`; SHA/thời điểm ở `stt-hook-p1-evidence.json`.

```sh
CUDA_VISIBLE_DEVICES= PYTHONDONTWRITEBYTECODE=1 /home/duckcy/work/live-assistant/.venv/bin/python -m pytest -q -p no:cacheprovider server/app/tests/test_usb_stt_hook.py server/brain/reviews/test_stt_hook_p1_review.py
```

**P2-2 còn mở**, chờ voice sửa SystemExit từ task Uvicorn khi bind lỗi. Không kết luận toàn hook đạt. Chỉ CPU/fake/TestClient ASGI, không listener thật, GPU, API, ADB hay token thật; không merge main hoặc sửa production. Không kiểm lại smoke/Firefox hoặc nguồn riêng của tiến trình từng giữ 8771.

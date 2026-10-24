# Review hook /stt — CHƯA ĐẠT (2 P2)

2026-10-24T11:24:30+07:00. Nền `160d860`, hook `5f0c6da4252c6d6f6b802bf286950cd80fd934cb` ghép riêng thành `3e70545` trên nhánh review. Không merge main, không sửa mã production.

## P2-1 — lifespan thoát lỗi/hủy bỏ qua việc dừng /stt

`server/app/ws.py:608–620`: `yield` và cleanup nối tiếp, không có `try/finally`. Khi context lifespan thoát bằng `RuntimeError` hoặc `CancelledError`, stopper không được gọi, `hub.usb_stt_on` còn True. Listener phụ và poller có thể còn sống nếu event loop còn chạy. Đường thoát bình thường có gọi stopper đúng một lần.

Probe `test_exceptional_lifespan_leaks_stopper_reproduced` dùng stopper giả và hai loại lỗi, chốt `calls=[]`, health còn on; chính fixture dọn các task đã tạo để không rò sang ca khác. Đề nghị owner bọc lifespan bằng `try/finally`, bảo đảm dừng USB và cleanup hub/poller khi lỗi/hủy, kể cả stopper lỗi. Không nuốt cancellation như thành công.

## P2-2 — cổng phụ bận có thể làm chết máy chủ chính

`server/app/ws.py:601–607` chỉ bắt Exception. Starter thật `server/voice/usb_stt.py:316–320` đặt `server.serve()` trong task. Uvicorn của venv tại `server.py:192` gọi `sys.exit(STARTUP_FAILURE)` khi `loop.create_server` lỗi bind; `SystemExit(3)` thoát khỏi task và event loop trước khi caller xử lý như OSError. Test owner hiện giả lập hook ném OSError trực tiếp nên không đi qua đường này.

Probe riêng `stt_hook_bind_failure_probe.py` chạy hook/lifespan thật và Uvicorn thật trong tiến trình CPU con; chỉ vá `create_server` thành AsyncMock ném OSError98, token/prompts là giả. **Exit 3**, không có `MAIN_LIFESPAN_READY` hay `MAIN_LIFESPAN_STOPPED`. Không socket/token thật/GPU.

Đề nghị la-voice chuyển SystemExit thành lỗi thường NGAY trong coroutine bao `serve`, trước khi thoát task; app nhận lỗi thường và giữ `/health` sống với usb_stt off. Chỉ thêm catch SystemExit ở caller ngoài task không đủ. Giữ không chiếm signal của server chính. Cần ca hồi quy qua starter thật với bind giả lỗi, không chỉ starter giả.

## Phần đã kiểm đạt

- Mặc định tắt trong AppConfig và config; helper không gọi starter/token khi tắt.
- Helper bật mặc định port8771; đường gọi starter thật ghép `uvicorn.Config(host='127.0.0.1')` cố định, không lấy host tùy ý của usb config. Có cho đổi port hợp lệ theo thiết kế; mặc định8771, không bind LAN.
- Starter chạy asyncio task trong cùng process; hai wrapper Stt dùng chung `stt.get_model` cache theo model/device/compute_type. Probe đưa sentinel vào cache và chặn GPU load, cả hai nhận cùng object. Không chứng minh throughput GPU hay loại trừ nhận dạng đồng thời của nhiều wrapper.
- Shutdown bình thường dừng cùng task; sync/async stopper đều được owner kiểm.
- Hook lỗi start/stop chỉ ghi tên loại lỗi. Probe nhét chuỗi bí mật GIẢ vào exception, health event/log và `/health` không chứa chuỗi đó.
- Không thêm route `/stt` vào app chính; endpoint riêng vẫn theo review `2c64667`. Token thật chỉ do module voice đọc, hook không nhận/ghi giá trị token.

## Bằng chứng và giới hạn

Owner6 + độc lập5: **11 passed/0,33s**. Sau bổ sung ca CancelledError, độc lập6: **6 passed/0,67s**. Counterexample PASS nghĩa là tái hiện lỗi, không phải sản phẩm đạt. Bind probe exit3 là kết quả mong đợi của ca tái hiện. Log và SHA trong `stt-hook-review-evidence.json`.

```sh
CUDA_VISIBLE_DEVICES= PYTHONDONTWRITEBYTECODE=1 /home/duckcy/work/live-assistant/.venv/bin/python -m pytest -q -p no:cacheprovider server/app/tests/test_usb_stt_hook.py server/brain/reviews/test_stt_hook_review.py
CUDA_VISIBLE_DEVICES= PYTHONDONTWRITEBYTECODE=1 /home/duckcy/work/live-assistant/.venv/bin/python -m server.brain.reviews.stt_hook_bind_failure_probe
```

Chỉ CPU/mock/ASGI, không GPU/model thật, API, ADB, token thật hay listener. Không nghiệm thu USB/Android/bản máy chủ ghép. Chờ owner sửa hai điểm trước khi kết luận hook đạt.

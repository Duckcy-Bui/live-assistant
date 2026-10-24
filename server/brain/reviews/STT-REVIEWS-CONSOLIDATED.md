# Gộp review /stt và hồi quy trên main

Thời điểm: 2026-10-24T11:43:24+07:00. Nền: db9077e.

Gộp nguyên báo cáo/log lịch sử dd0aae3, 01daab0, d9cb143. Các log ghi lỗi trước sửa là bằng chứng lịch sử, không phải kết quả hiện tại. Không gộp lại code app/voice.

Đổi hai ca test_exceptional_lifespan_leaks_stopper_reproduced thành test_exceptional_lifespan_always_stops_usb: RuntimeError và CancelledError phải gọi stopper đúng một lần, usb_stt_on=false, vẫn truyền lỗi gốc. Nguồn lỗi cũ vẫn được ghim trong báo cáo dd0aae3; test thu thập bình thường không đòi lỗi còn tồn tại.

Kiểm CPU: `CUDA_VISIBLE_DEVICES= PYTHONDONTWRITEBYTECODE=1 /home/duckcy/work/live-assistant/.venv/bin/python -m pytest -q -p no:cacheprovider server/brain/reviews server/app/tests/test_usb_stt_hook.py` → **27 passed in 0.34s**. Bao gồm TOÀN BỘ test trong reviews/ của bản ghép và 10 test hook. Không listener thật, key, GPU, API hoặc adb; không nghiệm thu USB/Android thật.

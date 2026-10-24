# Kiểm lại bảo mật /stt — ĐẠT phạm vi CPU

Thời điểm: 2026-10-24T11:15:21+07:00. Pin `041e94b569229f8d9bdff47282b21fe9d048fcc9`.
Báo cáo trước: `10f92bb9395cb211e0127198e1d7673b8314d150` (hai P2, một thấp).
Không sửa nguồn voice; không có blocker mới trong diff được kiểm.

| Phát hiện trước | Kiểm nguồn và ca độc lập | Kết quả |
|---|---|---|
| P2 giới hạn text đếm ký tự | `usb_stt.py:290` kiểm UTF-8; JSON hợp lệ đúng 4096 byte được nhận, 4097 byte đóng 4400; ping khoảng 6 KB của ca cũ đóng 4400 | Khép |
| P2 audio rỗng/nhỏ và số khung không bị chặn | `usb_stt.py:257` chặn ngoài 640–8000 hoặc lẻ; kiểm 0/2/638/639/641/7999/8001/8002 và biên hợp lệ 640/642/7998/8000. `:210` chặn khung 1001, cho đúng 1000; kiểm riêng bộ đếm khi không cộng mẫu | Khép |
| Thấp proto bool/float | `usb_stt.py:237` đòi đúng int; True/False/1.0/'1'/null/0/2 bị chặn, 1 được nhận | Khép |

Tổng mẫu cộng dồn được kiểm với đồng hồ giả: đúng 320.000 mẫu (20 s âm/10 s thực) còn hợp lệ; vượt thì chặn; đúng biên 10 s còn tính, 10,001 s loại mẫu cũ, 21 s loại phần còn lại. Số mẫu và độ dài deque khớp sau mỗi bước. Nhánh xử lý endpoint trả ngay khi chạm giới hạn.

Kiểm lại không hồi quy: so token dùng `compare_digest`, Origin/Sec-Fetch-Site kể cả chuỗi rỗng bị từ chối, Host khác bị chặn; app riêng chỉ `/stt`, HTTP `/ws`/`/control`/`/stt`/`/` đều 404; log_text/vad_trace bị ép tắt. Bộ owner có busy, idle, ping giữ kết nối, token quyền và log không chứa chữ. Doc mới khớp giới hạn.

## Bằng chứng

**32 passed in 6.94s**: 25 ca owner và 7 ca độc lập tại `test_usb_stt_fixed_review.py`. Log `usb-stt-fixed-tests.txt`, số liệu/SHA tại `usb-stt-fixed-evidence.json`.

```sh
CUDA_VISIBLE_DEVICES= PYTHONDONTWRITEBYTECODE=1 /home/duckcy/work/live-assistant/.venv/bin/python -m pytest -q -p no:cacheprovider -m 'not gpu' server/voice/tests/test_usb_stt.py server/brain/reviews/test_usb_stt_fixed_review.py --basetemp .review-usb-fixed/tmp
```

Owner test mở WS thật chỉ trên loopback/cổng tạm, STT giả và VAD CPU; ca độc lập ASGI/WS giả. Không GPU/model Whisper thật, token thật, API, ADB hay USB. Kết quả này không phải nghiệm thu Android, dây USB hoặc app ghép. Lệnh chuẩn bị đầu tiên dùng tên `python` không có trong PATH nên chưa chạy; đổi sang `python3` để tạo fixture rồi dùng venv cho pytest, không sửa sản phẩm vì lỗi này.

# Kiểm lại khóa STT 4b0cd08

Pin `4b0cd083b5c7768f4c0dd80581252c295b79469b`, cha b566ee2.
**ĐẠT trong phạm vi CPU/hai P2 b14edca**, không blocker mới thấy trong diff.
Cờ shared_lock vẫn tắt; chưa đo GPU hoặc nhiều phiên thật, chưa cấp GO bật cờ.

- P2-1 khép: stt.py:285–297 truyền Event/hạn chót và set khi hủy/timeout.
  :262–267 kiểm sau acquire trước model. Probe Event đợi thread thực sự chờ
  khóa, hủy task, chờ CancelledError, rồi thả khóa và join pool: model.calls=0.
  Ca Event đã hủy và hạn đã qua đều không decode, lock có thể lấy lại ngay.
- P2-2 khép kịch bản gốc: :257–270 giữ đối tượng generation và bỏ khóa cũ
  nếu `_stt_khoa` đã đổi. Probe B chờ khóa cũ, A reload_sync với get_model giả,
  C dùng khóa mới; sau thả khóa cũ, Event xác nhận B đã chuyển sang acquire
  khóa mới và chưa decode. Cho C xong, B mới chạy: maximum=1 trên cùng model.
- Lỗi call/generator/segment vẫn nhả lock ở finally (:273–276). Cờ tắt so với
  nguồn trước b566ee2: kwargs/kết quả prompt rỗng/có prompt/audio ngắn khớp,
  bỏ mốc thời gian và field lock_wait_ms=0 mới. Không gọi getter model thật.
- Giữ SttError.kind từ worker (:299–300), không đổi timeout/cancel thành
  `other` rồi gây xử lý sai. Hạn chờ không được reset khi chuyển generation.

Giới hạn: đây là hủy hợp tác; không dừng CUDA đã bắt đầu, không chứng minh
thread treo/GPU hồi phục trên máy thật. Waiter hủy vẫn có thể nằm trong acquire
cho tới khi khóa được nhả hoặc hết hạn, không thức ngay theo Event; hạn chờ
vẫn hữu hạn, sau acquire không decode. Ngoại lệ decode đã bắt đầu ở generation
cũ được owner nêu rõ, không coi đó là waiter mới chạy vượt khóa.

## Bằng chứng

```
CUDA_VISIBLE_DEVICES= PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -q -p no:cacheprovider \
 server/brain/reviews/test_stt_shared_lock_fixed.py \
 server/voice/tests/test_stt_khoa_chung.py server/voice/tests/test_stt.py
```

41 passed, 2 skipped / 5,07s. Gồm 8 ca brain (hai hồi quy Event, hai hủy/hạn
trực tiếp, ba lỗi nhả khóa, một off-equivalence) và 33 ca owner; hai skipped là
model thật. Không chạy lại 540 ca voice, không API/key/GPU/ADB/listener.
Probe cũ b14edca khẳng định lỗi trên pin cũ không được chạy trực tiếp; file mới
kỳ vọng hành vi đã sửa và dùng `_KhoaChung` hiện hành. Không sửa source voice.
Log/SHA trong stt-shared-lock-fixed-evidence.json.

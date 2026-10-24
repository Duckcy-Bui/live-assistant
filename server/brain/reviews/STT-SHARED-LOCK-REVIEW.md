# Review khóa STT chung b566ee2

Pin: `b566ee20d282fd078408e4c2262abc7f3c4be7f7` (la-voice-stt-khoa).
Kết luận: **chưa đạt khi bật cờ**, 2 P2. Cờ mặc định tắt; không đề nghị bật,
không sửa source voice, không API/GPU/ADB/model thật. Chỉ kiểm CPU/model giả.

## P2-1: hủy waiter không ngăn bắt đầu giải mã mới

`server/voice/stt.py:243–248`, `:259–268`: worker đang ở `Lock.acquire` không
bị hủy bởi asyncio future. `CancelledError` chỉ trả về caller; sau khi lock
trống, worker vẫn gọi `chay()` mà không kiểm cờ hủy/deadline.

Probe giữ lock, đợi thread thực sự vào acquire bằng Event, hủy task và chờ
CancelledError. Lúc đó model.calls=0. Thả lock và join worker: model.calls=1.
Lock cuối cùng có nhả; đây là công việc mới phát sinh sau khi hủy, không phải
buộc dừng một phép giải mã CUDA đang chạy. Với STT tạm bị hủy khi nói tiếp,
lượt đã bỏ vẫn giành khóa/GPU và làm chậm lượt mới.

Đề nghị owner truyền cancellation/deadline vào worker, kiểm sau acquire và
trước transcribe; lần đã bắt đầu decode vẫn nhả lock trong finally khi thực
sự xong. Không giả vờ đã dừng thread hoặc nhả lock của decode còn sống.

## P2-2: waiter thế hệ cũ có thể vượt khóa mới sau reload

`server/voice/stt.py:176–179`, `:243–250`, `:275–287`: đổi `_stt_lock` không
vô hiệu hóa các waiter đã lấy tham chiếu khóa cũ. Reload chỉ thay model của
một `Stt`; các phiên còn lại vẫn giữ model cũ.

Probe ba `Stt` dùng cùng model giả: B đang chờ khóa cũ; A gọi reload_sync thật
(với get_model giả); C bắt đầu decode model cũ dưới khóa mới. Thả khóa cũ:
B bắt đầu decode cùng model đó, cả hai generator chạy đồng thời, maximum=2.
Không phải chỉ phép decode treo từ trước còn sống: B là phép decode MỚI bắt
đầu từ hàng chờ cũ sau reload. Điều này phá lời hứa khóa chung cho mọi phiên
và có thể tái gây tranh GPU trong chính đường khôi phục.

Đề nghị owner kiểm generation sau acquire, không cho waiter khóa cũ bắt đầu
model; bỏ lượt hoặc chuyển sang cơ chế khóa/generation hiện hành theo hạn chờ.
Không xóa/release khóa cũ mà thread khác đang giữ. Nếu chính sách chấp nhận
hai phép decode cũ/mới cùng chạy để thoát treo thì phải ghi phạm vi ngoại lệ;
probe này nhắm riêng waiter chưa bắt đầu, không phủ nhận nhu cầu thoát model treo.

## Các phần đạt trong phạm vi kiểm

- Lock bao cả gọi transcribe và toàn bộ duyệt generator lazy.
- Lỗi lúc gọi model, giữa generator và khi đọc thuộc tính segment đều nhả lock.
- Acquire có timeout; owner kiểm giữ lock tới hết hạn rồi nhận SttError timeout.
- Lock luôn nhả đúng đối tượng `k`, không nhả nhầm lock mới sau reload.
- Cờ tắt đi `chay()` như cũ, không acquire/reset khóa; đối chiếu nguồn cha cho
  prompt rỗng/có prompt/audio ngắn: kwargs và kết quả giống, bỏ mốc thời gian
  và field mới lock_wait_ms=0. Owner kiểm cờ tắt hai phép decode vẫn chồng nhau
  và không thêm stt_lock_wait_ms vào event.
- Không thấy deadlock do thứ tự `_models_lock` / `_stt_lock` trong diff; không
  chứng minh CUDA thật có thể dừng. Decode treo vẫn giữ lock cũ, đúng giới hạn
  thread hiện có. `close()` không chờ worker đang chạy là hành vi có từ trước.

## Bằng chứng

```
CUDA_VISIBLE_DEVICES= PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -q -p no:cacheprovider \
 server/brain/reviews/stt_lock_review_probe.py \
 server/voice/tests/test_stt_khoa_chung.py server/voice/tests/test_stt.py
```

36 passed, 2 skipped, 2,70s. Hai skipped là ca model thật; không tải/chạy model.
6 ca probe riêng: hai counterexample xác nhận hành vi lỗi, ba nhánh exception
nhả lock, một đối chiếu cờ tắt với nguồn cha. 30 ca owner còn lại đạt CPU.
Không chạy cả bộ voice hoặc coi số này là kiểm Android/GPU/runtime.

Probe ghim tên `stt_lock_review_probe.py`, không tự collect vào bộ main vì
counterexample khẳng định lỗi còn trên pin cũ. Sau owner sửa, dùng probe làm
cơ sở hồi quy và đảo điều kiện kỳ vọng; không gộp test khẳng định lỗi còn vào
suite sản phẩm. Vòng dựng fixture đầu thiếu plugin async và cleanup fixture
nhả khóa của worker; đã sửa dùng asyncio.run + chỉ nhả khóa fixture sở hữu.
Các lỗi dựng fixture đó không được quy thành lỗi production.

Log/SHA/probe/source pin lưu `stt-shared-lock-review-evidence.json`.

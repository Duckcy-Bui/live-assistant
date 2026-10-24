# Review Q6 kho WAV cáp — chưa đạt, 2 P2 vòng đời

Pin voice `de3defa982fa74b6e4599aa022e6502054e30953` +
`906f1139c4cb7d503ac2c0f8f76f8c716a9140c2`. Bản review riêng từ de3defa,
pick đúng 906f1139; không ghép main, không sửa production voice. 9e724f2f chỉ
tài liệu review app, không thuộc phép thử này. Ngày 24/10/2026, giờ máy +07.

## P2-1: hủy lặp làm mất bảo vệ luồng I/O

`server/voice/cap_audio.py:252` và `:272`: sau lần CancelledError đầu,
`await opening` / `await task` không còn shield. Cancel lần hai hủy task
asyncio bao `to_thread`, nhưng không dừng thread thực. Khi save thoát lock,
`close()` có thể đóng fd trước khi thread dùng fd xong. Khi start bị hủy hai
lần, AudioStore mở xong ở thread không còn người nhận để close.

Probe Event (không dựa sleep theo thời gian thật):

- save đang chờ, cancel hai lần rồi close: `close_before_thread_finished=true`;
  nhả thread: `thread_resumed_closed=true`.
- start đang chờ trong constructor giả, cancel hai lần rồi nhả:
  `opened=1, closed=0, recorder_store=false`.

Đề nghị giữ task I/O/khởi tạo sống và chờ kết quả kể cả hủy lặp, chỉ nhả lock/
đóng fd sau thread thực xong; truyền lại cancellation sau cleanup. Không nuốt
lỗi bằng cách báo đóng thành công trong khi thread còn chạy.

## P2-2: hủy startup bỏ sót recorder và task máy chủ

`server/voice/usb_stt.py:345` mở recorder, sau đó `:352–364` tạo/chờ server
ngoài try/finally. Hủy trong vòng chờ `started` không trả được hàm stop;
không gọi recorder.close và không dừng task server đang khởi động. Exception
khi dựng Config/Server sau mở recorder cũng chưa có nhánh dọn.

Probe uvicorn giả, không bind cổng: sau cancellation,
`calls=[recorder_start]`, `server_task_pending=true`. Task giả được người
review nhả và chờ xong trong finally sau khi chụp bằng chứng. Việc thiếu dọn
server lúc startup bị hủy đã có ở nền; tài nguyên recorder mới làm phạm vi
rò thêm fd/task cleanup Q6. Cần một đường dọn phần đã sở hữu trước khi trả
stopper, giữ ngoại lệ gốc. Không được dừng máy chủ chính.

## Phần đã kiểm đạt ở mức mã/CPU

- Ba cổng phía server (hai flag + directory), boolean hello opt-in và case
  W01..W30; ACK optional chỉ armed, không chứng minh có WAV. Profile/case/
  prompt/settings hash ghim speech_start. Giới hạn mỗi case một lần/connection.
- Default callback None; không opt-in thì ready/final/rejected không có trường
  Q6 mới. Config mới ở cuối dataclass, giữ positional VoiceConfig.
- WAV PCM16 mono16k, trần 120s; metadata whitelist không transcript/token/prompt.
  Thư mục700, file600, nofollow từng thành phần, O_EXCL, regular/nlink1/UID.
  906f1139 kiểm lại quyền thư mục ở write/read/cleanup; test chmod sau open đạt.
- Retention1..7 ngày theo hạn trong tên, không mtime; mở store dọn và timer60s
  khi server còn chạy, không system timer. Cờ off vẫn dọn kho đã cấu hình.
- Replay inventory không model; analyze ghim prompt/settings trước factory,
  local_files_only, chỉ chỉ số/mã/từ kỹ thuật công khai; xóa từng câu thành công,
  lỗi giữ phần chưa xử lý. Không mở kho owner để kiểm các điều này.

Thấp về đo: `session.py:575` await ghi/fsync trước emit final/rejected. Khi bật
recording, độ trễ wire gồm cả thời gian I/O kho; không dùng số đó như độ trễ
STT thuần. `stt_ms` không bao phần ghi. Full VAD WAV có thể khác đầu vào STT tạm,
contract đã ghi rõ; không kết luận replay byte-identical.

## Bằng chứng và giới hạn

Owner test được reviewer chạy trên pin ghép: **72 PASS / 7,61 s**:

```
CUDA_VISIBLE_DEVICES= PYTHONDONTWRITEBYTECODE=1 /home/duckcy/work/live-assistant/.venv/bin/python -m pytest -q -p no:cacheprovider -m 'not gpu' server/voice/tests/test_cap_audio.py server/voice/tests/test_cap_audio_session.py server/voice/tests/test_usb_stt.py
```

3 probe độc lập trong `cap_audio_review_probe.py` (chạy rõ ràng bằng `python -m
server.brain.reviews.cap_audio_review_probe`, không phải test tự collect khẳng
định lỗi phải còn). JSON `q6-cap-audio-evidence.json` ghim SHA nguồn và probe.
Probe được chạy với audit chặn socket/key/data thật/kho audio owner:
`blocked_attempts=[]`. Store/uvicorn giả, thread có Event; không nghe/nạp âm
owner, không GPU/API/A06/listener. Không chạy lại toàn bộ voice. Đây là lỗi
mã được tái hiện bằng fixture, chưa có thử trên máy chủ thật. Chờ hash sửa hai
P2 rồi kiểm lại; chưa đủ để bật Q6 hoặc xin thay owner đồng ý.

## Phụ lục 23:54 — cf3e793d: khép hai P2 ở mức mã/CPU

Pin `cf3e793d9e1d601cb650a0c51580766c896ecbd9` trên chuỗi de3defa +906f1139.
Đọc diff: helper `await_task_settled` lặp shield, trả cờ hủy sau task thực xong;
start đóng store trả muộn, `_io` giữ lock, close có task dọn riêng. Starter /stt
bọc cả mở recorder/dựng server/chờ started trong try; cleanup chung dừng/chờ
server trước đóng recorder, không dừng máy chủ chính.

**76 target PASS /7,59s**, cùng ba file owner như trên, có bốn hồi quy mới
của voice. Ba probe reviewer điều chỉnh đúng lịch release: yêu cầu task còn
pending qua cancel lặp, sau đó người điều khiển nhả Event trước await hoàn tất
(không giữ Event tới finally, vì đó sẽ tạo deadlock giả khi mã drain đúng).
`cap_audio_fixed_probe.py` cùng JSON SHA chứng minh:

- Save cancel3 lần, close cancel2 lần: thread quan sát `closed=false`, close
  xảy ra sau thread xong (`close_before_thread_finished=false`).
- Start cancel3 lần: `opened=closed=1`, recorder không giữ store sau hủy.
- Hủy startup: `[recorder_start, recorder_close]`, server task không pending.

Audit socket/key/data thật/kho âm: blocked_attempts=[]. Không runtime,
không GPU/model/API/A06. Ghi chú I/O latency đã được voice thêm vào CAP-AUDIO.
**ĐẠT phạm vi source/CPU**, không còn blocker từ hai P2 đã nêu. Không thay
owner Q6 đồng ý/GO GPU; mặc định và toàn bộ cổng opt-in giữ nguyên.

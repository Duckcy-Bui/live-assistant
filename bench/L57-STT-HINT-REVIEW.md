# Review STT hint L-57

Pin `7a9a23cc591743fe242c7d224ac6a39d6a0d74ae` (la-voice-l57).
**CHƯA ĐẠT: hai P2 tái hiện bằng CPU; mặc định stt_hint_ms=0 vẫn tắt.**

## Phát hiện

- **R1, P2 — server/voice/session.py:465–471.** `_early_stt` bắt
  CancelledError khi await hint rồi chạy `_stt` dự phòng. Ngoại lệ đó có thể
  đến từ việc hủy chính task cha. Probe hủy task early đang chờ hint xác nhận
  vẫn gọi STT mới, task cha không kết thúc ở trạng thái cancelled. Đường tiếp
  theo còn có thể phát transcript_preview. Cần giữ cancellation của task cha;
  không nhầm với hint tự bị hủy mà task cha vẫn sống. Đây là coroutine giả
  dùng method production, chưa thử close phiên đầy đủ hay Whisper thật.
- **R2, P2 — server/voice/config.py:30, vad.py:172.** Không kiểm miền giá trị
  hint. `stt_hint_ms=-1` được nhận; 40 khối voiced liên tục tạo **34 speech_hint**,
  dù không có đoạn im. Cần từ chối giá trị ngoài miền đã mô tả trước VAD/STT.
  Probe không model, dùng replay xác suất. Không suy số lượng HTTP hay tiền.

## Bằng chứng và phạm vi

QA chạy `test_stt_hint.py`, `test_vad.py`, `test_session.py`:
**40 PASS / 20,48 s**, CUDA_VISIBLE_DEVICES rỗng; audit chặn mở hai key thật và
mọi socket bind/connect/sendto. Hai probe riêng **2 FAIL / 0,003 s** đúng R1/R2.
Raw ở `.scratch/voice-hint-7a9a23c/.scratch/{qa-hint-tests,qa-probes}.log`.

Test hiện có kiểm kind/time khi tắt, dùng lại một Whisper khi không nói tiếp,
bỏ hint khi nói tiếp và Enter giữa hint/pause; không gọi đó là tương đương
nguyên byte mọi event nội bộ (dataclass VAD có thêm voice_sample). Các số lợi
120–320 ms từ STT giả không phải số đo thiết bị. Không API/GPU/adb/worker,
không listener, không đọc key. Không sửa module owner hoặc merge nhánh.

Chạy probe (cần checkout riêng đúng pin):

```sh
QA_STT_HINT_ROOT="$PWD/.scratch/voice-hint-7a9a23c" CUDA_VISIBLE_DEVICES= \
  /home/duckcy/work/live-assistant/.venv/bin/python \
  tests/fixtures/stt-hint-review/qa_stt_hint_probe.py
```

Đã báo lead/la-voice ngay khi có hai FAIL. Chờ hash owner sửa để kiểm delta.

## Phụ lục sửa 9185da6

Pin **9185da6**, nối sau7a9a23c (la-voice-l57). QA đọc delta và chạy
**2/2 probe PASS /0,005 s**, cùng3file scoped **50 PASS /20,70 s** dưới
audit chặn key/socket, CUDA rỗng. R1/R2 khép ở mức CPU. `_dang_bi_huy`
giữ cancellation của task cha ở cả early và final; hint tự hủy vẫn được
fallback. VadConfig từ chối hint âm/bool/float/chuỗi/≥early trước dùng VAD;
0 giữ tắt. Không lấy số531 owner làm số QA. Chưa chạy Whisper/GPU/đo thật,
chưa ghép nguồn stt_source=hint vào whitelist metadata T5.68.

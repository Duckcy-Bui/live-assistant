# Xuất log số A4 thành mapping và timing

`a4-xuat-log.sh` gọi `a4_xuat_log.py`, chỉ dùng thư viện Python chuẩn. Nhận logcat `-v threadtime` có PID/TID, chỉ dùng dòng mức I của tag `LA-A3` thuộc PID đã chọn. Không ghi bản sao log thô, không xuất chữ hội thoại, trạng thái app, header, token hoặc lỗi tự do. Không sửa app, ledger, tool chấm A4 hoặc tạo GO.

## Đầu vào offline

- Log `.log`/`.txt`, plan `.json` và ledger JSON đã xuất: file thường của người dùng hiện tại, quyền 0600, không symlink/hardlink/FIFO, nằm trong dự án. Không chọn file key hoặc dữ liệu ngoài app team.
- PID app của đúng đoạn log; cần có `luot_bat_dau`, `khung` và nếu lượt đã kết thúc thì `moc`. Không dùng PID của tiến trình khác. Khi đổi PID hoặc khởi động lại app, xuất bundle riêng và lập plan đúng đoạn.
- Ledger từ công cụ đối soát hiện có, schema `version:1`, `run_id`, `rows:[{id,run_id,...}]`. Request trong plan phải có đúng một dòng ledger cùng run. Không đọc SQLite/app qua exporter offline, không tự lấy ledger.
- Plan không chứa chữ hội thoại. Chính xác các trường dưới đây; không chép `expected/setup/text` từ rubric vào plan.

| Trường plan | Giá trị |
|---|---|
| `schema_version` | Số nguyên 1 |
| `run_id`, `device_id` | Mã buổi và thiết bị đã ghim |
| `android_apk_sha256` | Đủ SHA256 APK của buổi |
| `conversation_sha256`, `rubric_sha256` | SHA256 bytes hai file cuối mà tool A4 sẽ đọc; exporter không đọc hội thoại |
| `items` | 1–15 binding, mỗi ca/mã request/attempt xuất hiện một lần |
| `items[].case_id` | `A4-G01`…`A4-G10`, `A4-L01`…`A4-L05` |
| `items[].request_id` | `yeu_cau` thật, dạng `<SID>-<lượt dương>`; không điền theo thứ tự ca |
| `items[].attempt_id` | Mã lần thử đã đánh dấu trong bảng chạy |
| `items[].marked_before_question`, `items[].setup_confirmed` | Boolean do người vận hành xác nhận; chưa xác nhận phải là false |

Chạy khi đã có các file đã ghim (tên dưới là ví dụ đường dẫn, không cấp quyền đọc máy):

```bash
android/tools/a4-xuat-log.sh --log data/acceptance/a4.log --pid 4312 \
  --plan data/acceptance/a4-plan.json --ledger data/acceptance/a4-ledger.json \
  --out-dir data/acceptance/a4-normalized
```

Thay PID bằng PID đúng của đoạn log. Thư mục cha phải có sẵn; thư mục đích phải chưa tồn tại. Exporter tạo thư mục 0700, ba file 0600; có sẵn thì báo BLOCKED, không ghi đè/chmod file cũ. Lỗi chỉ in mã cố định, không in dòng nguồn hoặc giá trị sai.

## Khi được lead giao slot A06

Mặc định offline không gọi adb. Chỉ `--collect --serial <serial đã giao>` mới gọi adb. Chọn đúng APK/PID, ledger và plan của buổi trước khi dùng. Trong thời gian A06 rút hoặc không có slot, không chạy chế độ này.

```bash
android/tools/a4-xuat-log.sh --collect --serial FAKE-A06 \
  --plan data/acceptance/a4-plan.json --ledger data/acceptance/a4-ledger.json \
  --out-dir data/acceptance/a4-normalized
```

`FAKE-A06` chỉ minh hoạ, không phải serial đã được giao. Bộ thu chỉ gọi `pidof vn.live.assistant` trước/sau và `logcat -d -v threadtime --pid=<PID> -s LA-A3:I '*:S'`. PID khác trước/sau, nhiều PID hoặc lỗi adb đều BLOCKED. Không `logcat -c`, không screencap, không đọc log app khác, key, thư mục riêng hoặc mở API/GPU. Log thô chỉ ở RAM, không ghi file tạm. `--adb` dùng để chọn executable adb, test luôn trỏ bản giả.

## Cách nối và giới hạn

1. `khung.yeu_cau` khớp `ledger.rows[].id` để xác nhận `run_id`; tách hậu tố lượt của chính request để lấy SID/lượt. Lượt trên dòng `khung` phải khớp hậu tố. Case trên ảnh phải khớp ca trong plan nếu có ảnh/ca.
2. `moc` không có SID. Chỉ ghép khi PID+lượt là duy nhất trong đoạn log, có `luot_bat_dau` trước request, cùng TID chính cho start/moc, moc sau khung và `gui_ms` nằm trong khoảng `chot_ms`…`ket_ms` khi đủ số. Dòng trùng, hai SID cùng số lượt, sai luồng, thiếu start, khoảng thời gian mâu thuẫn: BLOCKED. Không lấy dòng gần nhất hoặc ghép theo thứ tự case. Nếu đã mất đầu log hoặc đoạn ghép mơ hồ, lấy lại đúng đoạn; không sửa log để ép qua cổng.
3. Thiếu `moc`, callback hoặc số pixel: giữ null. Không có ảnh/ca: `frame_evidence=null`. Thiếu bằng chứng không đồng nghĩa đo 0 ms hoặc đúng ảnh. Lý do `moc` và trường log ngoài schema không được chép ra.
4. `mapping.json` đúng schema tool A4 449d8928, giữ hai xác nhận thủ công từ plan. `frame_evidence` dùng cùng binding/request và số pixel thật; không tự chốt cổng ảnh. Tool A4 vẫn kiểm >=0 ms, nearest đúng tên không `.png`, hoa=0, gap>=0.00010, khop>=0.99990.
5. `timing.json` ghim SHA256 của **đúng bytes mapping.json vừa xuất**; `turn_final_ms=chot_ms`, `tts_on_start_ms=am_dau_cb_ms` (dấu `-` thành null). Đồng hồ `a06_monotonic`, nhưng `clock_alignment_confirmed=false`, `method=null`, `uncertainty_ms=null`, `useful_first_sentence_confirmed=false`. Không tạo `first_audible_ms`, không suy callback thành âm loa. Chưa hiệu chỉnh/xác nhận thì latency vẫn UNASSESSED.
6. Bản này không nhập hiệu chỉnh. Muốn dùng `calibrated_callback`, người vận hành chuẩn bị riêng calibration 0600, ghim SHA trong timing, bảo đảm `rubric.voice_id/audio_route` và từng dòng khớp, rồi review theo contract A4; không tự bật từ exporter. Mọi thay đổi mapping sau xuất đều làm SHA trong timing cũ mất hiệu lực.
7. `source.json` ghi hash log/plan/ledger, PID/tag, run/SID/lượt/request và số dòng nguồn. Không phải hội thoại, phiếu chấm nghĩa, chứng minh âm vật lý hoặc nghiệm thu A4. Nếu pin hội thoại/rubric chưa có, chờ đủ pin để xuất; không điền hash giả.

Test không thiết bị:

```bash
CUDA_VISIBLE_DEVICES= /home/duckcy/work/live-assistant/.venv/bin/python -m pytest -q \
  android/tools/tests/test_a4_xuat_log.py -p no:cacheprovider
```

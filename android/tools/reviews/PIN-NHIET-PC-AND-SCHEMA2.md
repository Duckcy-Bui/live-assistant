# T6.2c — công cụ PC và review thời gian mẫu frontend

## Công cụ PC hoàn tất

Nhánh `la-voice-pin-nhiet-report` từ đúng main **63b4908b65a55f9af6d8feb44f13787617413daa**. Source **502eeae358a80d80cba2ee6c56030b8a4e54f85a** chỉ thêm `android/tools/pin_nhiet_report.py`, test và [hướng dẫn](../PIN-NHIET-REPORT.md). Không sửa Android/collector T6.2b.

Đọc bản sao log trên PC: legacy bốn khóa và schema2 bảy khóa của frontend. Chỉ dùng elapsed tính thời gian, giữ wall để hiển thị; không dùng tên/mtime/nhịp để suy. Dòng hỏng không bị bỏ rồi nối chuỗi. Thiếu mốc, elapsed lùi/trùng/nhảy quá cutoff 90s: đánh dấu vị trí/delta, duration và rate null. Không tự ước số mẫu mất, không ghép file/run/boot. Legacy duration/rate/gap đều null.

Tốc độ giảm pin chỉ khi mọi mẫu biết level/plugged=0, chuỗi thời gian dùng được và không có level tăng; đơn vị điểm phần trăm/giờ. Nhiệt từ 0,1°C, min/max/p90 nearest-rank trên mẫu hợp lệ, thermal mã/số mẫu; thiếu giữ null, không điền0 hoặc tính thời gian từng thermal status. Các chỉ số nhiệt/thermal còn đọc được vẫn được báo kèm số mẫu lỗi/thiếu, không nhận là đủ thời lượng.

| Kiểm CPU thường | Kết quả |
|---|---|
| Riêng test công cụ mới | **44 PASS / 0,15s** |
| Toàn `android/tools` | **194 PASS + 22 subtest PASS / 2,06s**, 0 fail/error/skip |
| CLI trên JSONL do serializer Kotlin production xuất | **MATCH**, exit0; wall lùi vẫn dùng đúng elapsed |

Test có thiếu mẫu, clock lùi/trùng/nhảy, wall lùi, null sensor, sạc/nguồn không rõ, pin tăng giữa chừng, int64, mixed schema, JSON/UTF-8/NaN/khóa trùng/lạ/hỏng sâu, FIFO/link/thư mục và output600 không ghi đè. Lỗi chỉ ghi mã/dòng/trường allowlist, không in raw payload hay path. Công cụ không adb/run-as hoặc đọc thiết bị; input luôn là bản sao user/lead cung cấp.

Lệnh CPU đã chạy:

```sh
CUDA_VISIBLE_DEVICES= PYTHONDONTWRITEBYTECODE=1 /home/duckcy/work/live-assistant/.venv/bin/python \
  -m pytest -q -p no:cacheprovider android/tools/tests/test_pin_nhiet_report.py
CUDA_VISIBLE_DEVICES= PYTHONDONTWRITEBYTECODE=1 /home/duckcy/work/live-assistant/.venv/bin/python \
  -m pytest -q -p no:cacheprovider android/tools
```

Raw log/JUnit và SHA ở `pin-report/`. Đây là kiểm logic bằng fixture, chưa có số pin/nhiệt A06.

## Review frontend 11820f87 — ĐẠT nguồn/JVM

Candidate **11820f8779ca90df41483d09e8f26b93bb597007**, nền **3f8590065a403d158f6b8d17a3c1d3a7a6793d8e**, evidence producer `8b503a16`. Reviewer dùng archive riêng `/tmp/la-voice-pin-time-11820f87-8bs86j45`; không sửa production peer.

- `GhiPinNhiet.kt:34` đóng cặp clock **đầu tick** vào bản copy mẫu, không tin clock từ sensor. `PinNhietAndroid` giữ cách inject elapsedRealtime/currentTimeMillis, không đổi byte. Không lấy wall làm duration.
- `MauPin.docJson` nhận đúng legacy bốn trường (clock null), hoặc v2 đủ version2 + hai int64 không âm; chặn null/bool/float/khóa lạ/trùng/clock thiếu. Writer không tự tạo thời gian cho legacy. Các số sensor thiếu vẫn null; chỉ mẫu plugged=0 được ghi.
- Trần mỗi dòng256/file30720 được kiểm **trước ghi**, đủ120 dòng worst case int64; không đổi nhịp60s, cap120/2giờ, GO, phiên, 0700/0600 hoặc retention. `GoPinNhiet` và Android sensor adapter khớp byte nền. Không thêm quyền/model/tiền hoặc đọc dữ liệu app khác.

| Kiểm từ archive | Kết quả |
|---|---|
| Nguyên nhóm JVM `vn.live.assistant.pin.*` | **28 PASS**, 0 fail/error/skip; Gradle **14s** |
| Probe reviewer `VoicePinTimeContractTest` | **1 PASS / 0,036s**, Gradle **9s** |
| Candidate sau build/probe | **6/6 file thay đổi + 2 file guard/adapter** SHA không đổi |

Full nhóm28 được chụp JUnit trước khi thêm probe. Probe gọi serializer/reader **production** để xuất ba dòng giả schema2, có wall lùi và elapsed0/60000/120000. Công cụ PC đọc trực tiếp file xuất, khớp: thời lượng120s, level80→78 cho60 điểm/giờ, nhiệt31,2–32,4°C/p90=32,4°C, thermal max2, không gap; ghi nhận wall lùi60001ms mà không sửa elapsed. Các số này **chỉ là fixture**, không phải mức hao pin/nhiệt thiết bị.

Lệnh JVM:

```sh
ANDROID_HOME=/home/duckcy/Android/Sdk JAVA_HOME=/home/duckcy/Android/jdk-21 CUDA_VISIBLE_DEVICES= \
  android/gradlew -p android --offline --no-daemon --max-workers=2 \
  :app:testDebugUnitTest --tests 'vn.live.assistant.pin.*' --console=plain
```

Probe và artifact số liệu ở `pin-time-11820f87/`. Đặt `VOICE_PIN_EVIDENCE` tới thư mục reviewer mới khi chạy riêng `--tests vn.live.assistant.pin.VoicePinTimeContractTest` sau khi chép lớp probe vào archive. Lệnh CLI PC thực chạy được ghim trong commands.json; đọc source SHA và input SHA để đối chiếu.

Không thấy blocker mới. **ĐẠT ở nguồn/JVM pin**, cảm biến/nhịp/clock/quyền trên A06 vẫn UNRUN. Không API/key/adb/GPU/CPU hog, không full Android suite/lint/APK/device ở review này; không tự GO bật hoặc merge/push.

## SHA bằng chứng

- `pin-report/SHA256.json`: **084858aaf99cd3da6d8ed8862f828f726acd813b3165c77d4737229668b2d37a**.
- `pin-time-11820f87/SHA256.json`: **acb074afd9dc234694950c23f8e192174908ec61a5f8f25961c73d766ed88386**.

Đã readback từng artifact/SHA raw sau giải nén; stdout/JUnit gzip giữ bytes gốc. Không sửa hay loại kết quả lỗi để ghi PASS.

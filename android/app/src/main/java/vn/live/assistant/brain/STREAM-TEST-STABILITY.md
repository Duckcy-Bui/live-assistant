# A3 — sửa fixture admission phụ thuộc lịch chạy

Mốc 2026-10-24T02:35:24+07:00; theo lead 02:28, nguồn `bb43909` và bản ghép `ee7241e`.
Chỉ đổi `StreamLifecycleRegressionTest.forcedButStillReadingTransportsKeepTheirAdmissionBound`
và helper test. Không đổi admission, client, ledger, build.gradle, manifest hay UI.

## Tái hiện trước sửa

Chạy riêng đúng ca đó bằng Gradle `:app:testDebugUnitTest --rerun --tests
vn.live.assistant.brain.StreamLifecycleRegressionTest.forcedButStillReadingTransportsKeepTheirAdmissionBound`,
20 lần/hash, `--offline --no-daemon --max-workers=2`. Hai checkout riêng, chạy
hai chuỗi song song; không sửa test trong đợt baseline.

| Hash | Đạt | Trượt | Lần trượt |
|---|---:|---:|---|
| bb43909 | 18/20 | 2/20 | 3, 12 |
| ee7241e | 18/20 | 2/20 | 13, 14 |

Cả bốn lỗi là assertion request thứ năm phải bị chặn. Diff client/test giữa
hai hash rỗng. Số này tái hiện fixture chập chờn, không phải tỷ lệ lỗi sản phẩm.

## Nguyên nhân và sửa

`first.countDown()` chạy trong callback onText của parser; tín hiệu đó không
chứng minh worker đã vào lần `input.read()` kế tiếp. Sau callback, vòng đọc kiểm
`forceUnknown == null` trước khi read. Test có thể ép drain ngay ở khoảng này,
pump thoát hợp lệ và pending được dọn. Ngoài ra socket thật có thể đóng ngay khi
`disconnect()` được gọi. Do đó yêu cầu “vẫn còn bốn transport mắc” của test cũ
không được thiết lập; request thứ năm được nhận là hợp lệ nếu một slot đã hết.

Fixture mới dùng HttpURLConnection/InputStream giả không chịu disconnect/close,
không mở socket. Mỗi kết nối có `readBlocked` riêng: main test chờ worker thật sự
vào lần read thứ hai rồi mới stopDelivery và tăng ManualTimer. Chờ thêm
`disconnectCalled`, giữ latch EOF chưa nhả, kiểm không có `transport_end`.
Lúc này bốn slot thực sự còn mắc; request thứ năm phải TRANSPORT_STALLED, không
thêm connection hoặc ledger row. Cuối test mới nhả read, đợi shutdown, kiểm
bốn unknown vẫn nguyên và mỗi request chỉ có một attempt_end/transport_end.
Không kéo dài đời socket thật hoặc sửa admission để làm test đạt.

## Sau sửa

Cùng bản sửa test trên cả hai nền: **27/27 PASS mỗi nền**, 0 fail/error/skip,
Gradle 19s mỗi nền. Gồm 7 test StreamLifecycleRegressionTest và 20 lượt gọi độc lập
ca admission qua JUnit Parameterized; đây là lặp trong một invocation/hash,
khác baseline là 20 invocation `--rerun`/hash. Wrapper/init chỉ nằm trong scratch;
nội dung ghim trong `test/resources/brain/STREAM-ADMISSION-STABILITY.json` cùng
SHA log/XML và kết quả từng lượt baseline. Không thêm 20 test vào suite sản phẩm.

Lệnh sau sửa dùng cùng Gradle/env, thêm `-I <admission-repeat.init.gradle>` và
hai bộ lọc `--tests vn.live.assistant.brain.AdmissionRepeatTest`
`--tests vn.live.assistant.brain.StreamLifecycleRegressionTest`. Env:
ANDROID_HOME=/home/duckcy/Android/Sdk, JAVA_HOME=/home/duckcy/Android/jdk-21,
GRADLE_USER_HOME=/home/duckcy/.gradle.

Chưa chạy lại toàn bộ 197 test của bản ghép; QA tiếp phần NguonShop/UI. Không
API/GET/key thật/GPU/adb/Android runtime; không suy JVM thành TLS/SQLite đạt.
Không sửa bằng chứng 120/125 test lịch sử của bb43909; ghi đợt kiểm này riêng.

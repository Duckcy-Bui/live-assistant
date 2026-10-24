# A3 — kiểm SqliteLedgerStore trên Android

Giao lead 24/10 10:16, nền `1e7be6b`. Bộ này dùng adapter
`SqliteLedgerStore` production và SQLite Android thật; không dùng RAM store.
Mốc ban đầu chỉ build. Sau GO lead 24/10 10:26, cả 5 test và seed/verify
đã đạt trên A06: xem [SQLITE-A06-RESULT.md](SQLITE-A06-RESULT.md). Các lệnh
bên dưới vẫn cần slot mới cho lần chạy tiếp; không tự chạy lại.

Không có AndroidX Test trong cache offline. Runner riêng kế thừa Instrumentation
và dùng JUnit 4.13.2 đã có trong cache. Gradle chỉ thêm test runner và
`androidTestImplementation`; không thêm runtime dependency/quyền/plugin/SDK.
Runner, JUnit và fixture chỉ nằm trong test APK. Không gọi mạng/key/model.

## Năm test

- Hai helper/ledger cùng DB, hai thread cùng xin 3.000đ: đúng một request
  được nhận dưới trần 5.000đ, một bị từ chối; tổng/row không vượt trần.
  Barrier bắt đầu chung, không dùng sleep để đoán cuộc đua.
- Ném lỗi sau INSERT trong transaction: rollback, không còn row.
- Settle estimated/final lặp không cộng hai lần; final khác số tiền bị từ
  chối, markUnknown muộn không hạ final; giữ reserved và bucket gốc.
- Unknown giữ đủ 5.000đ sau đóng/mở helper; khoản trả tiền mới bị chặn,
  0đ được nhận, request ID cũ vẫn duplicate.
- Qua nửa đêm rồi mở lại: tiền ngày về 0 nhưng tiền giờ còn 5.000đ,
  thêm 2.000đ được nhận và 0,01đ tiếp theo bị chặn bởi trần giờ 7.000đ.

Mỗi test có thư mục UUID trong cache của app, ContextWrapper chuyển cả
applicationContext/databasePath/openOrCreateDatabase sang thư mục đó. Có
assert đường DB khác DB app thật. TearDown chỉ xóa thư mục do test vừa tạo.
Không mở/xóa `databases/brain-ledger-v1.db` của phiên app đang dùng.

## Giữ sổ qua hai tiến trình

Mode `seed` tạo fixture mới theo token 32 chữ hex, từ chối ghi đè: một row
reserved 20đ có bucket, unknown 30đ và final 7,125đ (reserved gốc 40đ).
Đóng helper và lưu PID. Mode `verify` đòi fixture đã có và PID hiện tại khác
PID seed; đọc lại 3 row/status/metadata, tổng 57,125đ, kiểm duplicate không
đổi snapshot. Dữ liệu giữ để QA đối chiếu, không tự xóa sau verify.

Đây là kiểm mở lại DB sau tiến trình trước đã kết thúc sạch. Không thay thế
kiểm mất điện/kill giữa transaction, reboot máy hoặc SQLite corruption.
Clock cố định thuộc fixture, không dùng giờ/tiền thật của chủ dự án.

## Build đã làm (không thiết bị)

```sh
ANDROID_HOME=/home/duckcy/Android/Sdk JAVA_HOME=/home/duckcy/Android/jdk-21 \
GRADLE_USER_HOME=/home/duckcy/.gradle ./android/gradlew -p android \
  --offline --no-daemon --max-workers=2 assembleDebugAndroidTest
```

BUILD SUCCESSFUL, 27s; SHA APK/log/manifest trong `SQLITE-BUILD.json`.
APK: `android/app/build/outputs/apk/androidTest/debug/app-debug-androidTest.apk`.
Manifest test trỏ `vn.live.assistant.brain.LedgerInstrumentationRunner` tới
package `vn.live.assistant`; không quyền mới, không INTERNET.

## Chỉ chạy khi lead cấp lượt thiết bị

QA/owner thiết bị xác nhận phiên app đã dừng và dữ liệu đang thử đã được giữ.
Instrumentation có thể kết thúc tiến trình app hiện tại; không chạy chen lượt
voice/capture. Cần APK target cùng ứng viên do frontend/lead ghép, test APK
đúng SHA; **không uninstall hoặc clear-data app** để chuẩn bị test.
Các lệnh sau là hướng dẫn chưa thực hiện, không phải GO:

```sh
# Sau khi owner cài hai APK phù hợp bằng adb install -r, theo slot được cấp:
adb -s "$A06_SERIAL" shell am instrument -w -r \
  vn.live.assistant.test/vn.live.assistant.brain.LedgerInstrumentationRunner
# Tạo token fixture duy nhất (32 ký tự hex), dùng lại đúng token cho verify:
adb -s "$A06_SERIAL" shell am instrument -w -r \
  -e ledger_mode seed -e ledger_token "$LEDGER_FIXTURE_TOKEN" \
  vn.live.assistant.test/vn.live.assistant.brain.LedgerInstrumentationRunner
adb -s "$A06_SERIAL" shell am instrument -w -r \
  -e ledger_mode verify -e ledger_token "$LEDGER_FIXTURE_TOKEN" \
  vn.live.assistant.test/vn.live.assistant.brain.LedgerInstrumentationRunner
```

Chỉ đạt khi suite báo `OK (5 tests)` không failure/crash; seed và verify đều
`OK (1 test)`, verify báo hai PID khác nhau. Exit code adb riêng không đủ.
Nếu process_not_restarted thì kiểm đó chưa đạt, không bỏ check PID.
QA giữ raw log, SHA hai APK, Android/API level, giờ thực và token/PID fixture;
không gọi API, không xuất DB thật. Kết quả lượt đã cấp GO nằm trong SQLITE-A06-RESULT.md; không suy ra quyền
chạy thêm từ hướng dẫn này.

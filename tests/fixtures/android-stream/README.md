# Probe client stream Kotlin — chỉ JVM offline

Dùng fake key literal, HTTP loopback và URLConnection giả. Không mở endpoint
shop hoặc đọc key thật. Tại `android/` của checkout đã ghim:

```sh
JAVA_HOME=/home/duckcy/Android/jdk-21 \
ANDROID_HOME=/home/duckcy/Android/Sdk \
GRADLE_USER_HOME=/home/duckcy/.gradle \
./gradlew --offline --no-daemon --max-workers=2 \
  --init-script <QA>/tests/fixtures/android-stream/qa-probes.init.gradle \
  -PqaStreamSources=<QA>/tests/fixtures/android-stream \
  -PqaStreamLifecycleSources=<QA>/tests/fixtures/android-stream-lifecycle \
  testDebugUnitTest
```

Không sửa source nhánh brain. Bỏ `qaStreamLifecycleSources`, thêm
`--tests vn.live.assistant.brain.QaStreamReviewTest` để chỉ chạy bốn probe cũ.

Trên f6054e6, bốn probe có 1 PASS/3 FAIL, tái hiện thiếu output usage, public
future làm xong shutdown sớm, forced drain chưa chốt tiền khi server giữ EOF.
Trên bb43909, cả bốn PASS; probe lifecycle riêng cũng PASS, kiểm thêm unknown
không bị EOF muộn ghi đè và shutdown thật không bị hủy qua bản sao công khai.

Lần full bb43909 gồm 120 test có sẵn + 5 QA = 125 PASS, 0 fail/error/skip.
Đọc `bench/ANDROID-A3-STREAM-REVIEW.md` để giữ đúng giới hạn JVM, không suy ra
Android/SQLite/loa/HTTP shop đã nghiệm thu. Android mặc định 240, không 160.

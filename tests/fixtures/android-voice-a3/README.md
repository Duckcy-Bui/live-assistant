# Ca âm JVM cho review module giọng A3

Chỉ dùng bộ nhận dạng, máy đọc và đồng hồ giả. Không micro, phát tiếng, adb hoặc
API. Chạy từ `android/` của checkout detached đã ghim, thay `<QA>` bằng worktree
QA có các fixture này:

```sh
JAVA_HOME=/home/duckcy/Android/jdk-21 \
ANDROID_HOME=/home/duckcy/Android/Sdk \
GRADLE_USER_HOME=/home/duckcy/.gradle \
./gradlew --offline --no-daemon --max-workers=2 \
  --init-script <QA>/tests/fixtures/android-voice-a3/qa-probes.init.gradle \
  -PqaVoiceSources=<QA>/tests/fixtures/android-voice-a3 \
  testDebugUnitTest --tests vn.live.assistant.giong.QaVoiceReviewTest
```

Không đổi source của voice. Init script chỉ thêm source JVM test ở ngoài checkout.
Ba test này dùng các fake đã có của voice. `finally { p.dung() }` chỉ dọn phiên
test để không giữ khoá dùng chung ở các bản mới; các assertion giữ nguyên.

- d427cfc: ba ca FAIL (tự nghe lại sau LOI và hai ca mất hẹn chốt).
- 63dd86b: ca LOI PASS, hai ca mất hẹn chốt vẫn FAIL.
- 48b663d được chứa trong 99dd68d: ba ca PASS.

Từ 99dd68d, có thể thêm probe khoá bằng
`-PqaVoiceLockSources=<QA>/tests/fixtures/android-voice-lock` và bỏ `--tests`
để chạy cả bộ. Probe riêng `QaVoiceLockTest` kiểm trả sai chủ và đi vòng khoá
qua Tạm dừng/Tiếp tục. Các test đó cần class KhoaNhanDang, không thêm chúng khi
kiểm các bản cũ chưa có khoá. Kết quả cuối cùng ghi trong
`bench/ANDROID-A3-VOICE-REVIEW.md`.

Ca đi vòng khoá FAIL trên 99dd68d, PASS sau a4ae040. Bản cuối a4ae040 chạy cả bộ
với hai source directory QA: 38 PASS (33 có sẵn + 5 QA), không có fail/error/skip.

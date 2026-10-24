# Live Assistant cho Android (A1, L-58)

App "hello" để kiểm cài APK qua `adb`. Kotlin + Jetpack Compose, `vn.live.assistant`, minSdk 34, target/compile 35.
Chưa có tính năng, không xin quyền nào (không INTERNET, micro hay chụp màn hình), không có key.

## Công cụ trên máy (không sudo)

- Android SDK: `~/Android/Sdk` (cmdline-tools 23.0, platform-tools 37.0.1 có `adb`, build-tools 35.0.0, platforms android-35).
- JDK: Temurin 21.0.13+9 ở `~/Android/jdk-21`. Máy chỉ có JRE 21 hệ thống (không `javac`), nên Gradle dùng JDK này qua `JAVA_HOME`.
- Gradle 8.11.1 qua wrapper (`./gradlew`); AGP 8.7.3, Kotlin 2.1.0, Compose BOM 2024.12.01.

## Build

```sh
cd android
export ANDROID_HOME=$HOME/Android/Sdk JAVA_HOME=$HOME/Android/jdk-21
./gradlew --no-daemon assembleDebug
# APK: app/build/outputs/apk/debug/app-debug.apk
```

## Đọc thông số điện thoại (khi đã cắm máy, bật gỡ lỗi USB)

```sh
android/tools/doc-may.sh
```

Chỉ đọc: hãng, model, Android/API, ABI, chip, RAM, màn hình, bộ nhớ trống, pin, TTS và nhận dạng mặc định. Không cài gì.
Cài APK lên máy là bước sau, khi la-lead cho phép: `adb install -r app/build/outputs/apk/debug/app-debug.apk`.

## A2: thử nhận dạng và giọng đọc (la-voice)

Màn hình riêng "A2 giọng" (`vn.live.assistant.a2.A2Activity`, có biểu tượng riêng). Không INTERNET, không mở micro
(quyền `RECORD_AUDIO` chỉ vì `SpeechRecognizer` đòi kể cả khi đưa âm từ file). Kết quả ghi ở thư mục riêng của app
`Android/data/vn.live.assistant/files/a2/out/`.

1. **Kiểm nhận dạng trên máy:** `isOnDeviceRecognitionAvailable`, `createOnDeviceSpeechRecognizer`,
   `checkRecognitionSupport` cho vi-VN (đã cài / đang chờ / chỉ trực tuyến). Không tải gói nào. → `nhan-dang-*.json`.
1b. **Tải gói vi-VN:** `SpeechRecognizer.triggerModelDownload` (API 34, có tiến độ). App không có INTERNET; dịch vụ
   nhận dạng của Google tải, có thể cần chủ dự án xác nhận trên máy và có mạng một lần. → `tai-goi-*.json`.
2. **Bộ câu mẫu:** đưa PCM 16 kHz mono qua `EXTRA_AUDIO_SOURCE` (API 33+) theo nhịp thời gian thực, rồi 1,5 s im;
   ghi chữ, lỗi và độ trễ từ hết âm tới kết quả. → `bo-cau-*.jsonl`. Âm thanh là bộ TỔNG HỢP `tests/fixtures/tts`,
   không bao giờ dùng `data/wer`.
   Từ lần 2 (A06 23:20): MỘT recognizer cho cả bộ, nghỉ 1 s giữa câu (tạo mới ngay sau destroy làm xen kẽ
   server_disconnected); mỗi câu ghi `ready_ms`, `begin_speech_ms`, `end_speech_ms`, `rms_max`, `partial_n`,
   `partial_last` để biết bộ nhận dạng có nghe thấy tiếng từ pipe không (lần 2: 14 câu "ok" nhưng chữ rỗng).
3. **Giọng đọc vi-VN:** liệt kê engine/giọng, cờ `isNetworkConnectionRequired` và "chưa cài"; đo 2 lần (lạnh, ấm) cho
   tối đa 3 giọng đã cài: mỗi giọng 3 câu KHÁC nhau bằng `speak` (câu đầu là lạnh; không đọc lại cùng câu vì engine
   cache) và 1 câu bằng `synthesizeToFile` (file tạm xoá ngay); ms tới bắt đầu tổng hợp, âm đầu tiên, bắt đầu phát,
   xong. **Nút này phát tiếng.** → `giong-doc-*.json`.

4. **Đọc trực tiếp 5 câu:** app hiện từng câu (s0–s4 của `tests/fixtures/tts/manifest.json`), chủ dự án đọc to;
   bộ nhận dạng trên máy nghe **micro**, app **không lưu âm thanh**, chỉ ghi chữ + mốc thời gian → `truc-tiep-*.jsonl`.
   `a2-keo.sh` chấm theo `sid`.

App tạo `a2/in`, `a2/out` ngay khi mở; `a2-day.sh` dừng nếu chưa có (thư mục do `adb shell` tạo thì app không dùng được).

```sh
android/tools/a2-day.sh        # đổi + đẩy bộ câu (cần ffmpeg, adb, app đã cài và mở 1 lần)
# mở "A2 giọng" trên điện thoại, bấm 1, 2, 3
android/tools/a2-keo.sh        # kéo về android/a2-ket-qua/ (không commit) và chấm WER bằng server/voice/wer.py
adb shell am start -n vn.live.assistant/.a2.A2Activity   # mở màn hình từ máy tính
```

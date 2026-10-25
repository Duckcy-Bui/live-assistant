# T6.2c — thời gian từng mẫu pin/nhiệt

Nhánh `la-android-pin-time`, source `11820f8779ca90df41483d09e8f26b93bb597007`, nền main `3f8590065a403d158f6b8d17a3c1d3a7a6793d8e` đúng giao việc lead. Mỗi dòng JSONL mới có schema_version2 + elapsed_ms + wall_ms + bốn chỉ số cũ. Coordinator đóng dấu bằng clock inject ở đầu tick; Android adapter hiện hành nối SystemClock.elapsedRealtime/System.currentTimeMillis. Không dùng timestamp từ sensor hay suy theo số dòng.

Reader mới `MauPin.docJson` nhận cả legacy bốn khóa (schema1 ngầm), elapsed/wall null, không bịa thời gian từ tên file/nhịp60s. V2 bắt buộc clock int64 không âm, đúng khóa/kiểu, không bool/float/null/trùng/lạ. Writer mới không ghi mẫu thiếu clock; tệp cũ không bị đổi/nối lại. Dùng chênh elapsed trong cùng run/boot cho thời lượng, wall chỉ giúp đối chiếu và có thể nhảy. Chưa thêm phép tính %pin/giờ hoặc collector thiết bị.

JSONL lớn hơn nên trần byte tăng từ16384 sang30720 (120×256); kiểm trần cả dòng trước ghi. Trần120mẫu/2giờ, GO riêng mặc định tắt, nhịp60s, private0600/0700, retention7ngày, điều kiện rút cáp/phiên và quyền giữ nguyên. Không thêm chữ hội thoại/key/định danh/bộ nhớ app.

## JVM

Archive `/tmp/la-frontend-pin-time-11820f87`, git archive android+profiles/không.git, sáu file thay đổi khớp byte. Từ archive/android:

```sh
ANDROID_HOME=/home/duckcy/Android/Sdk JAVA_HOME=/home/duckcy/Android/jdk-21 CUDA_VISIBLE_DEVICES= ./gradlew --offline --no-daemon --max-workers=2 :app:testDebugUnitTest --tests 'vn.live.assistant.pin.*'
```

**28 JVM PASS,0failure/error/skip**, Gradle14s/24task. Gồm7testmới:4codec/legacy,2coordinator(clockwallnhảy/mono thực, khôngtinclock sensor),1writer đủ120dòng clock int64 lớn không bị trầnbytecũ chặn. Các ca cũ60s/2giờ/120mẫu/GO/ngoàiphiên/plugged/retention/quyền/link giữ nguyên, chỉ cập nhật kỳ vọng schema2. Unit kiểm clock giả/kho POSIX tạm, không cảm biến/Android FS thật.

Validation/JUnit/Gradle nén + SHA256SUMS ghim bằng chứng. Không full Android suite/lint/APK/device trong việc nhỏ này, không dùng API/key/adb/GPU/CPUhog/mainmerge. Runtime A06/schema2/cảm biến/nhịp/clock thực **UNRUN**. Tài liệu contract `android/tools/PIN-NHIET.md` đã cập nhật schema/legacy, không tự chạy lệnh run-as trong tài liệu.

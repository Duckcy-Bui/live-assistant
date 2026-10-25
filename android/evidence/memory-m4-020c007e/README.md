# T6.5c M4 — tự viết ghi chú cục bộ

Nguồn cuối **020c007e1009656a323d8338659b7331d4f0ea42**, nhánh `la-android-memory-manual`, nền tạm được lead cho phép **1a3ee9763ddae759f34082647b589be7e4fc9782** vì M3 chưa gộp lúc bắt đầu. Lấy đủ ba commit M4 `c11167bf` + `97ccbfee` + `020c007e`; không lấy lại các commit M3 từ nhánh này. Commit bằng chứng sau đó không đổi sản phẩm.

- Tạo ghi chú → form sáu trường → Lưu ghi chú → một hộp Xác nhận/Hủy. Chỉ Xác nhận mới ghi. Hủy hộp trở lại nháp; Hủy form/đổi hồ sơ/ra nền bỏ nháp/token, không lưu nháp. Default master/profile off; mở nháp, mở xác nhận và ghi đều kiểm cờ lại. Không tự bật cờ.
- Nguồn hiển thị **Tự ghi**, schema M1 giữ `scope.kind=manual`, `done[].source=user_reported`. SID/ID riêng cho note tự viết, không lấy phiên/hội thoại đang chạy; scope mốc/đếm0. Giữ nguyên nhãn assistant_said/user_confirmed của note cũ. Form/hộp xác nhận kế thừa Activity FLAG_SECURE/che recents; dialog SecureOn. Chưa kiểm thiết bị.
- Đủ20 bản còn hạn của đúng hồ sơ chặn trước ghi, giữ nháp để người dùng quyết định; không tự xóa/ghi đè hoặc tăng giới hạn. M1 không sửa: đọc count + giữ epoch từ lúc mở nháp, kiểm lại trước ghi, M1 so epoch dưới lock. Nếu writer chen sau check, save bị stale_epoch trước ghi/prune. Không lấy epoch mới để retry. Dọn bản đã hết hạn theo M1 giữ nguyên.
- Token một lần,300giây monotonic, chốt profile/content/epoch/ID, clone list để không đổi nháp đã xác nhận. Chỉ báo đã lưu sau M1 readback thành công. Nội dung bị chặn cho sửa nháp/xác nhận mới; đầy/xung đột/lỗi I/O giữ chữ nhưng khóa lưu, yêu cầu kiểm lại danh sách, không tự tạo bản khác. Lỗi sau ghi có thể đã để lại tệp, không coi lỗi là chưa có gì.

Copy lấy `git show a112039e28406e8db82f56f10fafe6b6971c421d:docs/spec/android-ui-copy.md` §6.8, nhãn trường/lỗi nội dung §6.7. **17 hằng/mẫu chèn tên khớp nguyên văn** trong validation.json. Không sửa copy PO. E-01 M3 vẫn dùng trạng thái đọc hiện tại; mở tạo lỗi không dùng danh sách rỗng cũ để báo rỗng/đầy. Không sửa M1/manifest/build.gradle/GO/tiền/key/STT/engine, không thêm quyền.

## Bằng chứng archive cuối

`/tmp/la-frontend-memory-m4-020c007e`, git archive chỉ android+profiles/không.git. Sáu file M4 khớp byte commit/archive. Lệnh từ archive/android:

```sh
ANDROID_HOME=/home/duckcy/Android/Sdk JAVA_HOME=/home/duckcy/Android/jdk-21 CUDA_VISIBLE_DEVICES= ./gradlew --offline --no-daemon --max-workers=2 clean :app:assembleDebug :app:testDebugUnitTest :app:lintDebug
```

**BUILD SUCCESSFUL54s**,54task/53executed; **426 JVM PASS/0fail-error-skip**, lint **0error/9warning**. Có **16 test mới**:14 controller M4 +2 copy. Dùng kho M1 POSIX tạm thật: mở nháp/Hủy không ghi; xác nhận một bản; nguồn/cloning; token/Hủy/đổi profile/hạn; cờ/master/profile tắt; đủ20,19→20,đầy sau mở; race writer chen giữa check/save; stale epoch; bí mật giả; lỗi sau replace để lại tệp nhưng không tự retry; dọn hạn/clock lùi. Không cộng số test từ các lần chạy trước vào426.

APK `/tmp/la-frontend-memory-m4-020c007e/android/app/build/outputs/apk/debug/app-debug.apk`,**23917499byte**, SHA256 **67dbad7ccf64cb85220c2647a03d1999c4521e8480c480754e746b2407e41042**. TarSHA `f412fa8e101c67cb79ddd121338e8c2cf0fd4b7abd40b1824c46ba96d6bcf8cd`. DEX có TaoGhiChu; quyền APK aapt2 giống hệt M3. JUnit/lint/Gradle nén, quyền APK, validation/SHA ghim kèm. Archive đầu c11167bf/52s và97ccbfee/54s đều426JVM nhưng đã superseded; chỉ dùng APK cuối ở trên.

## Giới hạn

Không model/POST/TTS/API/key/GPU/adb/cài/CPUhog/main merge,0đ. Cờ còn tắt, AM1–AM4/GO riêng. **A06/render/IME/clipboard/recents/chụp/chia sẻ/Android Os/FD/SELinux/kill-reopen UNRUN**. JVM kho POSIX + build/package không chứng minh kho Android/độ bền hay bảo vệ màn thật. Không hứa mã hóa/chống root/adb/camera ngoài/bản sao ngoài app. Contract chi tiết tại `android/tools/NHO-M4.md`; chờ QA/PO review, chưa tự nhận nghiệm thu sản phẩm.

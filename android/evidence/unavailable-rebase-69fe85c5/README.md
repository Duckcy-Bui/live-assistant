# Android sau rebase: giữ a11y và unavailable/count20

**ĐẠT nguồn/JVM/archive.** Nhánh `la-android-unavailable-rebase`, nền main `75750d199c28ec71122948b442a79319946c6bca`, source pin `69fe85c5834f8d8b2e8a230a77234dd71af1c06d`. Copy PO `0e830b88`§6.9. Không gộp/commit main; lead ghép chuỗi và O0/O1 sau report này.

| Commit gốc | Commit trên nền75750d19 |
|---|---|
| a6041ff2 | 5d61ac87 |
| 113a2dd4 | 76766ea8 |
| eed937a9 | 8faa8586 |
| brain15d710d1 | 9e777527 |
| UI2e310d2a | 90e29f1c |
| evidence3f764fa8 | 69fe85c5 |

Giữ nguyên thứ tự lead giao. Bốn hunk conflict trong GhiChuActivity được ghép: logic unavailable/count20/snapshot của UI cùng modifier 48dp/semantics/insets/nhãn của a11y đã có ở main. Không chọn nguyên một phía để bỏ phần kia.

## Kiểm source sau ghép

- MemoryNoteStore/MemorySchema/QuanLyGhiChu giống byte brain15d710d1. CauNho/DanhSachGhiChu/DocDanhSachGhiChu/TaoGhiChu giống UI2e310d2a, gồm count hợp ID notes+unavailable ở snapshot tạo và điều kiện Compose; không mở bản 21 để M1 prune bản cũ.
- MainActivity/Cài đặt/NutXoaKey/KhungNoi/MauTroNang giống byte main75750d19. GhiChu giữ nhãn công tắc cả hàng/Role.Switch/semantics con rỗng, heading/traversal group, safeDrawing/IME, liveRegion polite, trường 56dp và cuộn. Modifier 48dp trong GhiChu 16→17 (thêm nút hàng unavailable), toàn bộ modifier cũ giữ lại qua đối chiếu diff.
- Hàng unavailable chỉ nhãn chung/mô tả và Xóa hai bước, không get/Xem/Sửa/nội dung/scope/session/ngày hoặc fake MemoryNote. Hộp giữ token/counts cùng snapshot, không fallback 0, không retry bằng epoch mới. Cờ tổng/hồ sơ tắt vẫn xoá được. Empty chỉ đúng khi đọc hiện tại thành công và cả hai loại bằng 0.
- 222 file appsrc/profiles của source pin khớp byte archive; manifest/quyền không đổi từ nền. Source-check JSON ghi phạm vi cụ thể; đây là kiểm source, không phải đo bounds/semantics/render trên thiết bị.

## Kiểm thực thi

Archive android+profiles sạch ở `android/build/validation-unavailable-rebase-69fe85c5-20261025/archive` trong worktree; tar/log/APK lưu bền, không /tmp. Tại archive/android:

```sh
ANDROID_HOME=/home/duckcy/Android/Sdk JAVA_HOME=/home/duckcy/Android/jdk-21 CUDA_VISIBLE_DEVICES= ./gradlew --offline --no-daemon --max-workers=2 clean :app:assembleDebug :app:testDebugUnitTest :app:lintDebug
```

**Full: 487 JVM / 67 suite, 0 failure/error/skip; assembleDebug đạt; lint 0 error/9 warning/1 information; Gradle 67s.** Đây là lượt mới trên nền a11y, không dùng kết quả 476 của nhánh cũ làm bằng chứng rebase. Full kết thúc 17:29:11. JSON ghi load1 đầu 0,8745 → cuối 5,2632; guard kiểm <4 ngay trước start. Không CPUhog.

Theo lệnh sau REVOKE Q11, chạy lại **nguyên byte 3 probe QA c64fd6bb**, source SHA `8cd944ba59ec199443daacb755a9eeb4e55345fb4f644d58e6a759302ad03bd1` (overlay chỉ trong archive):

```sh
ANDROID_HOME=/home/duckcy/Android/Sdk JAVA_HOME=/home/duckcy/Android/jdk-21 CUDA_VISIBLE_DEVICES= ./gradlew --offline --no-daemon --max-workers=2 :app:testDebugUnitTest --tests 'vn.live.assistant.nho.QaAndroidRetentionTest'
```

**3 PASS / 0 failure-error-skip; Gradle 11s**, lúc 17:36:35–17:36:47, load1 đầu 1,6299 → cuối 2,2222. Test task thực thi mới: đã bảo tồn output cũ sang qa-pre-go-junit/html để Gradle không trả UP-TO-DATE. Các ca: count 19 safe + 1 unavailable bị profile_full trước write; stale epoch/token không retry; mixed delete/ID trùng. Assertion không đổi. Full JUnit đã lưu riêng trước khi chạy lớp QA; không cộng 3 vào 487 hay coi lượt lọc 3 là full suite.

Lịch sử Q11: lượt QA trước đó 17:30:11–20 đã thoát khi kiểm PID 17:30:42 sau tin GO; timeline đã báo lead để đối chiếu GO thực. Sau đó giữ yên đến REVOKE. Lượt 17:30 không dùng làm bằng chứng sau REVOKE; JSON lịch sử/checkpoint được giữ riêng. Không chạy mới trong khoảng HOLD sau khi xử lý tin GO. Mọi tiến trình Gradle/test của nhiệm vụ hiện đã thoát.

## APK và bước tiếp

APK **23.983.094 byte**, SHA256 `31b919bf94fb303c9857243e9be662195118aa803677aa19ee85843702eb497f`. Path bền trong validation.json, dưới archive/android/app/build/outputs/apk/debug/app-debug.apk. DEX có cả MauTroNang và XacNhanXoaGhiChu. Tar SHA `ac7585a4b2adc23239a878418dd371d9e5bcc5cf220800493031433af66180c8`. APK build trước overlay QA, chưa cài.

Report/evidence UI2e cũ vẫn giữ lịch sử; **report này là bằng chứng dùng để xét nhánh rebase**. Lead lấy chuỗi 6 commit trên75750d19 và commit report mới; không pick lại chuỗi gốc gây xung đột. O1 review riêng `c79870f839c6c198de090155157ca5dc5fca979c` đã ĐẠT 546+8 từ trước; không gộp O1 peer vào nhánh rebase này thay lead.

**UNRUN:** A06/Compose render/TalkBack/touch/font200/IME/Android FS/privacy-recents và nguồn observe thật. Source/JVM/ZIP không chứng minh nghiệm thu runtime hoặc dữ liệu người dùng đã xoá. Không API/key/adb/cài/GPU/hog/bật cờ/GO/merge main. SHA256SUMS ghim artifact trong thư mục trừ chính nó.

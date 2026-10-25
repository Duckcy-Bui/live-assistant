# Android: mục không hiển thị được vẫn xoá được, đếm đủ 20 bản

Nguồn `2e310d2aef893a2da7028b2eee994ae9f02a575b`, nhánh `la-android-memory-unavailable-ui`, tạo từ đúng brain `15d710d1377319beddafb5ee263585be626c54d4` theo lead. Câu chữ lấy bằng git show PO `0e830b88cb42772fe2c5b409528f33e091a90df0`, android-ui-copy.md§6.9; không sửa docs PO. Chỉ 7 file UI/copy/state/TaoGhiChu guard/test đổi; MemoryNoteStore, MemorySchema, QuanLyGhiChu và manifest giữ nguyên byte brain (source-check.json).

## Hành vi

- Compose vẽ unavailable thành hàng chỉ nhãn chung/mô tả đã chốt và một nút Xóa ghi chú. Nhiều hàng đánh số vị trí từ1; ID chỉ dùng key/binding, không in ra nhãn/log. Không gọi get cho hàng này, không dựng MemoryNote giả, không có Xem/Sửa/nguồn/Hết hạn/session/scope/title/content bị chặn.
- Xóa mở một hộp rồi Xác nhận xóa mới thực thi; Hủy không xoá. XacNhanXoaGhiChu giữ token/tổng số/số unavailable từ cùng snapshot, không lấy count từ listing thay đổi hay điền0 khi thiếu. Xóa tất cả dùng tổng ID hai loại và câu Trong số này theo PO. Bắt lỗi lúc mở xác nhận, không đưa exception/nội dung ra UI; stale epoch/token và kết quả chưa xác minh dùng copy hiện hành, không tự retry. Cờ tổng/hồ sơ tắt vẫn xoá được.
- Count dùng hợp ID notes+unavailable, khử trùng giống controller. Dùng cho đầy 20/Tạo ghi chú ở Compose **và TaoGhiChu.snapshot** (kiểm khi mở nháp, xác nhận và ngay trước lưu). 19 safe + 1 unavailable bị profile_full trước mọi ghi/prune. Không đổi giới hạn 20 hoặc M1 prune policy.
- DocDanhSachGhiChu chỉ báo rỗng khi lần đọc hiện tại thành công và tổng hai loại bằng 0. Lỗi/đang đọc không sinh hàng giả, không hiển thị Chưa có ghi chú.

## Kiểm sau reboot

Build trước reboot 16:57 chưa chốt và /tmp bị mất: **không tính kết quả đó**. Source/worktree còn nguyên; tạo git archive android+profiles mới và lưu lâu dài trong worktree dưới `android/build/validation-unavailable-2e310d2a-20261025-1706/`. Root này gitignored; tar/archive/APK/log không ở /tmp. Không lấy source đang sửa hoặc pick nhánh a11y vào archive.

Tại `archive/android`, chạy offline với SDK/JDK máy:

```sh
ANDROID_HOME=/home/duckcy/Android/Sdk JAVA_HOME=/home/duckcy/Android/jdk-21 CUDA_VISIBLE_DEVICES= ./gradlew --offline --no-daemon --max-workers=2 clean :app:assembleDebug :app:testDebugUnitTest :app:lintDebug
```

**SUCCESS 70s;476 JVM/64 suite,0 failure/error/skip;assembleDebug đạt;lint0error/9warning/1information.** Có 12 test mới: 11 GhiChuKhongHienThiTest + 1 copy trong CauNhoTest (không cộng thêm vào 476). Ba hồi quy unsafe 113a2dd4 do brain đưa vào sourceset đều PASS trong full suite. Lint cảnh báo/giới hạn xem XML/txt, không tuyên bố app đạt a11y từ lint.

Test dùng controller/state UI thật và kho POSIX tạm: only-unavailable không rỗng, mixed count/xoá, master/profileoff, hủy giữ byte/epoch, count hộp giữ snapshot cũ/stale token, hợp ID trùng, giới hạn 20 tại mở/xác nhận/lưu. Các ca giới hạn kiểm **0 lần replace/delete**, toàn bộ 20 tệp cũ và epoch giữ nguyên. Copy unit ghim đúng câu PO.

Sau khi lưu XML full, lấy probe QA nguyên byte từ `c64fd6bb9dcac102aec46d82485c116a7ac88e3e`, overlay **chỉ vào archive dùng một lần**, chạy:

```sh
ANDROID_HOME=/home/duckcy/Android/Sdk JAVA_HOME=/home/duckcy/Android/jdk-21 CUDA_VISIBLE_DEVICES= ./gradlew --offline --no-daemon --max-workers=2 :app:testDebugUnitTest --tests 'vn.live.assistant.nho.QaAndroidRetentionTest'
```

**3 PASS/0 failure-error-skip; Gradle 11s**: manualFullGuardMustCountUnavailableBeforeAnyWrite (QA đã báo đỏ trên15d710d1), stale epoch/token, mixed delete/ID trùng. Không đổi assertion. Bản source/SHA và JUnit QA kèm theo; không tính 476 là kết quả của lượt lọc 3 ca. Archive hiện có thêm duy nhất source probe QA; source APK được build trước overlay, 7 file candidate vẫn khớp byte. Muốn chạy full mặc định lại phải tạo archive mới, không nhầm probe overlay với source commit.

## APK và giới hạn

APK **23.950.267 byte**, SHA256 `537993545aaa0b69b6f8a4f0a95971065390a78911df475636b4a27dea8e2c8f`. Đường dẫn bền trong validation.json (`persistent_validation_root/archive/android/app/build/outputs/apk/debug/app-debug.apk`). DEX có XacNhanXoaGhiChu/DanhSachGhiChuKt/GhiChuActivityKt; manifest/quyền sản phẩm không đổi. Tar SHA `d8ff713bc859d316328ab5b539a99d0dd41280cc55843781fab85bf8faed6601`. APK không commit vào Git và chưa được cài; bằng chứng nhỏ/log/JUnit/copy/source/SHA được commit ở thư mục này.

**UNRUN:** Compose render/chạm/TalkBack/font200/IME/A06, FLAG_SECURE/recents và Android FS thật sau xoá. JVM/packaging không chứng minh app không crash trên thiết bị hoặc dữ liệu thật đã được xoá. Test chỉ dùng thư mục tạm tự tạo, không mở note/key owner. Không API/adb/cài/GPU/CPUhog/bật cờ/GO hay gộp main. A11y 01ea9538 là nhánh riêng, không nằm trong APK này; cần lead ghép/review riêng theo lịch.

Bước tiếp: lead xếp QA + PO review nguồn/copy và quyết định gộp. SHA256SUMS ghim mọi artifact trong thư mục trừ chính nó; report là kết quả nguồn/JVM/archive, chưa phải nghiệm thu thiết bị.

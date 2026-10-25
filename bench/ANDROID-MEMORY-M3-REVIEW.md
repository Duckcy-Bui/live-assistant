# M3 — UI quản lý ghi chú Android

Review `7d8ebf40` → **`404b8a71f107a6ecbf40300a58d39d49e269df5e`**, nền `584bb676f9e559eec858d6c93a309e86d6c3de36`; evidence owner `912a823e` chỉ bổ sung báo cáo. **ĐẠT source/JVM trong phạm vi cổng an toàn đã kiểm. E-01 từng mở ở bản này; đã khép source/JVM trên `0f3d2059` theo phụ lục dưới.** Không có blocker mới trong phạm vi này. Chưa kết luận UI/recents/riêng tư trên A06.

## Cổng nguồn

- `GhiChuActivity.kt:39–61`: `FLAG_SECURE` trước nội dung, tắt screenshot recents, autofill loại trừ con; phủ đen native trước `super.onPause()`, bỏ composition giữ note/nháp/token và thay generation khi resume. Không `rememberSaveable`, log/nội dung Intent hay tự xuất note trong mã mới. Dialog xóa đặt `DialogProperties(securePolicy=SecureFlagPolicy.SecureOn)`.
- Manifest thêm Activity **non-exported**, `excludeFromRecents=true`; manifest đã đóng gói APK xác nhận hai giá trị đó. Bảy quyền source không đổi so nền; APK vẫn có 7 quyền app + quyền receiver nội bộ AndroidX. Không đổi NSC/đích mạng.
- `CoNho.kt`: cờ riêng `files/a5/in/memory-ui.json` thiếu/sai → false; chỉ schema đúng boolean true, tệp thường 0600 cùng owner/1 link, không symlink file/cha, tối đa 256 byte. Không tự tạo cờ, không biến cờ UI thành GO hoặc bật model.
- `QuanLyGhiChu.kt:15–28`: list/get không cần master/profile bật; lưu và bật profile kiểm lại master + `choGhi`. Lưu chỉ revision >0 của bản đã đọc, giữ ID/SID/scope/epoch/revision; M1 thực thi CAS. Không có đường tạo note mới của controller hoặc gọi tóm tắt/POST/model/TTS. Chỉ mở kho qua `MemoryNoteStore.forApp(activity, flag)`; không lấy path/nội dung Intent.
- `:30–50`: xóa cần token đúng controller/step, profile/IDs/epoch; token một lần kể cả I/O lỗi; hạn monotonic từ bước đầu, 300.000 ms từ chối; Hủy/đổi profile/dispose vô hiệu. Nút Xóa mở **một** dialog, xác nhận thực thi là thao tác thứ hai của người dùng, đúng copy PO. Không tự retry bằng epoch mới; không báo thành công nếu kho báo lỗi.
- Tắt cờ vẫn xem/xóa kho cũ; controller không cho sửa dù callback `choGhi` trả true nếu master vốn false. Tắt hồ sơ không xóa/đổi hạn note. Form giữ nguồn `done` cũ, mục tự thêm là `user_reported`. Không sửa M1, brain/ledger/GO/STT/profile hoặc quyền Android.

## Bằng chứng QA thực chạy

Archive sạch `/tmp/qa-m3-404b8a71` từ Git, chỉ `android/` + `profiles/`, **266 file SHA giữ nguyên** trước/sau probe. `local.properties` chỉ chỉ SDK. JDK21/Gradle `--offline --no-daemon --max-workers=2 clean assembleDebug testDebugUnitTest lintDebug`; không CPU hog.

| Kiểm | Kết quả |
|---|---|
| Build archive nguyên bản | BUILD SUCCESSFUL, **1 phút 1 giây** |
| JVM nguyên bản | **402 PASS**, 0 failure/error/skip; giữ XML đầy đủ trước inject probe |
| Lint | **0 error / 9 warning** |
| Bốn test QA bổ sung trong archive riêng | **4 PASS**, 0 failure/error/skip |
| Kiểm APK | **23.868.347 byte**, SHA256 `b1b129a4ad48b726d71f79d75c358622b1ab0d3cf3282f5d25b0ed4dd5e9e1da`, trùng artifact owner |
| aapt2 + diff manifest | Activity không export/exclude recents; không thêm quyền source |

Probe bổ sung dùng kho POSIX tạm thật với dữ liệu giả: token không dùng qua controller khác/replay; 299.999 ms còn hợp lệ/300.000 ms bị chặn; master off không nâng quyền dù callback true, vẫn tắt hồ sơ/xóa được; cờ sai kiểu/duplicate key/0644 không mở và không tạo kho. Không dùng dữ liệu/đường kho owner.

Lần compile **probe QA** đầu dùng `Files.writeString`, không có trong stub Android nên compile thất bại; đã giữ log đỏ, đổi riêng probe sang `Files.write(bytes)`, rồi 4 test đạt. Đây không phải lỗi ứng viên và không thay thế kết quả build nguyên bản 402 PASS đã có trước đó.

## Điểm mở và giới hạn

**Tình trạng E-01 ở bản `404b8a71`:** `GhiChuActivity.kt:143/:179/:82–94` có thể hiện “Chưa có ghi chú” cùng lỗi/đang đọc. Lượt 402 JVM/controller phía trên chưa đóng E-01 và không chứng minh render Compose đúng khi lỗi/đang tải. Kết quả kiểm commit sửa được ghi riêng ở phụ lục, không thay kết quả lịch sử.

Recents, ảnh chụp/chia sẻ, dialog/IME/clipboard, Android Os/FD/SELinux, kill/reopen và hiệu quả xóa nháp khi lifecycle thật: **UNRUN**. Cờ mặc định vẫn tắt; kho M1 cục bộ không được nhận là mã hóa. Chưa nối M2 hoặc tóm tắt, chưa duyệt mở cờ/AM1–AM4/GO. Không adb, API/GET/key thật, GPU, cài máy hay merge main.

Evidence `bench/results/android-memory-m3-404b8a71/` có log nén, XML 402 + 4, lint, aapt2, SHA archive và manifest evidence. Probe nguồn tại `tests/fixtures/android-memory-m3/`, chỉ inject vào archive QA, không sửa nhánh frontend.

## Phụ lục E-01 — 25/10/2026, `923d68b7` + `0f3d2059`

**ĐẠT, khép E-01 ở mức source/JVM** trên `0f3d205932965e59e3d0ad66a5dac12014b460e5`. HEAD evidence `1a3ee9763ddae759f34082647b589be7e4fc9782` chỉ thêm báo cáo. Rà đúng điều kiện PO `f27bc896`, không đổi copy và không mở cờ.

- Diff code chỉ `DocDanhSachGhiChu.kt`, `GhiChuActivity.kt`, test trạng thái mới. Trạng thái phân biệt chưa đọc/đang đọc/thành công/lỗi; bắt đầu đọc bỏ kết quả cũ trước I/O. Chỉ thành công rỗng có `hienRong=true`; Activity còn yêu cầu `!busy`. Retry đồng thời bỏ thông báo cũ ngay khi bắt đầu thao tác.
- Thành công/lỗi của yêu cầu đọc chỉ được nhận khi đang chờ **đúng số lần và hồ sơ**. Callback trùng/muộn không thay kết quả đã chốt. Đổi hồ sơ bỏ kết quả cũ; exception đi theo nhánh lỗi, không chuyển thành danh sách rỗng. Đường `chay` lỗi đọc cũng xóa kết quả trước khi hiển thị thông báo.
- Copy PO, cờ/controller, manifest/Gradle không đổi byte. Phần lifecycle/FLAG_SECURE của Activity và phần dialog SecureOn/form giữ nguyên byte; không đổi tiền/GO/network/model hoặc tạo note.

QA trích archive mới `/tmp/qa-m3-e01-0f3d2059`: **275 file SHA giữ nguyên**, chỉ thêm SDK local.properties ngoài manifest nguồn. `clean assembleDebug testDebugUnitTest` offline: **410 PASS, 0 fail/error/skip**, build **26 s**, gồm đủ 8 regression mới. Sau đó inject riêng hai test QA: **2 PASS**, kiểm callback A→B→A không nhận A cũ, callback trùng, lỗi→retry→thành công và lỗi muộn không ghi đè. Không cộng chúng thành một lượt full 412.

APK **23.868.347 byte**, SHA256 **`0892cab6ea76477568703031c31d0f0678a61297a516aefcfd3547ecc3121abc`**, trùng owner. Lint không chạy lại trong recheck hẹp này: QA 0 lỗi/9 cảnh báo ở `404b8a71` và owner 0 lỗi/9 cảnh báo ở `0f3d2059` được giữ đúng nguồn, không nhận là số QA mới.

Evidence mới `bench/results/android-memory-m3-e01/` giữ XML full410 trước inject, XML QA2, log build/probe nén, SHA archive và các ranh giới không đổi. Probe tại `tests/fixtures/android-memory-m3-e01/`. Không sửa worktree frontend, không CPU hog/API/key/GPU/adb/cài; render Compose/A06/recents/Android FS vẫn **UNRUN**, review không thay GO hoặc nghiệm thu thiết bị.

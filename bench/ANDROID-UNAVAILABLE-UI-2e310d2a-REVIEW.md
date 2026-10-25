# UI unavailable/count20: kiểm 2e310d2a + 3f764fa8

**ĐẠT source/JVM; khép P2 count M4 tại QA c64fd6bb.** Source `2e310d2aef893a2da7028b2eee994ae9f02a575b`, report/evidence `3f764fa8`, nền brain `15d710d1377319beddafb5ee263585be626c54d4`. Không thấy blocker mới trong phạm vi; Compose/A06/TalkBack/AndroidFS runtime vẫn UNRUN. QA không cài/ADB/API/GPU/CPUhog hoặc sửa main/peer.

## Count và cổng trước ghi

`DanhSachGhiChu.kt:tongSoGhiChu` lấy hợp ID notes+unavailable, khử trùng cùng tập controller; không dựng MemoryNote giả. Compose dùng tổng đó cho nhãn đầy/nút tạo/xóa tất cả. `DocDanhSachGhiChu.hienRong` chỉ true khi lần đọc hiện tại thành công và tổng=0; only-unavailable không thành rỗng, lỗi/đang tải không sinh hàng giả.

`TaoGhiChu.snapshot` dùng cùng tổng ở mở nháp, xác nhận và ngay trước lưu; 19safe+1unavailable trả profile_full trước save/prune. Giữ epoch/CAS, master/profile flag, token/xác nhận/timeout cũ, không đổi max20 hoặc M1 prune. Test candidate kiểm 0 replace/0 delete, epoch và20file giữ nguyên khi đầy; chặn cả writer làm đầy sau mở nháp hoặc sau xác nhận.

**Ba probe c64fd6bb nguyên byte đều PASS** trên archive này. Ca `manualFullGuardMustCountUnavailableBeforeAnyWrite` từng FAIL trên15d710d1 nay PASS: 19safe+1unavailable không mở được nháp. Hai ca staleepoch/token một lần và xóa mixed+ID metadata trùng vẫn PASS. Không thay expectation, xfail/ignore hoặc sửa probe lịch sử.

## Hàng bị chặn và xóa

- Row `GhiChuKhongHienThi` chỉ nhận số thứ tự/nhieu/enabled/callback; chỉ vẽ nhãn/mô tả chung và nút Xóa ghi chú. Không nhận MemoryNote/NoteRead, không get/content/title/scope/session/expiry/rawreason/log; ID chỉ dùng key/binding nội bộ. Không Xem/Sửa/nguồn/Hết hạn trên row này.
- Copy đúng PO `0e830b88cb42772fe2c5b409528f33e091a90df0` §6.9; nhiều mục đánh số hiển thị từ1, không lấy ID làm nhãn. Xóa tất cả giữ tổng/sốunavailable từ **đúng snapshot gắn token**, thêm câu Trong số này theo PO; không đọc lại count từ listing khác hoặc điền0 khi lỗi.
- Bấm Xóa mở hộp; Xác nhận mới thực thi, Hủy không xóa. Token/epoch/profile được controller kiểm, stale không retry; master/profileoff vẫn xóa được. AlertDialog SecureOn, FLAG_SECURE/recents/autofill/lớp che onPause và bỏ state/token khi đổi profile/rời app được giữ. Không có fake MemoryNote hoặc đường gửi nội dung unavailable tới model.
- MemoryNoteStore/MemorySchema/QuanLyGhiChu **không đổi byte so brain15d710d1**. Manifest/Gradle/NSC/brain/ledger/GO/profiles/network/default flags không đổi trong delta UI. Guard filesystem/metadata/retention không bị sửa để làm UI xanh.

## Archive, JVM và APK

`git archive 3f764fa8 android profiles` vào `.scratch/android-unavailable-ui-3f764fa8/archive`, **368fileSHA nguồn giữ** trước/sau test, thêm SDK local.properties riêng. Source sản phẩm bằng2e310d2a; phầnreport3f không vào app source.

- Clean offline assembleDebug + testDebugUnitTest: **476 PASS/0fail/error/skip,40s**; load1 đầu**2,33<4**, cuối4,42. Ba regression unsafe113a2dd4 nằm trong476, không cộng lại. Không lint lại trong scope này.
- Sau lưu full XML, overlay riêng source QA từ c64fd6bb, chạy lọc: **3 PASS/0fail/error/skip**; load đầu**2,99<4**, số cuối lưu trong qa-summary. Không coi lượt lọc3ca là full suite hoặc sửa source APK đã build. Không chạy build/test thêm sau đó.
- APK clean **23950267byte**, SHA **537993545aaa0b69b6f8a4f0a95971065390a78911df475636b4a27dea8e2c8f**, khớp frontend. Artifact bền trong archive trên, không cài. Chỉ dùng APK clean git archive làm mốc cài/so theo [report tái lập](APK-REPRO-15d710d1-REVIEW.md); không suy APK này đã gồm các nhánh/main gộp khác.

[Source/check/SHA](results/android-unavailable-ui-2e310d2a/SHA256.json), [build](results/android-unavailable-ui-2e310d2a/clean-build-summary.json), [ba probe](results/android-unavailable-ui-2e310d2a/qa-summary.json). [Probe lịch sử nguyên bản](../tests/fixtures/android-retention-review/QaAndroidRetentionTest.kt), [report P2 cũ](ANDROID-MEMORY-RETENTION-15d710d1-REVIEW.md). Chờ lead gộp và review APK main theo lane riêng; QA không tự gộp/đưa lên thiết bị. DỪNG heavy work, giữ sẵn máy yên khi lead GO Q11 lượt4.

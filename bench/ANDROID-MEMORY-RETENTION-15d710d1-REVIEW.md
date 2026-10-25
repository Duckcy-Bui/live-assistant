# Review Android retention 15d710d1

**ĐẠT source/JVM phần kho retention + controller xóa; CHƯA ĐẠT tích hợp toàn app vì P2 count M4 chưa cộng unavailable.** Pin `15d710d1377319beddafb5ee263585be626c54d4`, nền `5be994b048d1605b7f4166f1a14c4e66942a0fc1`. Compose/câu chữ/count là phần frontend làm tiếp theo phân vai, chưa thuộc commit này. Không thấy lỗi mới ở nhánh metadata-only được giao; không gọi APK/app hoàn chỉnh đã đạt.

## P2 tích hợp count: cần sửa cả controller tạo, không chỉ Compose

`android/app/src/main/java/vn/live/assistant/nho/TaoGhiChu.kt:18` vẫn dùng `rows.notes.size >= MAX_NOTES`. Sau thay đổi NoteListing, 20 bản =19safe+1unavailable chỉ bị đếm19; `creator.mo("chung")` mở được nháp thay vì trả `profile_full`. Các kiểm lại của xacNhan/luu cũng gọi cùng snapshot. Nếu sau đó lưu note mới, đường M1 có thể prune bản cũ khi vượt20; đó là suy từ source, chưa chạy thao tác save bản21 trong probe QA.

`GhiChuActivity.kt:186–187` cũng chỉ đếm notes cho thông báo đầy/nút tạo. Frontend đang nối UI/count unavailable; phải sửa **TaoGhiChu controller** cùng UI, giữ snapshot+epoch và chặn trước mọi save. Không yêu cầu đổi M1 prune/retention policy.

[Probe QA](../tests/fixtures/android-retention-review/QaAndroidRetentionTest.kt) với kho POSIX tạm: `manualFullGuardMustCountUnavailableBeforeAnyWrite` **FAIL** trên15d710d1, đúng expectation `profile_full` cho19safe+1unavailable. Không xfail/ignore/đổi assertion thành chấp nhận. Đã báo lead/frontend trước kết luận. Hai probe khác **PASS**: token xóa unavailable cũ bị writer làm stale và không retry token; tập metadata ID trùng không gây xóa lặp, xóa toàn hồ sơ mixed safe+unavailable đúng.

## Phần retention đạt

- `NoteListing.unavailable` chỉ gồm `UnavailableNote(id, profileId)`, defaultempty; không title/content/scope/session/rawreason. Không tạo MemoryNote giả. `notes` chỉ bản qua content validator; get unavailable→unsafe_content. Các test kiểm trường instance, không echo sentinel Bearer vào listing.
- `NoteSchema.metadata` vẫn kiểm envelope/JSON giới hạn/version/confirmed/id/profile/session/revision/scope/timestamp/expiry30ngày; không decode content. `stored` kiểm ID/hồ sơ khớp đường tệp trước phân loại. Lỗi filesystem/envelope không bị nuốt thành unavailable. Chỉ lỗi phần content được phân loại sau metadata hợp lệ.
- TTL/quota/prune đếm cả metadata unsafe/malformedcontent, không gia hạn hoặc rewrite note. Masteroff vẫn xem/xóa/dọn; effective_now/last_seen_at và rollback giữ. Note hết hạn đúng biên bị dọn; không phải đợi đọc được content. Guard symlink/hardlink/quyền/oversize/envelope giữ, không xóa tệp không đủ metadata.
- `QuanLyGhiChu.batDauXoa` hợp ID notes+unavailable, kiểm hồ sơ, giữ xác nhận hai bước/300s/token một lần/epoch/lock và không retry. `erase` không đổi, vốn không phụ thuộc decode/clock; đường mới cho UI mở mới lấy được snapshot để xác nhận. No network/model/POST/key/ledger/GO/profile/cờ mới.

## Build và JVM từ git archive sạch

Archive android+profiles tại `/tmp/qa-android-retention-15d710d1`, **353 file nguồn SHA giữ nguyên** trước/sau probe. SDK local.properties riêng; Gradle offline `clean assembleDebug testDebugUnitTest`: **464 PASS/0fail/error/skip,47s**. Không lint thêm vì yêu cầu là archive+JVM. Ba hồi quy frontend `113a2dd4` được xác minh **nguyên byte** (fixture và regression chuyển vào sourceset), đều PASS trong464; không lấy số3FAIL baseline của frontend làm test QA mới.

Thêm lớp QA vào riêng archive, không sửa353file: **3 test,2 PASS/1 FAIL** như trên; raw đỏ được giữ. Đây là P2 tích hợp đã biết count, không phủ nhận13ca retention mới của candidate đã xanh. Không chạy full suite lần nữa.

APK QA **23950267byte**, SHA `aa6d11e2397650f158f280c1aa26cb4b3efbca205d655ad7d12d66fed56b4241`. Hash khác APK owner `4455c5f89a189241deb4e82ee3cd7dcf76337f2236b6e378e0c9d7ec04b1a804`; kiểm164ZIPentry cùng tên, khác payload **classes8.dex**. Chưa xác định nguyên nhân binary khác, không gọi là chỉ khác ZIPcontainer và không thay bản cài owner bằng APK QA. Source archive đã ghim đúng Git; manifest/Gradle/NSC/config/profiles không đổi so nền. Trước cài bản tích hợp cần build/pin APK riêng theo lane lead.

[Evidence/SHA](results/android-retention-15d710d1/SHA256.json), [summary](results/android-retention-15d710d1/qa-summary.json), [build](results/android-retention-15d710d1/clean-build-summary.json). Không API/GPU/ADB/cài/CPUhog/realnote/peeredit/mainmerge. JVM dùng adapter POSIX; Os/PFD/SELinux/Compose/A06 vẫn UNRUN. Chờ frontend nối UI/count rồi kiểm lại đúng phần đổi; chưa khép P2 toàn app.

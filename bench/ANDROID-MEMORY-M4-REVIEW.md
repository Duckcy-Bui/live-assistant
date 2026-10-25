# M4 — tự viết ghi chú cục bộ

**ĐẠT source/JVM trong phạm vi `1a3ee9763ddae759f34082647b589be7e4fc9782..1a5cfc3123058375b90047ce135fdda89a3803e6`.** Ba commit source `c11167bf` + `97ccbfee` + `020c007e1009656a323d8338659b7331d4f0ea42`; HEAD chỉ thêm evidence. Không blocker mới trong phạm vi kiểm. Không lấy lại M3 từ nhánh này, không thay kết luận A06/riêng tư bằng JVM.

## Cổng 20 bản và writer chen giữa

- `TaoGhiChu.kt:13–20`: kiểm master hiện tại, đọc danh sách đúng hồ sơ đã lọc hạn, yêu cầu hồ sơ bật và **count <20**. Không coi lỗi đọc là danh sách rỗng. Cùng cổng được dùng khi mở nháp, mở xác nhận và trước ghi.
- `:22–37`: nháp giữ epoch từ lúc mở, ID riêng; `checkBan` không lấy epoch mới để tự retry. Snapshot count lại trước `save`; nếu writer chen sau snapshot, **M1.save so epoch dưới khóa kho**, trước ghi note. Đây là CAS kế thừa, không sửa M1 hoặc dựa vào prune để thi hành giới hạn.
- `:39–58`: chỉ token đang chờ của đúng nháp, một lần và còn hạn 300 giây monotonic mới được ghi; tiêu thụ token trước I/O. `save` dùng revision0/confirmed=true chỉ sau bước xác nhận. Lỗi không rõ sau ghi khóa nháp/token để không tự tạo bản khác; không suy exception nghĩa chưa ghi.
- Cổng đầy chặn **ghi note mới**; M1 vẫn có thể ghi metadata đồng hồ hoặc dọn bản hết hạn theo chính sách vốn có. Không tuyên bố không có mọi I/O khi count đầy. Trong ca đầy đã kiểm, không có note write/delete/prune, 20 bản và epoch giữ nguyên.

## Xác nhận, cờ và phạm vi cục bộ

`GhiChuActivity` mở form RAM trước; nút Lưu tạo snapshot xác nhận, **chỉ nút Xác nhận trong dialog mới gọi `m.tao.luu`**. Hủy dialog hủy token; Hủy form/đổi hồ sơ/dispose hủy nháp/token. Không tự lưu nháp hoặc tạo nền. Mỗi bước `mo/xacNhan/luu` kiểm cờ tổng + callback đọc lại cờ và trạng thái hồ sơ; master/profile mặc định tắt. M3 xem/xóa vẫn giữ khi tắt, không thêm cờ/GO/quyền.

Nội dung xác nhận clone danh sách; `done.source` bị ép `user_reported`, hiển thị Tự ghi; ID/SID riêng `manual-<id>`, scope manual/mốc đếm0, không suy từ hội thoại đang chạy. M1 chốt UTC/hạn khi save. Nhãn assistant_said/user_confirmed của ghi chú cũ giữ nguyên. Lỗi schema trước ghi cho sửa và xác nhận token mới; không dùng model để sửa nội dung.

M1 source, manifest, Gradle, NSC, cờ M3, controller sửa/xóa, trạng thái E-01 và profiles **giữ nguyên Git object so nền**. Không đổi brain/ledger/giá/GO/STT/model/token. Prefix lifecycle của Activity giữ nguyên `FLAG_SECURE`/recents/autofill/phủ đen; dialog lưu mới và dialog xóa đều `SecureOn`. Luồng mới chỉ gọi kho cục bộ, không có model/POST/TTS.

## QA thực chạy

Archive Git riêng `/tmp/qa-m4-1a5cfc31`, chỉ android/profiles, **293 file SHA giữ nguyên** trước/sau probe; local.properties chỉ chỉ SDK. JDK21/Gradle offline/no-daemon/max-workers2, `clean assembleDebug testDebugUnitTest lintDebug`, không CPU hog.

| Kiểm | Kết quả |
|---|---|
| Build archive | BUILD SUCCESSFUL **49 s** |
| JVM nguyên bản | **426 PASS**, 0 fail/error/skip; gồm đủ 16 test M4 mới |
| Lint | **0 error / 9 warning** |
| Bốn probe QA inject sau build | **4 PASS**, 0 fail/error/skip |
| APK | **23.917.499 byte**, SHA256 `67dbad7ccf64cb85220c2647a03d1999c4521e8480c480754e746b2407e41042`, trùng owner |
| aapt2 | Quyền giống M3: 7 quyền app + receiver nội bộ AndroidX |

Probe độc lập dùng kho M1 POSIX tạm thật, dữ liệu giả:

1. Mở/xác nhận nháp ở19, writer khác thêm bản20; M4 từ chối save/mở mới; **0 note write, 0 delete**, đúng 20 bản và epoch không đổi sau chặn.
2. Writer **sửa bản cũ, count vẫn19**, chen đúng sau kiểm count và trước M1.save; M4 bị `stale_epoch`, giữ cập nhật của writer, không xuất hiện ID mới. Token không dùng lại.
3. Hai nháp M4 cùng epoch ở19, cả hai xác nhận chưa ghi; nháp thứ nhất thành bản20 với removed=0, nháp thứ hai bị chặn; giữ đủ bản cũ, không tạo/prune bản21.
4. Đọc count trước ghi báo storage_error; không suy count0 để ghi, token tiêu thụ, kho vẫn rỗng.

Owner14 controller +2 copy và QA4 được ghi riêng; không cộng thành một lượt full430. XML full426 được giữ trước inject probe. Evidence `bench/results/android-memory-m4/`, probe `tests/fixtures/android-memory-m4/`, có manifest SHA nguồn/evidence và các ranh giới Git không đổi. Không sửa worktree peer hay M1 để chạy test.

## Giới hạn

JVM dùng adapter POSIX tạm; Android Os/FD/SELinux, kill/reopen, render/IME/clipboard/recents/chụp/chia sẻ và thao tác xác nhận trên A06 **UNRUN**. Kiểm cờ tại các bước không được mô tả thành cam kết thu hồi một ghi đã được xác nhận/đang commit. Default vẫn off; không mở AM1–AM4/GO, không cài/adb/API/key thật/GPU/hog/merge/push.

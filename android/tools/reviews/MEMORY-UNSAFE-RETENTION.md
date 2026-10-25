# M1: quyền xóa và TTL không phụ thuộc nội dung đọc được

Nền `5be994b048d1605b7f4166f1a14c4e66942a0fc1`. Theo lead, tiếp lỗi frontend `113a2dd4` / report `eed937a9`; tương ứng PC `b96289a7`. Chỉ kho/schema + nhánh chọn ID xóa của controller. Không đổi Compose, câu chữ, cờ, mạng/model/tiền/GO.

`NoteListing` thêm `unavailable: List<UnavailableNote> = emptyList()`. Mỗi mục chỉ có `id`, `profileId`; không title/content/scope/session hoặc exception nguyên văn. `notes` chỉ gồm bản đã qua kiểm nội dung. `get` với ID unavailable ném `NoteError("unsafe_content")`; không có MemoryNote giả. Frontend cần dùng unavailable để vẽ mục “không hiển thị được”, cho xóa và tính số mục; phần UI chưa nằm trong commit này.

`NoteSchema.metadata` kiểm JSON có giới hạn, đúng envelope/version/confirmed/id/profile/session/revision/timestamps/scope, không parse/validate trường content. `prune` và TTL dùng metadata, gồm cả note unsafe/malformed content và đếm đủ quota 20. Tất cả I/O vẫn qua adapter/lock/quyền/hardlink/symlink; không thay FD ownership. Mọi hạn/timestamp vẫn dùng effective_now/last_seen_at, không gia hạn note cũ, tắt master vẫn đọc/xóa/dọn như M1.

`list` chỉ chuyển lỗi nội dung thành unavailable sau khi metadata và I/O đã hợp lệ. Tệp sai envelope/quyền/JSON quá lớn vẫn báo lỗi, không giả thành mục nội dung bị chặn, không tự xóa tệp không đủ metadata. `save/get` vẫn lọc nội dung; session trùng của note unavailable vẫn chặn. `erase` không đổi: xác nhận/epoch/khóa/tệp vẫn nguyên, xóa không đòi đọc content/clock.

`QuanLyGhiChu.batDauXoa` chỉ đổi kiểm profile và tập ID: hợp của notes/unavailable. Giữ nguyên token một lần, bước xác nhận, hạn 300s, epoch, xóa toàn hồ sơ hay một ID. Không tự retry.

## Kiểm

Ba hồi quy frontend được lấy **nguyên byte** từ `113a2dd4` (fixture + file regression ngoài sourceset đưa vào sourceset test trong ứng viên). Trên nền chưa sửa cả 3 FAIL; không xfail/ignore. Thêm 10 ca riêng: chỉ ID/không echo, safe sibling byte nguyên, disabled/rollback/TTL đúng biên, xóa một ID/xác nhận/epoch/token, content sai dạng, quota 20/session trùng, envelope/tệp không được nới.

Lệnh offline: `ANDROID_HOME=/home/duckcy/Android/Sdk JAVA_HOME=/home/duckcy/Android/jdk-21 ./android/gradlew -p android --offline testDebugUnitTest assembleDebug`.

Kết quả cuối: **464 JVM PASS / 0 fail / 0 error / 0 skip + assembleDebug, 53 s**. Lần full đầu 463 PASS/1 FAIL do assertion fixture phản chiếu tính nhầm trường static `$stable` do Compose compiler sinh; đã sửa chỉ xét trường instance, giữ log đỏ. Ba hồi quy frontend xanh cả hai lần sau fix. Không sửa production để bỏ lỗi test.

SHA log/JUnit ghi ở `MEMORY-UNSAFE-RETENTION-EVIDENCE.json`. Không adb/cài/thiết bị thật/API/GPU/kho note thật. JVM POSIX không chứng minh Os/SELinux Android runtime; UI Compose chờ frontend.

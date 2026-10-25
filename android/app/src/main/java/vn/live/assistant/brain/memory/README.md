# Kho nhớ Android M1 — mặc định tắt, chưa nối app

Nền `f0fb36ae`. Theo plan `56849444`, review riêng tư PO `73482fc1` (điểm R3) và chốt đồng hồ của lead ngày 25/10/2026. Không nhập kho PC hoặc đồng bộ hai máy. Không UI, model, key, mạng, TTS, nguồn hội thoại, ledger hoặc quota tóm tắt trong gói này.

## API và cờ

`MemoryNoteStore.forApp(context, enabled = false)` chỉ lấy `applicationContext.filesDir`. Không nhận đường dẫn từ Intent/UI. Chưa có caller sản phẩm; mỗi controller tương lai giữ một instance trên luồng I/O. Cờ tổng cố định ở instance, mặc định false; khi đổi cờ phải đóng controller cũ rồi tạo instance mới, không giữ instance đã bật để lách cờ. Không tự bật profile khi mở master.

- `list(profile)` → `NoteListing(state, notes, clockRollback)`, đã lọc/dọn hạn.
- `get(profile, id)` → `NoteRead(note, state, clockRollback)`; không có/đã hết hạn → `not_found`.
- `setProfileEnabled(profile, enabled, epoch)` → state mới; bật cần master, tắt vẫn được khi master off. Mỗi profile khởi đầu `{epoch:0, enabled:false}`.
- `save(..., epoch, revision, confirmed)` → `NoteSaved(note, state, removed, clockRollback)`. Tạo mới dùng revision 0; sửa phải đúng revision, session và scope gốc. Caller sinh UUID32 bằng `newNoteId`; cùng SID/profile chỉ một note còn hạn. `confirmed=true` là xác nhận cục bộ bắt buộc.
- `delete(profile, ids, epoch, confirmed)` hoặc `deleteAll(...)` → state mới. Master/profile off vẫn xóa được. Xóa không phụ thuộc giờ máy nên vẫn thực hiện khi đồng hồ lỗi/lùi. Không đụng ledger. Lỗi giữa chừng không trả thành công.
- `cleanupExpired()` phục vụ vòng đời app tương lai. Mọi list/get/save/toggle cũng dọn khi truy cập; chưa có service/timer nền. Khi nối M2, gọi lúc mở và ít nhất mỗi 24 giờ nếu app còn hoạt động. App bị dừng không có cam kết xóa vật lý ngay đúng phút hết hạn.

Kho chưa tồn tại + master off: list rỗng, xóa rỗng; không tạo memory/profile/state/lock. Kho đã tồn tại + master off: vẫn xem/xóa, cập nhật watermark và dọn hạn; không tạo profile mới, không lưu note mới. Xem/tắt/mở không gia hạn. Boolean `confirmed` chưa thay thế UI/token xác nhận xóa 300 giây: phần đó thuộc controller M2, chưa được nối.

## Dữ liệu và thời hạn

```text
files/memory/v1/.lock
files/memory/v1/.meta.json              {version:1, last_seen_at:<UTC giây>}
files/memory/v1/<profile>/.state.json    {version:1, epoch, enabled}
files/memory/v1/<profile>/<uuid32>.json
```

Bốn profile: chung, code, nestwidget, viet-tai-lieu. Metadata note v1 giữ các khóa PC: version/id/session_id/profile_id/revision/created_at/updated_at/expires_at/confirmed/content/scope. Android ghi và nhận timestamp giây nguyên, scope ms nguyên không âm (không nhập timestamp float từ kho PC). `expires_at` bắt buộc đúng `updated_at + 30*86400`. Content giữ title/goal/done/pending/next_step/uncertain, done.source đóng 3 giá trị PC. Scope manual/available_session/tail_only, đếm/mốc không tự suy thêm.

Giới hạn PC: title 8 từ/80 code point, done≤3, pending≤2, uncertain≤2, next_step≤160 code point, tổng≤1500 code point, file≤8192 byte UTF-8. NFC và strip chỉ áp note, không thay prompt T6.5b. JSON khóa trùng/lạ, sai kiểu, UTF-8 lỗi, surrogate lẻ bị từ chối. Bộ lọc mẫu credential/transcript/HTML/code fence/binary chạy trước lưu; không bảo đảm nhận biết mọi bí mật. Không có POST nên cổng lọc nguồn trước model (PO R1) chưa triển khai ở đây.

`last_seen_at` chỉ tăng; `effective_now = max(wall_seconds, last_seen_at)` cho mọi tính hạn và timestamp save/update. Clock lùi vẫn đọc/lưu, trả `clockRollback=true` trong list/get/save; không sửa timestamp note cũ chỉ vì đọc. Save có xác nhận dùng effective_now nên nhiều save trong lúc wall còn lùi không đẩy hạn tăng từng lần. Mất metadata ở kho đã có dữ liệu bị `invalid_state`, không dựng watermark 0; vẫn cho xóa rõ ràng.

Mỗi profile giữ 20 note sống; khi lưu note thứ 21 dọn note updated_at cũ nhất. Nếu cùng giây, ưu tiên giữ note vừa lưu; phần còn lại sắp ID ổn định. Dọn/xóa/save/toggle tăng epoch bền vững trước thay dữ liệu, chống thao tác cũ hồi sinh note. Không tự lấy epoch mới rồi ghi đè. Đọc lại trước báo lưu thành công. Nháp không nằm trong kho này.

## Adapter Android và giới hạn kiểm chứng

`AndroidNoteFiles` dùng `Os.open(...O_NOFOLLOW|O_NONBLOCK|O_CLOEXEC)` rồi `fstat`; kiểm UID, loại file, quyền **chính xác** 0700 thư mục/0600 file, một hardlink. Không chmod dữ liệu lạ. Neo các thao tác con bằng descriptor thư mục giữ sống (`/proc/self/fd/<fd>/tên-con`), kiểm inode cha/con và tên một thành phần. FIFO không được mở chặn. Ghi tạm O_EXCL cùng thư mục → fsync file → rename → fsync thư mục → readback; xóa fsync và kiểm vắng. Tệp `.tmp-<uuid32>` còn sau lần ghi bị ngắt được dọn dưới lock khi mở lại, không trở thành note.

Lock toàn kho: mutex trong tiến trình + FileChannel lock liên tiến trình (chờ tối đa 2 giây ở vòng tryLock). Lỗi trả mã đóng `NoteError`, không kèm path/content/cause. Nếu ghi/xóa/verify hỏng thì epoch có thể đã tăng và một phần thao tác có thể đã xảy ra; caller phải đọc trạng thái mới, không tự lặp ghi bằng epoch mới. Không hứa giao dịch nhiều file nguyên tử hoặc chống mất điện đã được chứng minh.

**JVM kiểm core/schema trên adapter POSIX tạm `JvmNoteFiles`; không chạy Android Os/ParcelFileDescriptor/SELinux.** Adapter Android được build/compile, cần instrumentation thật cho `/proc/self/fd`, chmod/UID/link/FIFO, cross-process locking, fsync và kill/reopen trước khi bật. Backup rules/allowBackup=false hiện hành giữ nguyên. 0600 không phải mã hóa; root/debug ADB và bản sao ngoài app không được bảo vệ bởi lớp này. Màn bảo vệ note/nháp/recents (PO R2), quota khi hủy/lỗi (R4) thuộc lát sau.

P2 FD sau review M1: `.lock` có owner riêng `withOwnedNoteDescriptor`; `Os.close` trong finally bao cả constructor stream/lock/action/cleanup. Stream Android chỉ mượn FD. Năm test sở hữu FD giả bổ sung; adapter thật vẫn cần instrumentation. Xem `server/brain/reviews/ANDROID-MEMORY-M1-FD-FIX.md`.

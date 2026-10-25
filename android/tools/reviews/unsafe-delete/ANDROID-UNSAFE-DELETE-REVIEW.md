# P2 Android: UI không lấy được xác nhận xoá, TTL dừng khi note unsafe

**Đã tái hiện nguồn/JVM; chưa sửa sản phẩm.** Nhánh `la-android-memory-unsafe-tests`, nền main `5be994b048d1605b7f4166f1a14c4e66942a0fc1`, source test `113a2dd49943e3fdf59cc1fed34afb6f33e484fc` (trên `a6041ff2`). Không pick candidate PC7826553b vào Android. Tree `android/app/src/main` giống byte nền, Git tree `43efb21b03feafe58f2862d6ad0465a0f3072749`.

## Phát hiện và khác biệt với PC

1. `MemoryNoteStore.kt:52/55/59/80`: list gọi cleanup/prune, đọc mọi record qua `NoteSchema.decode`. Một record unsafe ném `unsafe_content` trước khi list trả kết quả. Khác PC bỏ record rồi trả danh sách: Android hiện lỗi cả lần đọc.
2. `GhiChuActivity.kt:116–124`: đọc lỗi xoá kết quả hiện hành theo E-01; `:156` chỉ dựng thao tác trong listing; `:203–205` nút xoá cả hồ sơ cần notes không rỗng. `QuanLyGhiChu.kt:30–34` cần snapshot có IDs để tạo token. Mở mới khi có unsafe không tới được đường xác nhận xoá. Đây là suy luận wiring từ source cộng test controller/state JVM, **chưa chạy Compose/TalkBack/A06**.
3. `MemoryNoteStore.kt:57–70/147–148`: cleanup cũng decode trước xét expiresAt; tại đúng hạn30ngày, unsafe_content làm cả note unsafe lẫn note an toàn cùng hồ sơ còn tệp.
4. **Không gán lỗi direct-delete PC cho Kotlin**: erase`:132–144` cố ý không đọc nội dung/clock, vẫn kiểm profile/ID/epoch/confirmation/filesystem. Nếu đã có snapshot/token từ trước thì xoá unsafe được, kể cả master tắt/clock lỗi. Không cần nới guard để xoá.

Fixture chỉ dùng TemporaryFolder + adapter POSIX `JvmNoteFiles` thật: tạo note hợp lệ bằng store, sau đó thay goal trong đúng tệp tạm bằng chuỗi Bearer giả đã biết bị NoteSchema hiện hành chặn; metadata/schema/mode giữ nguyên. Không lấy note owner hoặc key. Đây là mô phỏng tệp unsafe, **không phải bằng chứng lịch sử rằng policy Android cũ từng cho lưu chuỗi đó**, cũng không kết luận NoteSchema Kotlin đã có nhãn CCCD/E01–E04 PC mới. Bộ SummarySourceFilter và validator note là hai đường riêng.

## Kết quả

- Focused JVM từ git archive sạch android+profiles: **66 PASS/9 suite,0 failure/error/skip; Gradle37s**. Trong đó4 test mới `QuanLyGhiChuUnsafeDeleteTest` kiểm: xoá một từ snapshot cũ không chạm bản/hồ sơ khác; master off xoá cả hồ sơ không đọc clock; bắt buộc hai bước/hủy không thay file/epoch; stale epoch giữ file và token không retry. Không cộng4 lần nữa vào66.
- Probe hồi quy riêng `UnsafeDeleteRegressionTest`: **3 FAIL/0 error/skip; Gradle12s**. Hai ca mở mới (chỉ unsafe; unsafe+safe) mong lấy được snapshot/xác nhận xoá nhưng gặp unsafe_content. Ca TTL mong dọn hết hạn, assertion đỏ ghi `unsafe file retained; cleanup=unsafe_content; safe file retained=true`.
- Probe đỏ giữ expectation đúng, không ignore/xfail hoặc đổi thành assert lỗi là thành công. Nguồn probe đặt ngoài sourceSets; chỉ overlay vào archive dùng riêng để không đưa known-failing test vào suite xanh thông thường. Đây là bằng chứng blocker, không phải tuyên bố suite sản phẩm đạt.
- Lượt archive đầu `a6041ff2` lỗi compile fixture do Files.readString không có trong API đang biên dịch; đã sửa test sang readAllBytes. Log setup đỏ giữ trong evidence, không tính là lỗi sản phẩm hay một lượt test chạy.

## Chạy lại trên archive mới

Không chạy đồng thời Q11 GO→REVOKE; theo slot lead. Không CPU hog.

Tạo archive từ nhánh/pin113a2dd4 (không dùng checkout có probe đã overlay), vào thư mục android rồi chạy:

```sh
ANDROID_HOME=/home/duckcy/Android/Sdk JAVA_HOME=/home/duckcy/Android/jdk-21 CUDA_VISIBLE_DEVICES= ./gradlew --offline --no-daemon --max-workers=2 :app:testDebugUnitTest --tests 'vn.live.assistant.nho.*' --tests 'vn.live.assistant.brain.memory.MemoryNoteStoreTest' --tests 'vn.live.assistant.brain.memory.MemorySchemaTest'
```

Lưu XML xanh trước. Sau đó chỉ trong archive dùng một lần:

```sh
cp tools/reviews/unsafe-delete/UnsafeDeleteRegressionTest.kt app/src/test/java/vn/live/assistant/nho/UnsafeDeleteRegressionTest.kt
ANDROID_HOME=/home/duckcy/Android/Sdk JAVA_HOME=/home/duckcy/Android/jdk-21 CUDA_VISIBLE_DEVICES= ./gradlew --offline --no-daemon --max-workers=2 :app:testDebugUnitTest --tests 'vn.live.assistant.nho.UnsafeDeleteRegressionTest'
```

Lệnh thứ hai hiện exit1 do3 ca hồi quy đỏ. Archive kiểm `/tmp/la-frontend-unsafe-113a2dd4`; overlay probe duy nhất có SHA trong evidence/summary.json. Không dùng lại archive đã overlay để tuyên bố suite mặc định xanh.

## Bằng chứng và bước tiếp

`evidence/summary.json` ghim base/source/tree/archive/test source; XML xanh gzip và XML đỏ, log compile/setup/xanh/đỏ đều giữ. `evidence/SHA256SUMS` ghim artifact. Không assembleDebug/APK mới/full brain/lint/device/API/adb/GPU/hog trong nhiệm vụ này.

Lead đã nhận P2 và phân vai: brain làm metadata-only list/prune/TTL + `QuanLyGhiChu.batDauXoa`, IDs gồm notes và unavailable; `UnavailableNote(id,profileId)` không lộ title/content/scope/session, get unsafe vẫn lỗi. Frontend chờ hash brain rồi sửa Compose để mục không hiển thị được vẫn xoá2bước, xin PO câu chữ mới. **Report/test commit này chưa sửa kho/controller/UI/copy và chưa gộp main.** A11y riêng vẫn chờ review.

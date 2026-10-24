# Review phần giải xung đột A3 lên main

**ĐẠT trong phạm vi source/JVM**, không thấy blocker mới cho việc gộp `4eade5295962b03fb3042af3dcea214dc8dd3942`.
Nền `ffc0a1b2d4dda1890d5c8645d827e8982790c5cf`; đối chiếu bản `bafdefc2b72f634f6bbbaebda6c71606a8e23c54` đã được lead chạy trên A06. QA không cài
ứng viên main này, không nhận số đo trên APK cũ làm nghiệm thu APK mới.

## Phần giải đã kiểm

- `PhienNghe.kt` và test khớp nguyên byte bản voice `009d58b`. So với bafdefc,
  giữ CoTieng không huỷ hẹn, chữ tạm mới huỷ, nghe rỗng/lỗi không đẩy hẹn,
  mặc định3500ms; giữ thêm Doan/NguonNghe/dangCoDoan của main.
- DieuPhien giữ guiLuot/baoTrangThai/taoNguonNghe và ChonDuongNghe của main,
  thêm UI pending trước khi chuyển sự kiện vào bộ nghe. Doan thêm đúng đoạn,
  bỏ tạm; final rỗng sau hai Doan không nhân đôi chữ. Chữ mới ngay trước hạn
  huỷ hẹn và không gửi lượt giữa đoạn đang nói. Commit/stop xoá pending.
- PhienNghe Google nhận nhatKy qua đúng lớp bọc. Probe dùng chuỗi sentinel tự
  tạo, log chỉ độ dài/mã, không có sentinel. Không sửa adapter nhận giọng.
- TrangThaiPhien.DungPhien giữ reset duongNghe/lyDoDuong của main và thêm
  xoá chuDangNghe; không làm mất trạng thái cáp trong phiên đang chạy.
- Đường cáp dùng PhienNgheCap + ChonDuongNghe thật, kênh/micro giả: nhận final
  gửi lượt ngay, không chờ thêm3500ms; lúc chuẩn bị trả lời ngừng gửi micro;
  mất cáp chuyển Google, nhận Doan/final rồi chốt đúng một lượt. Dừng phiên
  đóng đường nghe, tin cáp muộn không tạo lượt. Không socket/USB thực.
- PhienNgheCap, NguonShop, brain, ledger/giá, manifest và build.gradle không
  đổi so với nền ffc0a1b2. Thay đổi Android chỉ UI/trạng thái/nghe và test.

## Bằng chứng QA chạy độc lập

Archive sạch bằng `git archive 4eade5295962b03fb3042af3dcea214dc8dd3942 android`, trong scratch QA; không checkout
hay chỉnh worktree frontend. JDK21, CUDA_VISIBLE_DEVICES rỗng:

```sh
./gradlew --offline --no-daemon --max-workers=2 clean assembleDebug testDebugUnitTest lintDebug
```

281 test PASS, 0 fail/error/skip, Gradle84s; lint0 lỗi/9 cảnh báo.
APK23.487.889 byte, SHA256
`1c94612a15192fef630343f950982523f43a29371ccd944b02bc1fad7d4bede7`, khớp frontend.
Sau build sạch, chép hai file QA vào archive rồi chỉ chạy focused:

```sh
./gradlew --offline --no-daemon --max-workers=2 testDebugUnitTest --tests '*QaA3CommitReviewTest' --tests '*QaA3MainMergeReviewTest'
```

7 test PASS/10s (5 probe cũ chạy lại trên hash mới +2 probe Doan/cáp mới).
Không nói cả bộ288 đã chạy; APK được hash trước khi thêm test QA. Fixture mới
ở `tests/fixtures/android-a3-main-review/QaA3MainMergeReviewTest.kt`; fixture cũ
ở `tests/fixtures/android-a3-sua/QaA3CommitReviewTest.kt`. Tổng hợp và SHA log:
`bench/results/ANDROID-A3-MAIN-MERGE-REVIEW.json`.

## Giới hạn

Đường cáp chưa hiện chữ tạm vì không đi qua bocBo; đây là giới hạn đã được
frontend công bố, không phải lỗi mất final trong probe. Google không trả bất
kỳ callback thì JVM không xác minh được việc kết thúc lượt. 3500ms bắt đầu từ
kết quả nhận dạng, không phải hết tiếng thật. Không API/key thật/adb/A06/GPU,
không sửa production peer, không gộp main, không GO trả tiền.

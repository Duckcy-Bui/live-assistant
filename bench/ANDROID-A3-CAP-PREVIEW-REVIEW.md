# Review chữ tạm đường cáp A3

**ĐẠT source/JVM** `4110ed7d51e534da7ee46cd320699afa558d50e9`, trên nền
`4eade5295962b03fb3042af3dcea214dc8dd3942`. Không blocker mới trong diff ba
file PhienNgheCap/PhienChung/test; không thay thời gian chốt, tiền, mạng,
manifest hay quyền. Không cài lên A06.

Partial cáp là preview cả lượt, thay thế chuỗi màn hình, không cộng nối như
Google Doan. PhienChung nối callback vào SuKien.ChuDangNghe, không log text.
Chỉ nhận partial không rỗng khi NGHE và đang gửi âm; final/rejected/ngừng gửi/
dừng/mất kênh xoá. Trong đuôi vọng300ms, trạng thái đã NGHE nhưng chưa gửi âm,
partial muộn vẫn bị chặn. Callback mặc định rỗng giữ tương thích cổng cũ.
Không có hẹn3500ms trên cáp; PC giữ VAD/im5000ms. Preview đến sau khoảng ngừng
và STT, không hứa cập nhật theo từng chữ.

## Bằng chứng QA

Archive sạch bằng git archive ứng viên, JDK21/CUDA_VISIBLE_DEVICES rỗng:
`./gradlew --offline --no-daemon --max-workers=2 clean assembleDebug testDebugUnitTest lintDebug`.
282 PASS/0fail/error/skip,46s; lint0 lỗi/9 cảnh báo.
APK23.487.889 byte SHA256
`75e66451711f18a3d7daf62fd8903ff4e6e7e4632a32e24836c7c144a348c3f6`, khớp frontend.

Sau build/hash APK, thêm fixture QA `QaCapPreviewReviewTest.kt` vào archive và
chạy `testDebugUnitTest --tests '*QaCapPreviewReviewTest'`:2 PASS/8s.
Không nói cả bộ284 đã chạy. Hai ca kiểm:

- DieuPhien+ChonDuongNghe+PhienNgheCap thật, kênh/mic/nguồn trả lời giả: A→B
  thay thế,7s preview không gọi nguồn, rejected xoá, final mới gọi nguồn ngay;
  text không vào log, partial lúc đọc/sau dừng không hiện lại.
- Ngừng đọc rồi chờ299ms vẫn không nhận partial; đủ300ms mới nhận. Tạm dừng,
  mất kênh xoá và bỏ tin muộn. Không thay admission/ledger/drain.

SHA log và số chạy trong `bench/results/ANDROID-A3-CAP-PREVIEW-REVIEW.json`.
Không socket/USB thực/API/key thật/adb/GPU. Không nhận JVM làm bằng chứng
nhận giọng hoặc preview trên A06; phần đó UNRUN.

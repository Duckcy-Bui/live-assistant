# A3: review mạng và cổng ngân sách trước lần cài thử

**ĐẠT trong phạm vi đọc mã, kiểm APK và JVM offline** cho ứng viên
`2b40693533e6c082ae37b0ab51e865bfaedd4286` (`la-android-a3-cand`).
Không còn phát hiện chặn việc cài thử theo slot do lead cấp. Kết luận này không
cấp GO trả tiền, không xác nhận HTTP/TLS/Keystore/loa trên A06 hay nghiệm thu A3/A4.

Theo lead 24/10 10:48–10:49, áp cách **(A): không có đường gọi mạng khác từ mã app**;
helper thư viện không được app gọi trong DEX debug không chặn. Kiểm kê build R8 (B)
để trước bản phát hành/A4. Không dùng hash `55b2af0` thiếu mã nguồn gói key.

## Bản và bằng chứng đã kiểm

Checkout detached riêng `.scratch/a3-run-review` sạch trước khi thêm
`android/local.properties` và build. Không lấy APK/build output của peer.
Không thấy tệp nguồn `android/app/src` bị ignore. Màn key trong ứng viên giữ bản sửa
`5091f25`; xem [review key](ANDROID-KEY-SECURITY-REVIEW.md).

| Lượt QA thực chạy | Kết quả |
|---|---|
| Clean `assembleDebug testDebugUnitTest assembleDebugAndroidTest` | 230 PASS, 0 fail/error/skip; 35 s |
| Ba probe riêng `QaRunGateReviewTest` sau khi copy vào test root checkout QA | 3 PASS, 0 fail/error/skip; 12 s |
| `dexdump -d` trên toàn bộ DEX của APK baseline | Đọc đủ 8 DEX, tiến trình đều exit 0 |
| aapt2/apkanalyzer trên APK baseline | 7 quyền Android; test APK không có uses-permission |

Đây là **230 + 3 ở hai lượt riêng**, không phải toàn bộ 233 test chạy cùng nhau.
Đã kiểm XML có đúng tên lớp/case QA, không lấy tác vụ UP-TO-DATE làm bằng chứng probe.

- App APK: **22.900.263 byte**, SHA256
  `6200b07d51dd610f7240251aa87a79d800c808688856423580d9990e6020af49`.
- Test APK: **397.035 byte**, SHA256
  `d6028f34f70795b9d06b46e162873d09578a2b51e0914422a1bb5b34301f5c83`.
- [JSON bằng chứng](results/ANDROID-A3-RUN-SECURITY-REVIEW.json) chứa số test,
  tên case, SHA XML/log/APK, các lệnh gọi mạng DEX và kết quả resource/permission.
  Raw nằm trong scratch QA, không chép key hay dữ liệu buổi thật vào artifact.

## Ba điều kiện mạng

1. **Nguồn app:** đúng một literal URL ngoài
   `https://api.shopaikey.com/v1/messages`, một `URL.openConnection`
   (`brain/ShopMessagesClient.kt:78,83`). Không thấy app gọi `URL.openStream`,
   Socket/DatagramSocket/WebView/OkHttp hoặc bộ nạp mã động thay cho client.
   `phien/PhienChung.kt:112` tạo client với endpoint mặc định; không có URL do
   người dùng/GO/intent truyền vào. Constructor client (:109–113) cấm userinfo,
   query, fragment, đường dẫn/host/port khác; ngoại lệ HTTP127 là hook fixture,
   không được wiring sản phẩm sử dụng. Redirect tắt, `Proxy.NO_PROXY`, không có
   trust manager hay hostname verifier bỏ kiểm TLS.
2. **Caller DEX:** có **82 network-reference invoke**, gồm getter, chữ ký constructor
   và helper thư viện; không phải 82 request. Trong namespace app, thao tác mạng
   nằm ở ShopMessagesClient/lambda của nó; PhienChung chỉ gọi constructor client.
   Không thấy app gọi helper URL/network của thư viện. Kotlin TextStreamsKt có
   `URL.openStream`, FastServiceLoader đọc tài nguyên classpath, AndroidX có
   wrapper/tag socket và Linkify `WebView.findAddress`; không dùng sự hiện diện
   của chúng làm bằng chứng app đã mở một kết nối khác. Các URL schema/tài liệu
   thư viện được phân loại riêng. Đây là kiểm caller tĩnh theo (A), chưa là chứng
   minh động toàn chương trình/native; R8 vẫn còn việc trước phát hành.
3. **NSC đóng gói:** base/domain `api.shopaikey.com` đều
   `cleartextTrafficPermitted=false`, chỉ `certificates src=system`, domain không
   mở subdomain; không user CA, không debug-overrides. Base-config không phải
   firewall allowlist host: việc cố định host được đảm bảo thêm ở client/wiring.
   INTERNET là quyền mới thứ bảy; ngoài ra có quyền signature nội bộ tự sinh,
   không tính là quyền Android thứ tám.

DEX không chứa lớp test QA/store test hoặc chuỗi secret giả được kiểm. Mẫu literal
`sk-…` dài không có hit; đây chỉ là rà tĩnh có giới hạn, không phải bộ phát hiện
mọi dạng secret. Không có log Authorization/key/raw JSON GO trong các đường đã rà;
log GO chỉ ghi run/ref/cap/expiry đã được parser giới hạn.

## Cổng GO, giữ chỗ và key

| Đường xử lý | Bằng chứng / kết quả |
|---|---|
| Thiếu file hoặc file sai/đã hết hạn lúc đọc | `CauHinhGo.doc` trả null; NguonShop :89–91 báo `chua_co_luot_thu` trước ảnh/start/reserve |
| GO hết hạn sau lúc lấy ảnh, trước reserve | Ledger kiểm expiry trong transaction; `budget_denied`, reason GO, NOT_SENT; không key/HTTP/row mới |
| Hết quỹ run hoặc thiếu run ở client | `reserveForPost` từ chối trước key/connect; reason GO, NOT_SENT, reserved=false; không tự ghi FINAL0 cho request chưa giữ chỗ |
| GO hợp lệ, key không sẵn sàng | Reader chỉ chạy sau commit RESERVED; request đã giữ chỗ settle FINAL0, không HTTP |

Ba probe QA độc lập lần lượt kiểm thiếu GO, expiry giữa lúc lấy ảnh/reserve, và
keyProvider thấy dòng RESERVED/run metadata rồi giả lỗi key. Không dùng socket hay
key thật. Các ca cap/race/reopen/cross-day của `RunBudgetTest` thuộc bộ 230 thực chạy.

`RunBudget.kt` dùng một parser cho brain và app: version đúng số 1, trường bắt buộc,
không nhận trường lạ/duplicate key, JSON ≤4096 byte; cap là chuỗi thập phân thường
≤64 ký tự, dương và ≤5000; không nhận exponent. run/ref được giới hạn dạng/độ dài.
Expiry có múi giờ nếu được cung cấp; schema cho phép thiếu expiry, nên file GO của
buổi thật phải theo hạn lead công bố. **Trần lần thử đã duyệt là 300đ**, không phải
5000đ tối đa mà primitive cho phép; không tự sinh GO trong app.

Ledger kiểm tổng cùng run qua mọi ngày, giữ cả reserved/unknown và chi phí đã
settle, khóa thay cap cùng run, trong cùng transaction với trần ngày 5000/giờ 7000.
SQLite v2 chỉ ADD COLUMN `run_id/run_cap_vnd`, không xóa hay backfill dòng cũ.
Metadata run giữ khi settle; dữ liệu cũ không có run vẫn nằm trong quỹ ngày/giờ.
Hai ledger PC/Android chưa đồng bộ: lead còn kiểm trần team 20.000đ trước GO.

## Màn key và giới hạn thiết bị

Review key `5091f25` đã đóng hai P2 nhãn lộ toàn key ngắn và lỗi crypto/I/O thoát
callback. APK cuối có KeyActivity exported=false, FLAG_SECURE, ô mật khẩu/tắt
autofill, allowBackup=false và quy tắc loại backup. KeyStore AES-GCM/AAD và vùng
noBackup không đổi so với review riêng. Key chỉ xuất hiện trong Authorization lúc
client đã giữ chỗ; lỗi đọc key được chuẩn hóa, không log nội dung ngoại lệ.

Đã đọc 6 fixture instrumentation Keystore trên bản ghép: alias `la_test_…` riêng,
thư mục UUID riêng; không gọi doc/luu vào key thật. Ca kiểm production path chỉ
hỏi `thuMuc`. **QA chưa chạy 6 ca này trên A06**. Kết quả ledger 7/7/migration mà
brain bàn giao là bằng chứng owner riêng, không nhận thành lượt chạy thiết bị QA.

Lệnh tái lập CPU: JDK21, SDK hiện có, `CUDA_VISIBLE_DEVICES=`, `HF_HUB_OFFLINE=1`,
`./gradlew --offline --no-daemon --max-workers=2 clean assembleDebug testDebugUnitTest assembleDebugAndroidTest`.
Probe copy từ `tests/fixtures/android-run-review/QaRunGateReviewTest.kt` vào test root
checkout riêng; init script cùng thư mục chỉ ghim thư mục tạm và kiểm fixture có thật.
Scanner DEX cùng thư mục chỉ đọc APK đã tách, không mở mạng.

Không adb/cài/GET/API/key thật/GPU/worker/cổng từ QA. Đổi hash code hoặc APK cần
kiểm lại phần đổi trước cài; việc cài/chạy trả tiền vẫn theo slot/GO của lead.

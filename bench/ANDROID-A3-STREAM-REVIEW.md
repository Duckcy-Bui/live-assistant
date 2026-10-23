# Rà client stream Kotlin A3

**Kết luận cuối: ĐẠT phạm vi client/JVM tại
`bb43909a05c26e6a5fd81b8dcc54868971412003`.** QA thực chạy **125 PASS,
0 failure/error/skip, 10 s**. Ba P2 tái hiện dưới đây đã đóng ở bản cuối.
Chưa phải bằng chứng HTTP/TLS, SQLite hoặc hội thoại trên điện thoại thật.

**Trạng thái ở f6054e6: CHƯA ĐẠT, chờ bản sửa của brain.** Bốn probe QA chạy
HTTP loopback thật trên JVM: 1 PASS, 3 FAIL. Đây không phải phép thử API shop
hoặc Android thật.

QA bắt đầu đọc `0f0a94854391a88379337e99b214c9c72d413799` theo lead 00:01.
Theo cập nhật 00:04, kết luận sâu và lần chạy JVM phải dùng bản sửa V1/V2 mới
của brain; không nhận 107 test tác giả báo thành kết quả QA.
Đã ghim commit V1/V2 mới `f6054e65a870e9e2a40833679b38446485ca955a` để
tái hiện các ca âm dưới đây. Kết luận sâu cuối cùng chờ hash sửa tiếp theo lead
00:16. **Android giữ mặc định 240 token như PC** theo đính chính 00:12; đề xuất
160 lúc 00:11 đã được rút, không chờ hoặc tự tạo commit 160.

## Phạm vi rà

- `ShopMessagesClient`: admission, max 2 active, delivery tách settlement,
  stop/shutdown, header/first-text/total/idle/drain, FIFO pool 4 và ép đóng.
- `MessagesSse`, `StreamJson`: chunk UTF-8, event/JSON không hợp lệ, giới hạn
  kích thước/độ sâu, usage và message_stop khác EOF vật lý.
- `Pricing.inputBound`, ledger/gate: giữ đủ tiền khi unknown, EOF+usage mới chốt,
  không đếm lại khoản cùng ID; kiểm lại vector v1/v2 bất biến trên JVM.
- HTTP fixture chỉ loopback, key giả; không endpoint shop, API, GPU, adb, điện
  thoại, SQLite Android hay TLS thiết bị thật.

## Các điểm nguồn cần kiểm bằng ca âm

1. V1/V2 đang do brain sửa theo frontend: lỗi connect trước body phải final 0,
   bảng mã StartRejected/DeliveryResult và HTTP status, không lộ exception/key.
2. `MessagesSse.addUsage` ở 0f0a948/f6054e6 gắn nguồn `message_delta` cả khi delta cuối
   không có usage/output_tokens. Khi đó pump có thể không dùng fallback
   UTF-8/3 dù đã có chữ, vì chỉ fallback khi nguồn là `message_start`. Đã báo
   brain/lead; nay **đã tái hiện bằng JVM HTTP fixture**: có chữ thật trong stream,
   final delta không có usage, client chốt estimated với output bằng 0. Probe
   chấp nhận unknown hoặc ước tính theo chữ; cả hai đều an toàn hơn tự tính 0.
3. Các test ép đóng gốc nhả server sau warning rồi mới đợi settlement. Probe QA
   bổ sung giữ EOF lại: drainMs=1.000, idleMs=30.000, đồng hồ giả đến hạn drain;
   `settlement.get(2s)` bị TimeoutException. Chỉ sau finally nhả server mới kết
   thúc. **Đã tái hiện trên JVM f6054e6**; chưa kết luận cơ chế trên Android.
   Không sửa test thành nhả EOF trước, cũng không chấp nhận báo shutdown sạch
   sớm trong khi pump vẫn chưa dọn.
4. Consumer chữ ném lỗi phải chỉ detach output, vẫn đọc usage cuối và settle.
   Probe này **PASS**: chỉ giao callback đầu, delivery=consumer_error, tiền còn
   reserved trước EOF, sau EOF settle usage cuối; không retry hoặc lộ lỗi text.
5. Handle trả chính future settlement nội bộ. Probe huỷ future công khai rồi
   shutdown: shutdown đã hoàn tất trước EOF dù ledger còn reserved. **Đã tái
   hiện trên JVM f6054e6**. Điều này có thể dừng timer/executor của drain quá
   sớm. Cần tách completion mà UI giữ khỏi lifecycle nội bộ.

Probe độc lập: `tests/fixtures/android-stream/QaStreamReviewTest.kt`, thêm bằng
`qa-probes.init.gradle` và `-PqaStreamSources=<thư mục fixture QA>` trên checkout
đã ghim. Lần chạy f6054e6: BUILD FAILED in 13s vì đúng ba assertion/timeout
trên, không phải lỗi compile/harness. XML/raw log giữ riêng trong scratch QA;
[bằng chứng JSON](results/ANDROID-A3-STREAM-REVIEW-evidence.json) ghim SHA và
từng ca. Đó là trạng thái trước sửa, không phải kết luận ở bb43909.

## Phụ lục bản cuối — bb43909

Đã đọc toàn bộ phần sửa so với f6054e6 và bảy hồi quy bổ sung của tác giả.
Không sửa source/test của brain, không đổi expected để làm xanh.

| P2 | Sửa ở bản cuối | Bằng chứng QA |
|---|---|---|
| Thiếu output usage bị tính 0 | `MessagesSse.kt:88` chỉ dời watermark khi có output_tokens; pump dùng UTF-8/3 hoặc usage cộng phần chữ sau watermark | Ca thiếu usage PASS; ca watermark rỗng/zero/có chữ sau usage trong full suite PASS |
| Future ngoài làm xong lifecycle trong | `ShopMessagesClient.kt:144/392/399` trả dependent stage; giữ future nội bộ riêng | Hủy public settlement vẫn giữ shutdown pending tới EOF; timeout/obtrude/cancel delivery, settlement, shutdown trong hồi quy PASS |
| Ép drain phải chờ server nhả EOF mới chốt tiền | `ShopMessagesClient.kt:180–215/340` claim settlement một lần, chốt full reserve unknown trên executor riêng; không chờ khóa read/disconnect | Cùng ca giữ server EOF nay PASS; thêm transport giả không chịu disconnect kiểm unknown sớm, shutdown còn pending và EOF muộn không settle lại |

`attempt_end` chỉ ghi một lần, `transport_end` riêng. Khoản unknown không bị đổi
thành tiền usage thấp hơn khi EOF muộn tới. **Chốt tiền không có nghĩa transport
đã đóng:** shutdown đợi cả settlement và transport; hàng pending vẫn quản lý
transport mắc. QA không tuyên bố socket thật bị đóng ngay trong 2 s từ ca kiểm
settlement 2 s. Android thực chưa chạy.

## Luật và deadline đã kiểm

| Nhánh | Kết quả rà source và JVM |
|---|---|
| Dừng giao chữ: thua hedge, nói chen, thay bản, Hủy, Dừng phiên, final_audio_timeout, consumer lỗi | Chỉ detach; EOF sau đó vẫn thu usage và settle, không giao chữ muộn, không tự retry |
| message_stop, JSON/SSE lỗi, HTTP 503/302 hoặc không SSE | message_stop khác EOF; lỗi parser/HTTP vẫn đọc nốt tới EOF hoặc đúng trần, không đóng ngay vì parser lỗi; trường hợp thiếu chứng cứ giữ full reserve unknown |
| Trước body | Connect trước write; DNS/connect/TLS/quyền/key lỗi hoặc hủy trước body là not_sent/final 0 khi đã reserve; budget từ chối không đọc key hoặc POST |
| Body đã bắt đầu | Lỗi write/transport giữ unknown đủ reserve, không tự suy không tính tiền; SendPhase/reserved/status tách riêng |
| Header | 8 s; collect tối đa 30 s khi reserve ≤40đ. Trên guard thì 8 s; giao chữ vẫn dừng ở hạn cũ, header muộn có thể phục hồi usage |
| Giao chữ | Chữ đầu 8 s, trước chữ tổng 12 s, sau chữ tổng 30 s từ request; không reset vì caller promote. Hạn coordinator final_audio 12 s là việc ghép sau, không được tính là đã chạy ở đây |
| Idle / drain | Idle 30 s tính từ byte cuối; heartbeat làm mới idle nhưng không làm mới 90 s từ detach. Biên 89.999/90.000 ms được kiểm bằng clock giả |
| Pool / active | Pool drain 4, FIFO theo lúc detach; phần tử mới làm oldest bị ép unknown. Drain không ăn 2 active; notice tối đa một lần/60 s |
| Transport chưa chịu dừng | Vẫn nằm trong pending; khi đã có 4 transport bị ép mà chưa thoát, start mới bị transport_stalled trước reserve/POST. Đây là cổng tránh vô hạn worker, không được ghi là mọi yêu cầu mới luôn được nhận |
| EOF và settle | TransportEnded chặn watchdog đổi kết quả khi EOF đã về mà SQLite/store đang settle; claim dưới lock ngăn EOF muộn settle lần hai |

V1/V2 có bảng mã đóng: `StartRejected.code.wire`, `http_error` kèm httpStatus,
`empty_response`, trạng thái gửi và cờ đã reserve. Lỗi key trong app tách HTTP
401; budgetReason hiện UNKNOWN vì gate chưa cho biết trần ngày/giờ/GO, không
tự đoán. Trace là metadata, không chữ/prompt/ảnh/key hoặc message ngoại lệ.
Các callback UI vẫn phải post main; review bridge giọng riêng không thay cho
bài ghép HTTP→main/loa thực.

## Lần chạy độc lập cuối

Tại `android/` của QA detached bb43909:

```sh
JAVA_HOME=/home/duckcy/Android/jdk-21 \
ANDROID_HOME=/home/duckcy/Android/Sdk \
GRADLE_USER_HOME=/home/duckcy/.gradle \
./gradlew --offline --no-daemon --max-workers=2 \
  --init-script <QA>/tests/fixtures/android-stream/qa-probes.init.gradle \
  -PqaStreamSources=<QA>/tests/fixtures/android-stream \
  -PqaStreamLifecycleSources=<QA>/tests/fixtures/android-stream-lifecycle \
  testDebugUnitTest
```

| Nhóm | PASS |
|---|---:|
| Vector Python v1/v2 | 74 (36 + 38) |
| Invariant lõi | 10 |
| Parser SSE/JSON | 6 |
| HTTP client | 13 |
| Connect/bảng mã V1/V2 | 6 |
| Hồi quy lifecycle trong bản brain | 7 |
| DoKhung có sẵn | 4 |
| Bốn probe QA ban đầu | 4 |
| Probe QA transport không chịu disconnect | 1 |
| **Tổng** | **125** |

Tổng gồm 120 test có sẵn và 5 QA; **0 fail/error/skip**, BUILD SUCCESSFUL in
10s. Checkout source vẫn sạch. Bốn tài nguyên manifest/vectors v1/v2 được so
nguyên byte với artifact `8e7fd64f909c98ef2ce0dffdda22050f6dda1c9e`, không sửa
golden hoặc default để giữ test. **Android và PC giữ mặc định 240 token.**

Chưa thực chạy API shop, key/Keystore, TLS/DNS/HTTP Android, SQLite thiết bị,
foreground service qua kill/reboot, coordinator/hedge hoặc buổi A3/A4. Các lỗi
DNS/TLS trong V1 là exception fixture, không phải thử mạng thật. Không tăng
quyền manifest, không cấp GO, không sử dụng adb/GPU/điện thoại hoặc dữ liệu G2.

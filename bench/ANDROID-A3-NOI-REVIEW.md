# Review nối A3 Android — DieuPhien → NguonShop

Giao việc lead 02:25 ngày 24/10/2026. Ghim lần đầu
`ee7241eae11e2bea0a70a09654b2d5d6368f8df8`, cập nhật câu chữ ở
`9fa999fb4d865b29cd445de6d181df57c7fea591`; bản tiếp theo được kiểm đầy đủ là
`4874a42df08b9b7e110600b2b05fa6d704517a82` theo lead 02:38.

**Kết luận cuối tại `0c780cebab1c622040d6cb6a0d49a2e32d7311c6`: ĐẠT để lead
xem xét gộp về source/JVM/đóng gói.** 207 test PASS, 0 fail/error/skip; bốn hồi quy
QA đã đóng. Chưa phải nghiệm thu chạy trên điện thoại. Trạng thái CHƯA ĐẠT của
4874a42 dưới đây được giữ làm bằng chứng trước sửa. Checkout detached thuộc QA, không sửa code/test của frontend
hoặc brain; các probe độc lập chỉ thêm vào JVM sourceSets bằng init script.

## Các ca đã tái hiện

| Mã | Lỗi và bằng chứng trước sửa | Trạng thái tại 4874a42 |
|---|---|---|
| R1, P2 | Hủy khi tác vụ nền chưa chạy nhưng NguonShop vẫn lấy ảnh/start client. Trên 9fa999f, counter đọc ảnh expected0/actual1; key giả ném lỗi trước mọi connect. Chưa đo phí thực. | PASS sau 68459ee kiểm cờ ở đầu worker. |
| R2, P2 | Dừng → Bắt đầu lại → Dừng lần hai khi shutdown đầu chưa xong; callback dọn cũ clear donDep của lần mới. Probe chấp nhận chặn restart hoặc giữ đúng các cohort, không tự chọn thiết kế. | PASS sau 68459ee dùng soDangDon; vẫn cho mở phiên mới. |
| R3, P2 | Có chữ/xếp đọc nhưng TTS không báo CoAm; đồng hồ giả 12.001 ms vẫn CHUAN_BI. Probe trên 9fa999f FAIL, đối chiếu android-brain-port.md mục deadline và STREAM.md:67–69. | PASS sau watchdog 4874a42, dừng giao final_audio_timeout; có CoAm thì hủy hẹn. |
| R4, P2 | Callback hoàn tất của phiên cũ đã xếp hàng main nhưng chưa chạy; Dừng rồi mở phiên mới xóa history; callback cũ lại ghi lịch sử vào object chung. Request tiếp theo của phiên mới có OLD_USER_SENTINEL/OLD_ASSISTANT_SENTINEL. | **FAIL**, đang chờ owner sửa fence theo phiên. |

R4 ở `android/app/src/main/java/vn/live/assistant/phien/NguonShop.kt`:51–57 và
85–92: boolean xong/daHuy được lấy trước khi post; `ghiLichSu` chạy sau trên main
không đối chiếu phiên. Probe dùng hai request HTTP loopback, key/chữ giả và latch
để giữ callback main. Không có dữ liệu G2, ảnh cá nhân hoặc API shop. Cần giữ
ledger/drain/settle của request cũ; fence callback hiển thị/lịch sử không được
làm mất callback dọn chung và kẹt soDangDon.

## Kết quả QA theo từng hash

| Bản | Lần thực chạy QA |
|---|---|
| ee7241e | assembleDebug thành công; full197:196 PASS/1 FAIL trong22s. Lỗi thuộc test kế thừa brain `forcedButStillReadingTransportsKeepTheirAdmissionBound`. |
| 9fa999f | Hai probe R1/R2:2 FAIL,30s; probe R3 riêng:1 FAIL,11s. Không lặp full cũ để lấy xanh. |
| 4874a42 | assembleDebug thành công; full206:205 PASS/1 FAIL R4,16s. Gồm202 test của candidate và4 probe QA. R1/R2/R3 và test admission mới đều PASS. |

Test kế thừa đã được brain phân loại riêng: first text không bảo đảm worker đã
vào read; disconnect có thể dọn transport hợp lệ nên không nhất thiết còn đủ4
transport mắc khi hỏi request thứ5. Owner tái hiện2/20 ở mỗi nền bb43909/ee7241e,
sửa bằng `ab1702cfe1dc3fa049ba467b6f709f62873cb682` (chỉ test/báo cáo), frontend
pick thành15bebb9 trong4874a42. Đã đọc fixture mới dùng InputStream không chịu
đóng và readBlocked/disconnectCalled, không đổi admission production. Các số
20 lượt/27 PASS của owner không được nhận thành số chạy QA.

## Các phần source/bản nối đã rà

- Brain production khớp bb43909 và phần giọng khớp6adae6b; không sửa core để
  làm test nối xanh. Khi bắt đầu phiên tạo client mới, dùng chung BudgetLedger
  với SqliteLedgerStore; start/giá/body/ảnh ở worker, callback trả về main.
- Câu hỏi nói đi NguonShop, nút thử đi TraLoiMau. NguonTraLoi có kênh lỗi và
  lý do hủy; lỗi `loi:tra_loi_*` tách khỏi lỗi TTS. Lỗi không phải StartRejected
  trên worker được đưa về runtime_error, không lộ message ngoại lệ.
- Hủy/nói chen/Dừng chỉ stopDelivery, không cancel pump. Dừng chặn client mới;
  donDep giữ foreground service tới khi shutdown hoàn tất. Restart có nhiều
  lần dọn đang chờ được đếm, không dùng90s làm cổng sạch giả.
- Câu0đ chỉ khi NOT_SENT+FINAL+vnd0. BODY_STARTED không chứng minh shop nhận
  đủ; UNKNOWN/RESERVED/null không được hiện như tiền đã chốt. 9fa999f áp câu
  f57613c: mã nội bộ dùng lỗi app chung, complete không phải lỗi; control không
  biến thành lỗi shop. Khối Bản thử nói rõ chưa có key/quyền mạng.
- Haiku5.5/thinking disabled/240 token; giá input1/output5/cacheRead0,25/
  cacheWrite1,25/adjustment1 theo `server/brain/test_t496_prices.py`, tỷ giá
  cấu hình3250. Đây là giá ghim, không phải kiểm giá shop hiện tại.
- Asset catalog4 hồ sơ được so với manifest/Markdown tại đúng checkout: cả
  nội dung và6 SHA nguồn khớp, không ghi lại asset. Lịch sử tối đa8 message;
  cần R4 để thực sự giữ ranh giới phiên.
- Khung chỉ lấy khi dangXem và nội dung chia sẻ còn hiện; caller gửi bản copy
  JPEG RAM. Dừng service xóa cache. Scope một app/toàn màn hình vẫn chưa xác
  nhận, không suy từ kích thước hoặc khung nổi.
- Production wiring giữ endpoint mặc định `https://api.shopaikey.com/v1/messages`;
  client không proxy/redirect. Endpoint loopback chỉ dùng fixture JVM. KeyProvider
  của app hiện ném lỗi, không đọc key thật; chưa có Keystore hoặc quyền INTERNET.

## APK/aapt2 và phạm vi bằng chứng

APK tự build ở QA tại4874a42, **chưa cài**:

- 23.080.673 byte, SHA-256
  `db61ec49834b1472fb2c1521264a5d85b924b0719f71b8eaca2d23493b938f39`.
- aapt2:6 quyền Android (FOREGROUND_SERVICE, MEDIA_PROJECTION, MICROPHONE,
  POST_NOTIFICATIONS, SYSTEM_ALERT_WINDOW, RECORD_AUDIO) và quyền signature
  nội bộ AndroidX `vn.live.assistant.DYNAMIC_RECEIVER_NOT_EXPORTED_PERMISSION`.
  **Không có INTERNET.** Đây là APK QA ở pin này, không coi là cùng binary với
  SHA tiền tố frontend đã ghi hoặc APK sáng cũabba1e4.
- Đọc ZIP/DEX không thấy class probe QA, sentinel thử, TestLedgerStore, namespace
  Gson hoặc tài nguyên vector test; có asset profiles/catalog.json. Đây là kiểm
  tĩnh, không phải chạy app hoặc kiểm toàn bộ hành vi trên thiết bị.

Lệnh QA tại `android/` của checkout riêng, dùng JDK/SDK/cache có sẵn:

```sh
CUDA_VISIBLE_DEVICES= HF_HUB_OFFLINE=1 \
JAVA_HOME=/home/duckcy/Android/jdk-21 ANDROID_HOME=/home/duckcy/Android/Sdk \
GRADLE_USER_HOME=/home/duckcy/.gradle \
./gradlew --offline --no-daemon --max-workers=2 \
  --init-script <QA>/tests/fixtures/android-a3-noi/qa-probes.init.gradle \
  -PqaA3NoiSources=<QA>/tests/fixtures/android-a3-noi \
  assembleDebug testDebugUnitTest
```

Không dùng adb/GPU/key thật/API, không cổng877x/Firefox. HTTP trong test chỉ
loopback hoặc URLConnection giả. SQLite Android mới được nối/compile, JVM vẫn
dùng store giả; chưa instrumentation, foreground-service/Doze/TLS Android,
micro/loa/chia sẻ thật, Keystore/quỹ GO và đối soát trên điện thoại. CoAm là
callback engine, chưa phải bằng chứng tiếng loa; không dùng làm nghiệm thu A4.

## Phụ lục cuối — sửa R4 tại 0c780ce

Lead 02:45 chốt `0c780cebab1c622040d6cb6a0d49a2e32d7311c6`, trực tiếp sau
4874a42. Chỉ đổi NguonShop và một test owner; QA không thay source peer.

- `NguonShop.kt:52–79`: đời phiên tăng mỗi lần bật/tắt; ID và bucket chụp tại
  lúc hỏi. `giaoChinh` đối chiếu đời phiên **khi callback chạy trên main**.
  Áp cho text, kết thúc, lỗi worker và ghi history (`:98–122`), nên callback
  cũ đã xếp hàng không ghi lịch sử hoặc giao chữ/lỗi vào đời phiên mới.
- `:109–114` vẫn settle/báo tiền request cũ; `:138–146` vẫn gọi callback dọn
  sau shutdown. Hai đường này không bị rào đời phiên. soDangDon vẫn đếm các
  lần dọn độc lập; không dùng deadline làm bằng chứng transport đã sạch.
- Full QA tại hash cuối: **207 PASS / 0 fail / 0 error / 0 skip**, Gradle14s;
  gồm203 test candidate +4 test QA. Build assembleDebug thành công.
  R1/R2/R3/R4 đều PASS; test admission đã sửa bằng ab1702c cũng PASS.
  Đây là một lần full QA ở pin cuối, không cộng các lần owner chạy vào số QA.
- APK QA: **23.082.133 byte**, SHA-256
  `cb70d31a59ae78a71b7079e6839b6bcfa64f21bb4449830bed49d3b0f67f884e`.
  aapt2 xác nhận không INTERNET; vẫn6 quyền Android và quyền signature nội bộ
  đã liệt kê. Kiểm ZIP/DEX âm như lần4874a42: không thấy probe/sentinel QA,
  TestLedgerStore/Gson/vector test; có catalog. Không cài APK.
- Core Kotlin brain không đổi so với bb43909 (chỉ thêm tài liệu ổn định test
  dưới thư mục package); core giọng không đổi so với6adae6b. Không nới trần
  hoặc thay cơ chế drain/settle để đóng hồi quy.

Bằng chứng máy đọc: `bench/results/ANDROID-A3-NOI-REVIEW-evidence.json`, giữ
SHA XML/log của cả các lần đỏ trước sửa và lần xanh cuối. Raw XML/log/APK nằm
trong `.scratch/` checkout QA; không commit binary hoặc nội dung thật.

Không còn phát hiện chặn gộp trong phạm vi review được giao. Lead quyết định
gộp; quyền API/INTERNET/thiết bị và nghiệm thu Android vẫn chưa được cấp từ
báo cáo này. Các giới hạn SQLite/runtime/âm thanh thật ở trên giữ nguyên.

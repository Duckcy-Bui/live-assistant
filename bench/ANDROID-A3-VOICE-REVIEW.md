# Rà module giọng Android A3

**Kết luận cuối: ĐẠT phạm vi module/JVM tại
`a4ae040437bcdf5829761bdd84c20b51f9761d73`.** Ba P2 dưới đây đã tái hiện trước
sửa và đóng bằng ca CPU sau sửa. Chưa phải bằng chứng phiên Android/thiết bị thật.

Bản đầu được giao:
`0de8ef7f8b69cd373b8487775b75093eb1f3cb72` →
`05b118e46ff01385f13fe64fae69807be33944c4` →
`d427cfc44af19d72368bbe6f33f6dff5e85b50ba`.
Phần bổ sung theo lead 23:53: `7b311670603faf9da4d0bffcf3a37170481ac032`
(CongDoc/làm nóng) và `63dd86b5da1e32c2082d21c8f4219750f62d8a60` (giữ LOI).
QA checkout detached riêng, không sửa mã/module của voice.
Lead bổ sung 23:58: `48b663debbb2c759bf4fafec472970db42e54459` (hẹn im)
và `99dd68df44c5b4c6c3991814633180e60309b8a7` (khoá chung A2/A3).

## Phát hiện và ca hồi quy

### R1 — P2: callback đọc tự bật lại nghe sau lỗi dừng hẳn

Ở d427cfc, `PhienNghe.kt:93–102`, `datDangDoc` bỏ qua DUNG/TAM_DUNG nhưng
không bỏ qua LOI. Sau lỗi `insufficient_permissions`, callback đọc true rồi false
đưa LOI → TAM_NGHI_KHI_DOC → NGHE; 300 ms sau gọi bộ nhận dạng lần hai mà chưa có
thao tác thử lại của người dùng.

QA probe `fatalErrorSurvivesPlaybackCallbacks` FAIL trên d427cfc:
`batDau expected 1, actual 2`. Trên 63dd86b, cùng probe PASS. Sửa giữ LOI và chỉ
`batDau()` rõ ràng mới thử lại: **đóng ở mức CPU**.

### R2 — P2: tiếng động có thể làm câu đã nhận không bao giờ được gửi

Ở d427cfc/63dd86b, `PhienNghe.kt:121–134`, `CoTieng` huỷ hẹn im nhưng final
rỗng hoặc lỗi `no_match`/`speech_timeout` chỉ khởi động lại nhận dạng, không hẹn
lại việc chốt cho các đoạn đã có.

Hai probe QA: nhận final “Câu hỏi đã nhận đủ” → 300 ms → CoTieng → (a) no_match
hoặc (b) final rỗng → chạy đồng hồ giả thêm 20 s. Cả hai vẫn `turns=[]` dù đoạn
hợp lệ còn trong bộ đệm. Cần giữ việc chốt sau khi đã im trở lại; không tự gửi
ngay khi còn tiếng. Hai probe đều FAIL trên d427cfc và 63dd86b. Đã báo ngay cho
voice/lead, không lấy full suite xanh để đóng hai ca âm này.

Sửa 48b663d thêm `henImNeuThieu`, chỉ hẹn lại khi còn đoạn và chưa có hẹn; đợi
đủ 5 s sau lần nhận dạng không ra chữ, không gửi ngay. Cả hai probe QA PASS khi
chạy trên 99dd68d có chứa 48b663d: **đóng ở mức CPU**.

### R3 — P2: Tạm dừng/Tiếp tục đi vòng khoá chung

Ở 99dd68d, `PhienNghe.kt:89/91/94–97`, `tamDung()` nhận cả trạng thái LOI và
đổi sang TAM_DUNG; `tiepTuc()` gọi `vaoNghe()` mà không lấy khoá. Ca QA: phiên
1 đang nghe giữ khoá; phiên 2 Bắt đầu bị báo bận/LOI → Tạm dừng → Tiếp tục.
Bộ nhận dạng của phiên 2 vẫn được gọi, trong khi chủ khoá vẫn là phiên 1.

Probe `pauseResumeAfterBusyCannotBypassGlobalLock` FAIL trên 99dd68d:
`bo2.batDau expected 0, actual 1`. Probe riêng về trả khoá sai chủ/giữ khoá lúc
tạm dừng/trả khi DUNG hoặc LOI vẫn PASS. Đã gửi voice/lead ngay, chưa coi bản
99dd68d đủ điều kiện gộp khi ca đi vòng còn mở.

Sửa `a4ae040437bcdf5829761bdd84c20b51f9761d73` (cha trực tiếp 99dd68d):
Tạm dừng chỉ áp dụng từ NGHE/TAM_NGHI_KHI_DOC; Tiếp tục kiểm lại quyền giữ khoá.
Probe đi vòng trên PASS, cùng probe trả sai chủ/giữ khoá khi tạm dừng/trả khi
lỗi. R3 **đóng ở mức CPU**. Các câu “chưa đủ điều kiện gộp” ở trên mô tả bản
99dd68d trước sửa, không phải kết luận của a4ae040.

## Các phần đã rà

- **CatCau:** đọc port so với SentenceSplitter Python, gồm viết tắt, số/dấu chấm,
  câu đầu 25/60, giới hạn 200, không bật any_comma. Sinh lại toàn bộ fixture
  trong RAM từ generator và Python cùng revision: **1.284 ca = 321 nội dung ×
  4 cách chia mẩu**, giống nguyên byte SHA
  `8200a71f6ae44c296b9ee0291f348be1d4f0fc0ff20a4e19d180ff1faf3a1cd0`.
  Đây là các ca dữ liệu trong một test, không phải 1.284 phương thức JUnit.
  Đếm UTF-16 có thể khác Python với emoji; tác giả đã ghi giới hạn, bộ mẫu không
  chứng minh mọi Unicode.
- **MayGoi/CauGoi:** phân biệt gói đã có/chưa thử với tải xong/chưa kiểm; chỉ
  SAN_SANG bật nghe. Lỗi dịch vụ khi chưa xác nhận thiếu gói không tự khẳng định
  “Chưa có gói”. Callback tải xong chưa đủ để báo sẵn sàng. Không có nhánh tự đổi
  sang nhận dạng mạng.
- **ChonGiong:** chỉ lọc giọng vi, đã cài và không cần mạng; thứ tự theo mã,
  giữ lựa chọn cũ còn hợp lệ. Factory mới dùng danh sách này trước khi đặt giọng.
- **DocTheoDoan:** bỏ đoạn rỗng, ID theo lượt/đoạn; ACK đúng ID và đếm hoàn thành,
  lỗi/huỷ dừng máy đọc, bỏ event muộn. Làm sạch ở đây là phần cơ bản, chưa port
  toàn bộ cách đọc số/đơn vị của PC.
- **CongDoc:** bốn test của module kiểm chờ sẵn sàng, hạn 5.000 ms, báo lỗi ngay
  khi không có giọng/engine lỗi, huỷ hàng đợi và không đọc lại khi sẵn sàng muộn.
  Không có fallback shop. Android factory chọn giọng rồi synthesize câu cố định
  ra cache để làm nóng, tối đa 3 s; kết quả làm nóng không đi vào event của lượt.
  Nhánh thực này chỉ được đọc mã và compile, chưa chạy engine/loa thật.
- **PhienNghe:** nhận dạng từng đoạn, khởi động lại sau 300 ms, gộp final/tạm,
  từ chốt và half-duplex. L-17 ở đây là bản thích nghi: 5 s tính sau final của
  recognizer, có thêm thời gian recognizer tự đợi; chưa STT sớm/soạn sẵn/VAD riêng
  hoặc nói chen trên Android. Không gọi đây là tương đương thời gian PC.
- **KhoaNhanDang:** AtomicReference, so chủ theo identity; A2 tạo token mới cho
  mỗi phép thử, A3 giữ khoá khi tạm nghỉ/tạm dừng và trả khi DUNG/LOI. Đã đọc
  điểm nối A2 và test chủ khác không trả nhầm; R3 kiểm thêm đường đổi trạng thái.

## Giới hạn đo và riêng tư

`GiongAndroid.kt` gộp `onAudioAvailable` và `onStart` thành CoAm; `DocTheoDoan`
lấy callback đầu làm `amDauMs`. Đây là mốc callback engine, **chưa phải mốc loa
phát hoặc độ trễ A4**. Callback có dữ liệu tổng hợp không tự chứng minh người
dùng đã nghe tiếng. Đã nhắc voice trước khi ghép phép đo Android.

Chuỗi module đến 63dd86b không đổi manifest/quyền, Gradle hoặc dependency
runtime. Các pick A2 trước 99dd68d thêm `launchMode="singleTask"` cho A2Activity;
không thêm quyền, manifest tại bản kiểm không có INTERNET. Đường nhận dạng mới dùng
`createOnDeviceSpeechRecognizer`; đường chọn giọng mới lọc offline. Chưa kiểm
thiết bị, tải gói, chất lượng nhận dạng/giọng, lifecycle của app hay bản ghép A3.
Không dùng số đo A06 của tác giả làm kết quả QA.

## Lệnh QA và bằng chứng

Tại `android/` của checkout đã ghim:

```sh
JAVA_HOME=/home/duckcy/Android/jdk-21 \
ANDROID_HOME=/home/duckcy/Android/Sdk \
GRADLE_USER_HOME=/home/duckcy/.gradle \
./gradlew --offline --no-daemon --max-workers=2 testDebugUnitTest
```

Ba probe độc lập ở
`tests/fixtures/android-voice-a3/QaVoiceReviewTest.kt`; thêm bằng init script
`qa-probes.init.gradle` và `-PqaVoiceSources=<thư mục fixture QA>` khi chạy lại
trên checkout voice. Không chỉnh test nguồn của voice hoặc expected của bộ
1.284 ca. Chạy offline CPU, không adb, GPU, API, key thật, Firefox hay phát tiếng.

## Phụ lục kết quả cuối — 24/10/2026 sau 00:02

QA chạy cả bộ trên a4ae040 với hai thư mục probe thêm bằng init script:
**38 PASS, 0 failure/error/skip, BUILD SUCCESSFUL in 8s**. Trong đó 33 test có
sẵn ở hash này (29 giọng, 4 DoKhung) và 5 test QA (3 hồi quy R1/R2, 2 khoá).
Phần fixture 1.284 ca vẫn khớp Python, không sửa expected.

| Lần kiểm QA | Kết quả |
|---|---|
| d427cfc, 3 probe R1/R2 | 3 FAIL, tái hiện lỗi |
| 63dd86b, 3 probe R1/R2 | 1 PASS, 2 FAIL; R1 đóng, R2 còn |
| 63dd86b, full module không probe | 29 PASS, 7 s |
| 99dd68d, full module + 4 probe ban đầu | 36 PASS, 10 s |
| 99dd68d, 2 probe khoá sau khi thêm ca đi vòng | 1 PASS, 1 FAIL; R3 tái hiện |
| a4ae040, full module + toàn bộ 5 probe | **38 PASS, 8 s** |

Lần build gốc d427cfc thành công 14 s; XML của lần đó bị lần chạy probe ghi đè,
nên không dùng nó để ghim số test. Các XML của ca âm và các lần sau đã được
giữ riêng trong scratch QA; SHA và số đếm nằm trong
[bằng chứng JSON](results/ANDROID-A3-VOICE-REVIEW-evidence.json).

Kết luận gộp áp dụng chuỗi module được giao, CongDoc, hai sửa R1/R2 và khoá
99dd68d **kèm a4ae040**. Các pick A2 trước 99dd68d chỉ được rà tại điểm nối
khoá và thay đổi quyền/manifest nêu trên; báo cáo này không thay review toàn bộ
các phép đo A2 đó. Không tự gộp main hoặc cấp quyền chạy máy/API.

## Phụ lục bridge chữ→giọng — 6adae6b

**ĐẠT phạm vi bridge/JVM** tại
`6adae6b729976e1a35d86a1e1550b1ec67143223` (cha a4ae040), kiểm riêng trong lúc
brain sửa ba P2 stream. Không dùng kết luận này để đóng review client HTTP.

- Đọc cả diff `DocTheoDoan`/`GiongAndroid` và bảy test `DocTheoDongTest`.
  `GiaoChuTraLoi` giữ thứ tự delta → end hoặc error. `giaoQua` đẩy cả onText,
  onEnd, onError về cùng hàng đợi main; callback từ client worker không tự gọi
  máy đọc trên worker. `hetGiao` dùng completed/reason, không lấy message ngoại lệ.
- Câu đủ được giao trước end; cuối câu chưa đủ chỉ flush ở end. Hủy/lỗi bỏ delta
  muộn và phần chưa cắt. Listener cũ chỉ được tháo nếu vẫn là listener của nó;
  caller vẫn phải hủy lượt cũ trước khi tạo lượt mới trên cùng máy đọc.
- `chuDauMs` thêm với mặc định null; `amDauMs` đã được ghi rõ là callback engine,
  không phải tiếng loa. completed/reason vẫn tương thích bảng mã client V1/V2;
  các trường HTTP/budget/send phase mới cần được tầng app xử lý riêng.

QA thực chạy full JVM với năm hồi quy trước: **45 PASS, 0 fail/error/skip, 8 s**
(40 có sẵn + 5 QA). Chạy thêm một probe độc lập giữ delta/end trong hàng đợi main
rồi hủy lượt trước khi rút hàng: **1 PASS, 7 s**, không giao đoạn nào cho máy đọc,
chỉ một kết quả “huy”. Đây là hai lần chạy, không gọi là một suite 46 test.

Probe bổ sung ở `tests/fixtures/android-voice-bridge/QaVoiceBridgeTest.kt`, thêm
bằng `-PqaVoiceBridgeSources=<thư mục fixture đó>` trong init script đã có.
Bằng chứng JSON giữ SHA theo từng lần chạy. Chưa chạy client HTTP thật nối với
bridge, Android Handler/loa/micro hoặc app coordinator; toàn bộ vẫn offline CPU.

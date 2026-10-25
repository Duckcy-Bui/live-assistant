# Android history theo đoạn đã đọc xong

Nền: `11bb586291d185803a75b73d4ad2f13c80594393`. Theo giao việc của lead sau T6.5c; lead đã đồng ý phạm vi `DocTheoDoan`/`DieuPhien`/`NguonShop` và bỏ đoạn đang đọc, không ước phần câu. Nhánh `la-brain-android-history`, chưa gộp main.

## Kết luận đối chiếu

- PC `server/brain/session.py::_finish` chờ `speech.done()`, ghi assistant history từ `SpeechResult.spoken_text`; `_context` lấy history này. Không lấy toàn bộ chữ LLM.
- PC `server/voice/speaker.py::_spoken` lấy `s.text` của đoạn có ACK `end` (raw trước chuẩn hoá TTS). Khi có `stopped` + `played_ms`, PC còn ước lượng số từ đã nghe và thêm dấu `…`. Đây không phải xác nhận nghe từng từ.
- Android trước sửa: `NguonShop` gom toàn bộ delta và `ghiLichSu` ngay khi `delivery.completed`; TTS còn xếp hàng hoặc đang đọc vẫn bị tính là đã nói. Khi ngắt sau khi LLM xong, request kế tiếp có thể chứa chữ chưa đọc.
- Android chưa có `played_ms` đáng tin để ước phần câu. Bản sửa chỉ dùng `SuKienDoc.Xong` của `MayDocAndroid.onDone`; `CoAm`, chữ đã giao, `onEnd` của LLM đều không đủ. Đoạn đang đọc lúc ngắt bị bỏ. Không tuyên bố hoàn toàn giống nhánh ước phần câu của PC hay đo được âm thanh thực tới tai người dùng.

## Thay đổi

`KetQuaDoc.chuDaDoc` chứa raw của các đoạn có `Xong`, ghép theo thứ tự bằng một dấu cách, giống PC cho các đoạn được xác nhận hoàn tất. Lưu raw để giữ nhãn/số/đơn vị theo cách PC làm; không dùng bản phát âm đã sửa cách đọc ký hiệu. Đoạn rỗng sau làm sạch không được tính.

`GiaoChuTraLoi.khiDocXong` là callback theo lượt, được `DieuPhien` nối tới chính `DocTheoDoan` đó. `giaoQua` chuyển đăng ký về luồng chính. Khi kết thúc/hủy/lỗi, history nhận kết quả trước callback UI. Mặc định không có máy đọc nối vào thì không tự nhận chữ đã đọc.

`NguonShop` không gom chữ để ghi history lúc delivery nữa. Callback đọc kiểm đời phiên + lượt, chỉ ghi một lần và chỉ khi có chữ đã đọc. Bỏ callback trùng, sai lượt hoặc phiên cũ dù số lượt trùng. Giữ chính sách Android hiện tại: cặp user/assistant có nội dung, tối đa 8 tin, xoá khi bắt đầu phiên. Không đổi sang chính sách PC giữ riêng user final khi chưa có assistant; đó không nằm trong lát này.

Không đổi ledger, reserve/settle/drain, model, giá, GO, `max_tokens=240`, bộ cắt câu, STT, engine TTS, manifest hay build.gradle. History đúng hơn đương nhiên có thể làm số token đầu vào thực tế khác; không đổi cách đếm/trần token hoặc cách tính tiền. Không ghi chữ mới vào log/telemetry/tệp sản phẩm; dữ liệu history vẫn chỉ RAM phiên.

## Bằng chứng offline

- Gradle `--offline testDebugUnitTest`: **359 passed, 0 failed/error/skip**, BUILD SUCCESSFUL 16 s. Có dùng HTTP server **giả loopback** từ fixture hiện có, key chuỗi fixture; không ShopAIKey/API thật, adb, GPU hay model thật.
- Vector `android/app/src/test/resources/brain/spoken-history-v1.json`: **48 ca** sinh bằng `SpeechStream._spoken` và `SentenceSplitter` PC thật, ghim SHA nguồn PC và generator. Chữ fixture thường/Markdown/đoạn rỗng/số, delta 1/3/nguyên khối, hoàn tất/hủy/lỗi; JVM so kết quả từng ca. Không dùng nhánh PC ước `played_ms` để ép Android đoán phần câu.
- Ca bổ sung: LLM xong trước TTS không ghi; chỉ đoạn đầu Xong rồi hủy; lỗi TTS giữ đoạn trước; ACK trùng/sai lượt/muộn; callback UI nối đúng; callback phiên cũ cùng số lượt bị bỏ; settle vẫn hoàn tất độc lập. Ca history cũ nay phải gửi xác nhận đọc rõ ràng, không giả định delivery là đã nghe.
- Generator `--check`: `ORACLE_MATCH cases=48`, SHA vector `afee28e29df5a40a1d3b0464fd7b8d484e3f4941eb1d51ca7bb6967dd65a4771`.
- [evidence.json](android-history/evidence.json), log và JUnit gzip ghim số đếm/SHA. Lần Gradle đầu thiếu biến SDK nên dừng trước compile/test, giữ `gradle-before-sdk.log.gz`; chạy lại với SDK/JDK đã có sẵn, không tải mạng.

Lệnh lặp offline từ nhánh:

```sh
PYTHONDONTWRITEBYTECODE=1 /home/duckcy/work/live-assistant/.venv/bin/python android/tools/sinh_mau_history_da_doc.py --check
cd android
ANDROID_HOME=/home/duckcy/Android/Sdk JAVA_HOME=/home/duckcy/Android/jdk-21 ./gradlew --offline testDebugUnitTest --console=plain
```

Chưa chạy trên Android thật/loa thật. Không bật nhớ qua buổi; không gọi API, không cần GO trả tiền. Chờ lead/voice/frontend/QA review.

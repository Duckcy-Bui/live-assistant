# Review A3 sửa 0 lượt

Pin **bafdefc2b72f634f6bbbaebda6c71606a8e23c54**, nền2b40693.
Gồm UI37b9f55 +pickcea185f +đồng bộ UI/logbafdefc.
**ĐẠT source/JVM/build theo contract lead21:30; lead có thể chọn bản này
để cài kiểm tiếp log. Chưa xác nhận đã sửa được Google/A06 thật.**

## Giới hạn diff

Chỉ6file: MainActivity (ôNghe), giong/PhienNghe, phien/DieuPhien,
TrangThaiPhien và2filetest. Gitdiff brain/tiền/manifest/NSC/tools rỗng.
8uses-permission (7Android+permissionnội bộ) giống nguyên byte baseline.
Không thêm endpoint/quyền/key/POST, không sửa ledger hoặc cổng quỹ.

## Contract đã chốt

Lead21:30chốt CoTieng **không** hủy hẹn; chỉ chữ tạm mới hủy, nghe rỗng/lỗi
không đẩy lùi hẹn đang chạy; imGuiMs3500 từ kết quả, khoảng5s sau hết tiếng
chỉ là ước tính Google~1,5s. Không dùng mô tả lỗi cũ21:26 làm contract.

- Timer bắt đầu sau kết quả; CoTieng do nền không giữ lượt vô hạn. Chữ tạm
  mới sát hạn3499ms hủy timer cũ; sau đó6s vẫn chưa chốt khi đoạn mới chưa
  kết thúc. Kết quả đoạn mới về thì chờ đủ3500ms và gộp đúng2đoạn.
- Xong đứng riêng sau đoạn đã nhận chốt ngay, bỏ từ chốt, không gửi lặp khi
  timer về. Xong rỗng lấy partial cuối. Partial gặp no_match/speech_timeout/
  busy được giữ; stop/lỗi dừng hẳn bỏ phần dở và không tự gửi muộn.
- UI hiển thị đoạn đã có+partial, nghiêng và dấu…; clearsau chốt/dừng/tạm
  dừng/lỗi dừng hẳn. Bản ghép giữ partial qua lỗi tạm đồng bộ PhienNghe,
  không giấu chữ đang chờ. Nội dung chỉ ở state/UI, không nhatKy.
- DieuPhien đã truyền nhatKy vào PhienNghe. Log nhận dạng/hẹn/chốt chỉ số
  ký tự/số đoạn/cờ/mã lỗi từ adapter, không câu nói. Callback từ recognizer
  Xong/Tam/Loi được chuyển sang state machine; chưa thay adapter Google.

## Bằng chứng QA

Archive sạch từbafdefc → offline/JDK21/max-workers2:
`clean assembleDebug testDebugUnitTest lintDebug`: **235PASS,0fail/error/skip
/51s**, lint0lỗi/8cảnh báo. APK22.900.263byte, SHA256
`a2ac5cdfe0dd7a00fb2f4d6a62bb1080ff484616f3ef7afc3a88f373503480df`,
đúng frontend. Không lấy235 của owner thay số QA: đã đọc XML QA build.

Thêm đúng tệp probe QA vào archive riêng rồi focused JVM:
**5/5PASS,14s Gradle**: tiếng nền+deadline3499/nói tiếp, xong riêng, partial
qua3lỗi tạm/log không chữ, UIđồng bộ/chốt/stop, stop/lỗi dừng hẳn không chốt
muộn. Không fake app key hay gọi NguonShop; recognizer/TTS/clock đều giả.
5probe không nằm trong235test clean đã ghi trước đó, không cộng thành240
trên APK hoặc tuyên bố đã build lại cả bộ với probe.

[JSON bằng chứng](results/ANDROID-A3-SUA-REVIEW.json), nguồn probe
`tests/fixtures/android-a3-sua/QaA3CommitReviewTest.kt`. Raw trong
`.scratch/qa-a3-sua-bafdefc/{qa-build,qa-probes}.log`. Không adb/cài/A06/
API/key/GPU/worker. PC HOLD nguyên. Không merge/main/đổi code owner.

## Cần kiểm trên máy

Nếu Google không phát onResults/onError/chữ tạm, timer không tự biết lúc hết
tiếng; bản sửa không chứng minh chữa được tình huống không callback. Lead
đối chiếu log nhan/hen_chot/chot và chữ UI trên A06; câu “xong” nghe nhầm
hoặc không có kết quả không được gọi là đã qua. Cài/chạy máy do lead giữ
slot/GO, QA không tự thao tác. Đây là cho phép kiểm tiếp bản build, không
nghiệm thu A3 hoặc ghi rằng0lượt đã được sửa thật.

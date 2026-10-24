# Review ứng viên sửa A3 bafdefc

Pin `bafdefc2b72f634f6bbbaebda6c71606a8e23c54`, so với `2b40693`.
**ĐẠT source/JVM trong phạm vi sửa chốt lượt và chữ tạm; không blocker mới.**
Không API/key/GPU/ADB, không cài hoặc kiểm lại APK SHA a2ac5cdf trên A06.

## Đã kiểm

- Diff production chỉ MainActivity, giong/PhienNghe, phien/DieuPhien và
  TrangThaiPhien. Không đổi brain/ledger/run-cap/giá/mạng/manifest/build.
- PhienNghe.kt:41–45 imGuiMs=3500; :143–154 CoTieng chỉ ghi số; Tam có chữ
  khác tamCuoi mới hủy hẹn. :155–176 final rỗng dùng partial, lỗi mềm giữ partial;
  lần nghe rỗng gọi henImNeuThieu, không thay timer đã có (:208–212).
- DieuPhien.kt:122–139 cập nhật chữ trên màn trước callback chốt, truyền
  nhatKy vào PhienNghe. :182–210 giữ partial khi lỗi mềm; chốt/dừng/tạm dừng/lỗi
  xóa chữ đang nghe. TrangThaiPhien.kt ChuDangNghe chỉ hiển thị trong phiên bật;
  dữ liệu gửi nguồn vẫn là CauHoi đã chốt. Không dùng chữ tạm để gọi nguồn sớm.
- Log mới chỉ loại sự kiện, độ dài/số đoạn, bool và mã lỗi. Không nội dung
  câu hỏi hoặc câu trả lời mới lọt qua nhatKy trong diff. Probe dùng đủ năm
  câu cố định kiểm không câu nào xuất hiện trong log.
- Các cổng Hủy/Dừng/half-duplex và nguồn tiền/network không thay. Khi chốt,
  nguồn giả nhận đúng một lời gọi, micro nghỉ lúc trả lời, nghe lại sau đuôi.

## Kịch bản năm câu

`A3SilenceReviewTest.kt` (gói brain, test-only) lấy năm câu cố định của
status/a3-run-plan.md: ba việc học, hai vòng học/nghỉ, bản sao/bản gốc,
viết lại câu trước 17 giờ, nhìn đang tắt. Ba ca chạy cùng năm câu lần lượt với
khoảng ngừng 5000/5500/6000 ms. Mỗi ca:

1. Phát Tam: UI có chữ, nguồn giả chưa được gọi.
2. Giả lập nhận dạng trả sau 1500 ms tính từ hết giọng. Xen final có chữ,
   final rỗng, no_match và speech_timeout có partial.
3. Sau nghe lại, xen CoTieng và final rỗng; trước hẹn 3500 ms không chốt;
   đúng hạn gửi một lần. Khoảng dư tới 5,5/6 giây không gửi trùng.
4. Giao câu trả lời/TTS giả xong, nghe lại rồi tới câu tiếp theo.
5. Kết quả 5 lời gọi đúng thứ tự và nguyên văn, 5 chot by=silence, không chữ
   câu hỏi trong nhatKy. Ca thứ tư kiểm partial mới hủy hẹn cho tới final mới,
   rồi gộp hai đoạn đúng một lượt.

**Giới hạn:** thời gian nhận dạng 1500 ms là giả định fixture theo kế hoạch,
không phải số đo buổi mới. Độ trễ thực = thời gian bộ nhận dạng ra kết quả +
3500 ms. Nếu bộ nhận dạng giữ kết quả lâu hơn, không bảo đảm tổng im 5–6 giây.
CoTieng thật nhưng chưa có partial không hủy hẹn là đánh đổi đã được chốt,
không suy từ JVM rằng mọi lời nói tiếp đều được giữ cùng lượt trên thiết bị.

## Bằng chứng

```
ANDROID_HOME=/home/duckcy/Android/Sdk JAVA_HOME=/home/duckcy/Android/jdk-21 \
GRADLE_USER_HOME=/home/duckcy/.gradle CUDA_VISIBLE_DEVICES= \
./android/gradlew -p android --offline --no-daemon --max-workers=2 testDebugUnitTest
```

239 tests, 0 failures/errors/skips; BUILD SUCCESSFUL in 19s (235 ca ứng viên +
4 ca brain riêng). Parse XML toàn bộ test-results; không chỉ đếm BUILD SUCCESSFUL.
Log, tổng XML/SHA và XML bốn ca mới ở android-a3-sua-review-evidence.json.
Không build APK ở review này, không tự gộp/cài hoặc cấp GO trả tiền.

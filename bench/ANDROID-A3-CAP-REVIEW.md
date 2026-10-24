# QA bản Android nhận giọng qua cáp — 24/10

Theo lead 11:21, pin app **`228bb3914fa4dae00649da91c7bc5418bcaed969`**,
so bản A3 `2b40693533e6c082ae37b0ab51e865bfaedd4286` đã được QA kiểm.

**App ĐẠT phần nguồn/APK/JVM; script cáp CHƯA ĐẠT do P2 đổi cổng qua env.**
Không kết luận đạt toàn bộ năm mục trước khi có hash script sửa. Không cài máy,
không API/GET/key/GPU. Điện thoại đang rút; không lấy test giả làm thử cáp thật.

## 1–4. Đích mạng, NSC, quyền và build sạch

- `giong/KetNoiWs.kt:30–50`: public `noi()` không nhận host/port/path;
  luôn gọi `noiCong(8771, …)`. IP tạo trực tiếp từ byte `127,0,0,1`, không DNS;
  sau connect kiểm `inetAddress.isLoopbackAddress` và port đúng. Path `/stt`
  cố định. `noiCong(port)` là internal hook test cổng tạm; chỉ public `noi` được
  CapAndroid gọi (`CapAndroid.kt:35`). Không có mã app gọi hook port khác.
- Đích ngoài vẫn chỉ `https://api.shopaikey.com/v1/messages` trong
  ShopMessagesClient, endpoint/redirect/proxy/key/run gate không đổi. Diff
  `brain/`, `bimat/`, manifest và build.gradle.kts so `2b40693` rỗng.
- Đã đọc đủ 8 DEX bằng dexdump: 102 network-reference invoke (gồm chữ ký/getter,
  không phải 102 request). Caller app thêm đúng KetNoiWs/Companion cho Socket;
  HTTPS vẫn ở ShopMessagesClient. Không thấy app gọi đường mạng thư viện khác;
  theo cách (A) lead đã chốt, helper debug không được app gọi không chặn.
- NSC đóng gói: base false/system CA; domain api.shopaikey.com false/system CA;
  **chỉ domain 127.0.0.1 có cleartext=true**, không subdomain/user CA/debug overrides.
  Không cho localhost hoặc địa chỉ LAN khác. Raw Socket không được NSC giới hạn
  host thay app; vì vậy IP/port cố định và kiểm sau nối ở KetNoiWs là phần bắt buộc.
- aapt2 permissions giống **nguyên byte** baseline: 7 quyền Android, cùng quyền
  signature nội bộ; không thêm quyền mới. Test APK không có uses-permission.
- Xuất `git archive <pin> android` vào thư mục QA mới
  `.scratch/android-cap-228bb39`; chỉ thêm local.properties SDK sẵn có.
  `clean assembleDebug testDebugUnitTest lintDebug assembleDebugAndroidTest`,
  JDK21/Gradle offline/max-workers2/CUDA_VISIBLE_DEVICES rỗng:
  **256 PASS, 0 fail/error/skip; lint 0 lỗi/8 cảnh báo; BUILD SUCCESSFUL 55 s**.
  Đây là test QA thực chạy trên archive sạch, không lấy số frontend làm bằng chứng.

App APK: **22.982.215 byte**, SHA256
`fe9fd30fcf7a37f88d6be5421dafd2cefcc443256f35f71838a78feb8f70d42b`.
Test APK: **397.035 byte**, SHA256
`d6028f34f70795b9d06b46e162873d09578a2b51e0914422a1bb5b34301f5c83`.

Các test KetNoiWs kiểm Host127/pathstt/token giả, public API không nhận host,
mask/unmask/close, handshake sai; unit đường nghe kiểm Dừng khi đang thử cáp và
các chuyển trạng thái. Không chứng minh AudioRecord/Whisper-PC/cáp thật hoạt động.

## 5. Script cap-noi.sh — P2 cần sửa

**Script không có trong tree `228bb39`.** Rà bản ở
`31ed61d1f6a4ad62914b9e8a7901820d1bfadecd` (main lúc rà đã có bản này).
Không ngầm nhận một file WIP hay ghép script này thành pin APK.

- Đúng: package cố định vn.live.assistant; chỉ một thiết bị device; token PC phải
  là file thường không symlink/quyền600; dùng redirect stdin vào `adb shell run-as … cat`,
  không đặt nội dung token vào argv/env/echo. Đường token Android là files/stt-usb.token.
  Chưa chạy đường chép token trên thiết bị; nhận định stdin/no-print dựa vào nguồn.
- **P2 — `android/tools/cap-noi.sh:11,18,25–28`:**
  `PORT=${LA_STT_PORT:-8771}` cho phép đổi sang 8770/8772 hoặc chuỗi bất kỳ, rồi
  reverse/probe/in trạng thái theo PORT. Trái yêu cầu chỉ reverse tcp:8771.
  Đã báo lead và la-voice ngay, không sửa code peer.
- Probe CPU chạy chính script với adb giả, nhánh `go` để không mở cổng/đọc token:
  mặc định gọi `reverse --remove tcp:8771`; với `LA_STT_PORT=8770`, script exit0
  và gọi **`reverse --remove tcp:8770`**; 8772 và not-a-port cũng lọt.
  Nhánh nối dùng cùng PORT tại :26 nên còn mở reverse ngoài phạm vi nếu override.
  Cần cố định PORT hoặc từ chối override khác8771 trước thao tác adb/probe.

Probe: `tests/fixtures/android-cap-review/probe_cap_script.py`, chỉ stub adb trong
thư mục riêng, không chạy adb thật. Kết quả JSON giữ nguyên cả ca mặc định và ba
ca âm. Không có token thật/giả nào được đọc trong lượt probe gỡ này.

## Bằng chứng và bước tiếp

[JSON review](results/ANDROID-A3-CAP-REVIEW.json) ghim archive/APK/XML/log,
DEX caller, permissions/NSC và kết quả P2. Các tiến trình build/scan đã kết thúc.
Chờ hash script sửa để kiểm riêng diff/probe và bổ sung kết luận; không cần build
lại app nếu app pin không đổi. APK/runtime hoặc script đổi khác cần ghi đúng hash.
Slot cài và GO trả tiền vẫn do lead cấp.

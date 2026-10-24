# Review bắt tay KetNoiWs — e724a924

Pin: `e724a9241bb4f731d27f3532d098c49b126fe948` (cha c9bf286).
Phạm vi lead22:37: GUID/vector và bắt tay WS client. **GUID sửa ĐẠT; bắt tay
đầy đủ CHƯA ĐẠT: 2 P2, 1 P3.** Các thiếu sót còn lại có từ trước commit này.
Không sửa production voice, không ADB/thiết bị/GPU/Shop/key thật.

Chuẩn đối chiếu: [RFC6455 mục4.1](https://www.rfc-editor.org/rfc/rfc6455.html#section-4.1)
yêu cầu nonce16byte ngẫu nhiên mỗi kết nối; kiểm101, Upgrade/Connection,
Accept và từ chối extension/subprotocol không yêu cầu. Accept không được lặp
trong response ([mục11.3.3](https://www.rfc-editor.org/rfc/rfc6455.html#section-11.3.3)).
Chỉ đọc tài liệu RFC công khai; HTTP của probe JVM là loopback giả, cổng tạm.

## P2-1 — chưa kiểm Upgrade/Connection của response

`android/app/src/main/java/vn/live/assistant/giong/KetNoiWs.kt:69–76` kiểm
status và Accept rồi trả kết nối OPEN. Không đọc hai header trên.
Phản hồi101 với Accept đúng vẫn được nhận khi:

- Không có Upgrade hoặc `Upgrade: h2c`.
- Không có Connection hoặc `Connection: close`.

Bốn negative probe đều FAIL vì expected=false nhưng actual=true. Như vậy
response không chuyển đúng giao thức vẫn được coi là WS, dữ liệu tiếp theo có
thể đi vào parser khung sai giao thức. Đây không phải bằng chứng vượt token
hay kết nối ra Internet: host sản phẩm vẫn loopback cố định.

Đề nghị voice kiểm tên/header value không phân biệt hoa thường; Connection
tách token bởi dấu phẩy và phải chứa token Upgrade, không dùng substring
(vd `notupgrade` không được qua). Giữ positive mixed-case/token-list của probe.

## P2-2 — nhận extension/subprotocol chưa thương lượng

Cùng `KetNoiWs.kt:69–76`: request không gửi Sec-WebSocket-Extensions/Protocol,
nhưng response có `Sec-WebSocket-Extensions: permessage-deflate` hoặc
`Sec-WebSocket-Protocol: unexpected` vẫn trả kết nối. Hai negative probe FAIL.
Client hiện không có đường thương lượng/giải nén tương ứng; không nên tiếp tục
nhận một giao thức mà request không đề nghị. Với client /stt hiện tại, từ chối
hai header trả về không hợp lệ thay vì mặc nhiên chấp nhận; test cả header
mixed-case. Không mở rộng hỗ trợ compression trong bản sửa này.

## P3 — parser chấp nhận status giả và Accept trùng

`KetNoiWs.kt:69` chỉ lấy token thứ hai: `NOTHTTP 101 arbitrary` vẫn được nhận.
`:72` lấy Accept đầu tiên, nên hai dòng Accept (đầu đúng, sau sai) cũng được
nhận. Hai negative probe FAIL. Cần kiểm Status-Line HTTP hợp lệ và đúng một
Accept; không để header lặp bị `firstOrNull` bỏ qua. Mức thấp do endpoint cục
bộ/caller hẹp; vẫn nên ghim hồi quy cùng sửa parser.

## Phần đạt trong phạm vi này

- GUID `258EAFA5-E914-47DA-95CA-C5AB0DC85B11` đúng; vector cố định
  `dGhlIHNhbXBsZSBub25jZQ==` → `s3pPLMBiTxaQ9kYGzzhZRbK+xOo=` đạt độc lập.
- `:58` tạo ByteArray16 bằng SecureRandom rồi Base64 cho mỗi lần nối.
  Probe8 kết nối: decode đều16byte, tám key khác nhau. Không coi tám mẫu là
  kiểm định chất lượng RNG; bằng chứng nguồn là SecureRandom.
- Request GET /stt, HTTP/1.1, Version13; không gửi extension/protocol.
  Valid response và mixed-case Accept/Upgrade + Connection token-list đều qua.
- HTTP200 bị từ chối; owner test403 qua. Accept thiếu/sai bị từ chối.
- Có giới hạn header8192byte, socket read timeout khi bắt tay và đóng socket
  khi lỗi. Chưa đo tính chất chống slow-drip hoặc audit toàn parser frame.
- Caller thật CapAndroid.kt:35 chỉ truyền header token; review này không mở
  mạng/đổi endpoint hay token. Không dùng kết quả JVM làm chứng cứ A06.

## Bằng chứng CPU và cách chạy lại

Gradle offline15s: **19 test, 11 PASS / 8 FAIL, 0 error/skip**.
Owner KetNoiWsTest5/5; nonce/vector độc lập1/1; matrix13ca có5PASS/8FAIL nêu trên.
FAIL là vi phạm kỳ vọng từ chối trong probe, không phải lỗi build/fixture.
Fixture dùng server TCP giả127.0.0.1 cổng tạm, tạo Accept từ GUID RFC độc lập,
đóng socket và join worker; không dùng877x hoặc máy chủ STT thật.

- Fixture: `server/brain/reviews/WsHandshakeReviewProbe.kt`.
- Số ca/tên ca/XML SHA: `WS-HANDSHAKE-e724a924-evidence.json`.
- Raw XML: thư mục `ws-handshake-e724a924/` bên cạnh báo cáo.
- Fixture cố ý nằm ngoài auto-collect để report gộp main không mang test
  tái hiện lỗi vào suite sản phẩm. Bản chép dùng để chạy đã được bỏ sau đo.

Trên worktree tách tại pin (sau đó có thể áp bản sửa để kỳ vọng cả19 đạt):

```bash
cp server/brain/reviews/WsHandshakeReviewProbe.kt android/app/src/test/java/vn/live/assistant/brain/
ANDROID_HOME=/home/duckcy/Android/Sdk JAVA_HOME=/home/duckcy/Android/jdk-21 \
GRADLE_USER_HOME=/home/duckcy/.gradle CUDA_VISIBLE_DEVICES= \
./android/gradlew -p android --offline --no-daemon --max-workers=2 testDebugUnitTest \
  --tests 'vn.live.assistant.brain.WsHandshakeReviewProbe' \
  --tests 'vn.live.assistant.brain.WsNonceReviewProbe' \
  --tests 'vn.live.assistant.giong.KetNoiWsTest'
```

Không chạy lại toàn273ca; không build/cài APK, không xác minh SHA APK voice
báo hoặc đường adb reverse trên A06. Không yêu cầu sửa ledger/tiền hay GUID
đã đúng; đề nghị voice bổ sung response validation rồi review lại focused.

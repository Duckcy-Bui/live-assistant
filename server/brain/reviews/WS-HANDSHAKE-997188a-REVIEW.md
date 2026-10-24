# Kiểm lại WS 997188a — ĐẠT source/JVM

Pin **997188ae529df90a45f6d383bb765831b74acdcb**, trên ứng viên A4 96a45e2;
đối chiếu báo cáo d476d386cd2f20e0c05698ff6d1c0bf9932ce643. Không suy đây là
bản e724a924 đứng riêng hoặc đã chạy APK/A06.

**Đóng 2 P2 +1 P3 trong phạm vi bắt tay đã báo.** Chạy lại nguyên fixture brain
(SHA256 `4492c10d806acba3740612edd77e32ecd9d13375974d660b182a0870d6a0c7c4`),
không đổi kỳ vọng để khớp code: **19/19 PASS, 0fail/error/skip, Gradle14s**.
Trước sửa cùng bộ: 11PASS/8FAIL. Không chạy lại toàn301 test hay lint của owner.

| Điểm đã báo | Nguồn sửa KetNoiWs.kt | Kết quả focused |
|---|---|---|
| P2-1 Upgrade/Connection thiếu hoặc sai | :93–96, đúng một Upgrade websocket; Connection tách token dấu phẩy | 4 negative từng FAIL nay PASS; mixed-case/token-list hợp lệ vẫn PASS |
| P2-2 extension/protocol không yêu cầu | :97–98, từ chối khi header xuất hiện | 2 negative nay PASS |
| P3 status giả/Accept trùng | :78/:85–86 regex Status-Line; :99–100 đúng một Accept | 2 negative nay PASS |

`:69` gọi validator trước khi trả kết nối; lỗi vẫn đi qua đóng socket `:72–74`.
Status200, Accept thiếu/sai vẫn bị chặn. Nonce8 kết nối decode16byte, khác nhau;
vector RFC cố định đúng. Owner KetNoiWsTest5/5 (gồm403, gửi/nhận khung) giữ xanh.
Phần request/host/cổng/token/khung không thay trong diff KetNoiWs so e724a924.
Không thấy blocker mới trong phần sửa này; chưa audit đầy đủ parser khung,
timeout slow-drip hoặc mọi dạng HTTP lỗi ngoài bộ đã ghim.

## Lệnh và bằng chứng

Trên worktree tách tại pin, đưa nguyên fixture từ commit review cũ vào test
brain (không dùng bản frontend đổi package/tên để thay bằng chứng độc lập):

```bash
git show d476d386:server/brain/reviews/WsHandshakeReviewProbe.kt > android/app/src/test/java/vn/live/assistant/brain/WsHandshakeReviewProbe.kt
ANDROID_HOME=/home/duckcy/Android/Sdk JAVA_HOME=/home/duckcy/Android/jdk-21 \
GRADLE_USER_HOME=/home/duckcy/.gradle CUDA_VISIBLE_DEVICES= \
./android/gradlew -p android --offline --no-daemon --max-workers=2 testDebugUnitTest \
  --tests 'vn.live.assistant.brain.WsHandshakeReviewProbe' \
  --tests 'vn.live.assistant.brain.WsNonceReviewProbe' \
  --tests 'vn.live.assistant.giong.KetNoiWsTest'
```

`WS-HANDSHAKE-997188a-evidence.json` ghi số ca, SHA fixture/XML; XML gốc ở
`ws-handshake-997188a/`. Matrix13 +nonce/vector1 +owner5 =19. Bản chép fixture
tạm đã bỏ sau test, không sửa production hoặc thêm test auto-collect vào main.
Chỉ loopback giả cổng tạm, không877x, API thật/key/GPU/adb. Không build APK,
không xác minh APK7d288a6d hoặc bắt tay qua cáp trên điện thoại; cần slot/GO
thiết bị riêng cho bằng chứng đó.

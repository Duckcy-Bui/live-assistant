# Review đường đọc key Android A3

Nguồn ghim: `d5e5643c1d742d741c5ff70bb0dd7598aa89264d`. Giao việc lead 24/10 10:31.

**ĐẠT phạm vi đọc key → giữ chỗ → client, bằng source và JVM fixture.** Không kết luận toàn màn key đạt: QA đã báo hai lỗi riêng ở nhãn và lưu key trên d5; frontend có bản sửa 5091f25, ngoài pin này. Không kiểm Android Keystore/TLS thật.

| Vị trí ở pin nguồn | Kết luận |
|---|---|
| `android/app/src/main/java/vn/live/assistant/phien/PhienChung.kt:112` | `keyProvider` là closure gọi `khoKey.doc()`, chưa đọc khi tạo client. |
| `android/app/src/main/java/vn/live/assistant/brain/ShopMessagesClient.kt:249` / `:257` | Reserve commit trước đọc key; bị trần thì không gọi provider. Provider ném lỗi chỉ thành `key_unavailable`, bỏ message. |
| `android/app/src/main/java/vn/live/assistant/bimat/KhoKey.kt:71` / `:86` | Không có tệp, lỗi giải mã/Keystore, tệp hỏng trả null; client đổi thành `key_unavailable`. Byte giải mã được xoá trong finally. |
| `android/app/src/main/java/vn/live/assistant/brain/ShopMessagesClient.kt:258` / `:259` | Key sai định dạng thành `invalid_key`; chưa mở HTTP. Key hợp lệ chỉ dùng Authorization, không trace. |
| `android/app/src/main/java/vn/live/assistant/brain/ShopMessagesClient.kt:344` | Chưa gửi body mà lỗi thì FINAL 0đ, NOT_SENT; không giữ unknown. |
| `android/app/src/main/java/vn/live/assistant/phien/NguonShop.kt:102` / `:111` / `:121` | Log mã đóng/trạng thái/tiền, lỗi ngoài chỉ tên lớp; không nội dung key/exception message. |

Làm rõ “không ghi request”: **không HTTP, không attempt_start**. Ledger vẫn giữ **một dòng FINAL 0đ** và cận reserve gốc để có dấu vết. Không xoá dòng này. Khi reserve bị từ chối thì không thêm dòng mới.

## Bằng chứng

19 JVM test PASS, 0 lỗi/trượt/bỏ qua (7 mới + 6 KhoKeyTest + 6 ConnectionBoundaryTest), Gradle offline BUILD SUCCESSFUL 37s. Ca mới: thiếu tệp; năm dạng lỗi cipher/Keystore giả; tệp hỏng; exception chứa dấu kiểm bí mật giả; trần hết không đọc key; provider nhìn thấy RESERVED đã commit; key giải mã sai định dạng. Trace/notices/delivery/settlement/snapshot không có dấu kiểm giả. `openConnection` là hàm giả ném lỗi, không socket thật.

Lệnh (JDK21/SDK và Gradle cache sẵn có):

```sh
JAVA_TOOL_OPTIONS="-Djava.io.tmpdir=$PWD/.review-key/tmp" ./android/gradlew -p android --offline --no-daemon --max-workers=2 testDebugUnitTest --tests 'vn.live.assistant.brain.KhoKeyClientReviewTest' --tests 'vn.live.assistant.bimat.KhoKeyTest' --tests 'vn.live.assistant.brain.ConnectionBoundaryTest'
```

Tổng/XML và SHA nguồn test/log: `android-key-client-review.json`. Test mới dùng kho file tạm và cipher giả; không chứng minh mã hoá phần cứng, không đọc key thật, không adb/API/GPU. Không sửa production, không tự gộp main.

# M2 Android — review độc lập nguồn tóm tắt

Pin `8d02a0ff1ab64a70752f4b48484a40df66249c43`, nền `483b7920fdf7e0cabe8256ad9c119055fd9d1fc4`. **ĐẠT phần source/JVM với tập mẫu phiên bản này; không có blocker mới ngoài các thiếu sót VN đã biết.** V01–V16 của PO `923e0ecf` (`docs/spec/m2-vn-secret-review.md`) vẫn chưa đóng, chờ commit bổ sung của brain trước khi nối gửi tóm tắt. QA đọc danh sách đó, không chạy lại hoặc tính các ca này là đã được chặn.

## Cổng an toàn và phạm vi

- `SummarySourceFilter.kt:8–12`: kết quả có `reasons` bất biến; chỉ tập rỗng mới có `canSend=true`. Phát hiện thì `sendableText=null`, kể cả `redactedText` đã che. `toString()` chỉ chứa mã/cờ.
- `:21–42`, `:69–74`: 9 mẫu PC, cờ hoa thường đúng nhóm, chuẩn hóa NFC và ranh giới chữ/số Unicode được đối chiếu với **hàm PC thật** tại pin. Nhóm credential/email/OTP/thẻ là phần mở rộng, không gọi đó là hành vi PC vốn có.
- `:55–66`: kiểm 40 nguồn/12.000 code point trước regex, cả giới hạn sau nối LF; null/C0/surrogate đơn bị chặn. `:75–96`: Luhn quét số, gộp vùng che; credential/PC che cả nguồn. Kết quả đúng bất biến cổng gửi trong ca kiểm độc lập.
- Diff chỉ thêm bộ lọc thuần, tài liệu và fixture/test/oracle/evidence. Không đổi M1, STT, loader/profile/config, tiền/ledger/GO, model/token, mạng hoặc manifest. Quét caller trong `src/main/java` chỉ thấy định nghĩa; **chưa có caller POST/UI/kho**.

## Bằng chứng QA

Archive Git riêng `/tmp/laqa-m2-archive-8d02a0f`, gồm `android/`, `profiles/`, `server/brain/`; 994 file ghim SHA. `local.properties` chỉ trỏ SDK. Build nguyên bản trước khi inject probe; toàn bộ file archive ghim vẫn khớp sau probe. Không sửa worktree brain.

| Kiểm thực chạy | Kết quả |
|---|---|
| `memory_source_vectors.py --check` | `ORACLE_MATCH 65 fixtures`, nguyên byte vector và pin nguồn khớp |
| Python oracle unit | 7 PASS |
| `clean assembleDebug testDebugUnitTest`, JDK21, Gradle offline | **393 PASS**, 0 fail/error/skip; build 29 s |
| 4 test QA inject riêng sau build sạch | **4 PASS**, 0 fail/error/skip; thời gian JUnit 1,846 s |
| Đối chiếu `safe_text` thật | 2.020 chuỗi tổng hợp; **1.923 chuỗi PC từ chối đều bị Kotlin chặn** |
| Nhóm mở rộng/ghép nguồn | 33 biến thể hoa thường/NFD; 7 khoảng trắng Unicode; 3 nhãn–giá trị tách nguồn: đều chặn và `sendableText=null` |
| Ca biên | 12.000/12.001 code point, UTF-16 emoji, 40/41 nguồn, C0/surrogate/null, nguồn quá dài; đối chứng số/ngữ cảnh an toàn giữ đúng |
| 7 hình dạng dài trong hạn | Không exception/StackOverflow; thời gian riêng cao nhất khoảng 954 ms trong JVM này, không coi là SLA Android |

Các biến thể PC gồm tiền tố/hậu tố Unicode (mark, connector, joiner, chữ/số bổ sung), NFC/NFD, hoa thường, LF/tab/NBSP/NEL và nhãn nhạy cảm ở cuối đúng 12.000 code point. Không suy tương đương mọi chuỗi Unicode từ số mẫu hữu hạn.

APK build sạch: **23.737.148 byte**, SHA256 `f632f6101f63da33690d97e0cca9b4069a3dcc26b3c14e41733e9f472776dd3d`. SHA toàn APK khác artifact owner `53555fee…`; đã so ZIP: tập tên và **nội dung từng entry giống hệt**, khác ở bao gói APK. Không tuyên bố APK nguyên byte trùng; không đọc khóa ký. Vector `memory-source-v1.json`/probe QA không nằm trong APK. Không cài máy.

## Tái chạy và giới hạn

Probe được giữ tại `tests/fixtures/android-memory-m2/`; generator nhập trực tiếp `server/brain/memory_schema.py` của archive, không dùng regex PC viết lại. Sinh resource `brain/qa-m2-pc.json`, chép `QaM2SourceReviewTest.kt` vào test tree của **archive riêng**, rồi chạy Gradle `--tests vn.live.assistant.brain.memory.QaM2SourceReviewTest`. Không chép probe vào nhánh sản phẩm.

Evidence: `bench/results/android-memory-m2-8d02a0ff/` gồm log build/Python/probe, summary đếm XML trước inject, XML QA, ca giả nén và SHA archive/manifest evidence. Lần chuẩn bị archive đầu thêm path `server/__init__.py` không tồn tại nên Git từ chối trước extract/build; đã bỏ path sai, archive sau đó mới được kiểm/build. Không dùng lần lỗi làm bằng chứng PASS.

JVM/build không chứng minh ICU/regex Android thật, quyền riêng tư đầu cuối hay xác nhận trên A06. `canSend=true` chỉ là không thấy mẫu trong phiên bản này; `redactedText` vẫn riêng tư, không log hoặc dùng thay giấy phép gửi. Các ca VN đã biết và caller xác nhận/cờ/quota/nguồn rỗng thuộc việc tiếp theo. **Không adb, API/GET, key, GPU hoặc dữ liệu owner; không merge/push.**

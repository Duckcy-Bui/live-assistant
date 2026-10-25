# T6.5c M2 — bộ lọc nguồn tóm tắt Android (owner, offline)

Nền `483b7920fdf7e0cabe8256ad9c119055fd9d1fc4`, nhánh `la-brain-android-memory-filter`. Hoàn thành mã + fixture/JVM; chờ review chéo. **Chưa nối POST/UI/kho M1, chưa chạy trên Android, chưa bật nhớ.**

## Kết quả

- `SummarySourceFilter` là hàm thuần Kotlin: không gọi model, không đọc key/kho/ảnh/âm, không I/O hay dependency mới. Khi phát hiện mẫu bí mật trả chữ đã che cùng mã, nhưng `canSend=false` và `sendableText=null`. Không tự gửi lại bản che. `toString()` không chứa chữ.
- Giữ cổng PC `safe_text` (9 mẫu); bổ sung credential có nhãn, Cookie/JWT, OTP/PIN, email và thẻ (Luhn hoặc nhãn). Credential/PC unsafe che toàn nguồn để không lộ đuôi mật khẩu nhiều dòng. Có cả ca dương, âm, tiếng Việt NFC/NFD.
- 12.000 code point/40 nguồn, kiểm cả nguồn sau ghép, chặn null/C0/surrogate đơn/đầu vào quá lớn. Không đổi prompt loader/profile, STT, giá, quota, model hoặc token.
- Oracle Python **gọi PC thật** cho mỗi fixture, ghim SHA nguồn PC và oracle. Phần mở rộng Android được ghi riêng, không coi PC đã có bộ che email/OTP/thẻ.

## Bằng chứng owner thực chạy

| Kiểm | Kết quả |
|---|---|
| `memory_source_vectors.py --check` | ORACLE_MATCH **65 fixture**, SHA nguồn + artifact khớp |
| `python3 -m unittest discover -s android/tools -p test_memory_source_vectors.py -v` | **7 PASS**, 0,016 s; đọc PC thật, pin/cap/ca âm/ca mở rộng |
| Gradle `--offline testDebugUnitTest assembleDebug` bản cuối | **393 PASS**, 0 fail/error/skip, build thành công 5 s |
| Riêng M2 trong JVM | **8 test**, gồm một test đối chiếu đủ 65 vector |
| Kiểm APK bằng ZIP | vector test không đóng vào APK; không cài máy |

Bản nháp đầu có lệch ranh giới từ Java/Python: dấu kết hợp trước `sk-…` khiến JVM không thấy `\b`, còn PC chặn. Thêm vector rồi chạy **đỏ đúng ca `boundary_combining`**; bản cuối dùng ranh giới chữ/số Unicode hoặc `_` theo Python, cả dấu kết hợp/connector/joiner và số La Mã đều khớp oracle. Log đỏ được giữ; không coi lần đỏ là kết quả bản cuối.

Evidence: [summary.json](android-memory-m2-evidence/summary.json) ghim SHA nguồn, vector, APK, log build/Python/JUnit và log phản ví dụ. APK SHA `53555feef518dc7c3a30382cd2b50de8bb6eed7c9c117c55d4734aeab9524b83`. Không có API/GPU/adb trong công việc này.

## Giới hạn cần giữ khi nối lát sau

Không coi `canSend=true` là chứng nhận không còn dữ liệu riêng tư: có thể bỏ sót bí mật không nhãn, viết cách điệu/zero-width/mã hoá; cũng có thể chặn nhầm. `redactedText` vẫn là dữ liệu riêng tư, không log hoặc dùng để tự bỏ qua cổng. Chỉ nguồn đúng byte đã kiểm mới được dùng cho POST sau này; kiểm quyền bật, xác nhận nháp, quota và nguồn rỗng thuộc caller. Marker/mã nội bộ chưa phải câu chữ UI đã duyệt.

Không đổi cờ mặc định; hàm chưa có caller sản phẩm. R2 bảo vệ màn nháp/recents, R4 đếm quota khi lỗi/hủy và quyết định owner AM1–AM4 vẫn chờ các lát sau. JVM/ZIP không chứng minh regex ICU Android thật hay riêng tư end-to-end; chưa có quyền triển khai/POST từ kết quả này.

Chi tiết quy tắc và lệnh kiểm: `android/app/src/main/java/vn/live/assistant/brain/memory/SUMMARY-FILTER.md`.

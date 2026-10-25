# M2 E05 — sửa duyệt code point

Nền 03c5f671, review voice bb4a0879. P2: Char UTF-16 tách mark ngoài BMP thành hai surrogate, Kotlin không bỏ mark dù oracle Python bỏ. Sửa duy nhất production: detectionView duyệt codePointAt + charCount, Character.getType(Int), appendCodePoint. Giữ nguồn an toàn/PC gate/cờ/POST/UI/token/model/tiền.

Vector bổ sung riêng: 18 nguồn (15 mẫu cấm thuộc credential/OTP/CCCD/STK/phone + 3 an toàn), 15 cách tách messages. Mn U+101FD, Mc U+1D165 (gồm E05 `ma\U0001D165t khau la VN_FIXTURE_ONLY`), Me U+20DD. Không có Me ngoài BMP trong Unicode oracle; không bịa fixture category đó. V1/v2 và hai oracle cũ nguyên byte, checker đều MATCH. Script mới gọi reference Python v2 thật và ghim SHA.

Owner chạy 4 hồi quy trên mã cũ: 2 FAIL (source/messages), 2 PASS (an toàn/category); giữ log/JUnit đỏ. Sau sửa, full JVM **403 PASS**, 0 fail/error/skip, assembleDebug offline **6 s**. Test mới 4 PASS, đủ source/messages/giữ ký tự an toàn/category. APK không chứa vector test; chưa cài Android. Bằng chứng/SHA ở android-memory-m2-codepoints-evidence/manifest.json. Không API/key/GPU/adb/CPU hog.

## Giới hạn đã biết, chưa xử lý trong commit

Voice bb4a0879 ghi cả oracle Python v2 và Kotlin cho qua E01 zero-width trong nhãn, E02 “của em”, E03 CCCD fullwidth, E04 LF bên trong từ. Không có caller POST và không có bằng chứng bí mật thật đã rời máy; không vì thế coi bộ lọc đủ an toàn.

Đề xuất riêng, CHƯA cài/duyệt: (1) bổ sung “em” vào tập OWN cả hai implementation, vector cả câu mô tả để kiểm chặn nhầm; (2) bản dò nhãn có tập zero-width cụ thể và chuyển Nd fullwidth về ASCII để nhận giá trị có nhãn, không NFKC toàn nguồn; (3) LF trong từ chỉ xử lý trên danh sách nhãn hữu hạn, không xoá mọi LF vì dễ ghép hai câu thành nhãn giả. Mỗi thay đổi cần bộ ca âm/nguồn an toàn và review PO/lead; nếu muốn đổi safe_text PC thì đó là scope riêng, không chỉ sửa oracle Android.

JVM không chứng minh ICU/Android runtime hoặc riêng tư end-to-end. Không bật nhớ, không đổi mặc định, không merge main.

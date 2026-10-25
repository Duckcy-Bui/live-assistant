# M2 — kiểm nguồn trước khi xin tóm tắt

Ứng viên từ `483b7920`, theo điểm R1 của PO `73482fc1`. Chỉ có hàm Kotlin thuần, chưa nối POST, UI hoặc kho M1; không đổi cờ mặc định, model, STT, quỹ hay token. Không tự bật nhớ qua buổi.

PC hiện gọi `memory_schema.safe_text` trên từng nguồn trước `begin_memory` và trước model (`server/brain/memory.py`). PC **từ chối**, không tự gửi bản đã che để model sửa. M2 giữ nguyên nguyên tắc này: phát hiện mẫu cấm thì `canSend=false`, `sendableText=null`. `redactedText` không phải giấy phép gửi. Bộ lọc không thay thế bước người dùng xem/xác nhận nháp hoặc xác nhận riêng tư.

## Giao diện

- `SummarySourceFilter.inspect(String?)`: kiểm một nguồn chữ.
- `inspectMessages(List<String>)`: ghép toàn bộ nguồn bằng LF rồi kiểm; phát hiện được nhãn `mật khẩu` và giá trị nằm ở hai đoạn liên tiếp. Đây là **kiểm cả nguồn**, không tự loại dòng nguy hiểm rồi gửi phần còn lại.
- `SummarySourceCheck`: `canSend`, `sendableText`, `redactedText`, tập mã `reasons` bất biến. `toString()` chỉ chứa mã và cờ, không chứa chữ nguồn.
- Mã đóng: `INVALID_TEXT`, `TOO_LONG`, `PC_UNSAFE`, `CREDENTIAL`, `OTP`, `EMAIL`, `CARD`, `IDENTITY`, `BANK_ACCOUNT`, `PHONE`. Ba mã cuối chỉ dùng nội bộ, chưa nối wire/UI. Không dùng exception chứa dữ liệu nguồn để báo lỗi nội dung.

Caller ở lát sau phải gửi **chính `sendableText` của nguồn đã kiểm**, không kiểm rồi lấy nguồn cũ/nguồn mới để gửi. Hiện chưa có caller sản phẩm nên chưa có bằng chứng 0 POST trên Android. Giá trị rỗng chỉ có nghĩa không thấy mẫu cấm; kiểm nguồn rỗng, quota, cờ, quyền xác nhận vẫn là trách nhiệm lớp gọi sau này.

## Quy tắc phiên bản 1

| Nhóm | Cách xử lý |
|---|---|
| PC | Cùng 9 mẫu của `safe_text`: tiền tố key; nhãn mật khẩu/API key/secret/authorization; Bearer; PEM private key; data ảnh/âm; chuỗi dài giống binary; transcript có vai; HTML; code fence. |
| Credential mở rộng | Nhãn token/access/refresh/auth/id token, client secret, session key/token/id, Cookie/Set-Cookie, JWT có ba phần. Che **cả nguồn** khi có credential hoặc bất kỳ mẫu cấm PC; không để đuôi mật khẩu nhiều từ/nhiều dòng hiện lại. |
| OTP/PIN | Nhãn OTP/PIN hoặc mã xác thực/xác minh/dùng một lần/bảo mật, sau đó 4–8 chữ số ASCII (có thể cách bằng khoảng trắng hoặc dấu gạch). Không che số đơn 123456 không có ngữ cảnh. |
| Email | Nhận diện rộng địa chỉ có `@`, cả Unicode/tên miền nội bộ; che vùng khớp. Đây không phải trình xác thực RFC. |
| Số thẻ | Dãy 13–19 chữ số ASCII, cách bằng khoảng trắng/gạch, đúng Luhn; hoặc có nhãn số thẻ/card number/PAN thì chặn cả khi checksum sai/giá trị ngắn. Che vùng khớp. |

Các nhóm mở rộng không được nhận là hành vi PC đã có. Vector lưu `pc.allowed` riêng, gọi **hàm PC thật** để tạo giá trị; mọi ca PC từ chối trong vector đều bị Kotlin chặn. Chưa chứng minh tương đương mọi chuỗi Unicode hoặc khả năng phát hiện mọi bí mật.

Ranh giới từ dùng chữ/số Unicode và `_` như Python `re`; không dùng trực tiếp `\b` của JVM vì JVM còn nhận dấu kết hợp/connector/joiner là từ. Có vector phản ví dụ cho cả ba và chữ số La Mã.

Giới hạn 12.000 Unicode code point/40 nguồn theo `MemoryPolicy` PC. Kiểm kích thước trước regex; từ chối C0 trừ LF/tab, surrogate đơn và null. Sau đó chuẩn hoá NFC, bỏ khoảng trắng hai đầu như `safe_text`. Không đụng byte prompt/profile. Số quá dài được quét tuyến tính khi kiểm Luhn. Đầu vào quá hạn/sai Unicode chỉ trả dấu che, không echo.

## Bổ sung VN phiên bản 2 (PO 923e0ecf)

Giữ nguyên v1 làm lịch sử. V2 nhận nhãn CCCD/CMND/căn cước, STK/số tài khoản, SĐT/điện thoại kèm số; mật khẩu/token với “của tôi/mình/bạn”, “đăng nhập”; OTP/PIN không giới hạn 4–8 số và số viết bằng chữ khi có nhãn. Không dùng checksum/độ dài để cho phép bí mật có nhãn đi qua. V01–V16 và C01–C05 đều phải bị chặn.

Tạo bản dò NFD bỏ dấu, đổi đ thành d và chữ thường chỉ để tìm mẫu. Không trả bản dò làm nguồn. Khi khớp mẫu VN, che **toàn nguồn**, `canSend=false`, `sendableText=null`; không để sót phần giá trị sau dấu chấm/khoảng trắng hoặc nhiều dòng. Nguồn an toàn vẫn theo NFC/strip của PC như v1. Số không nhãn, “OTP hết hạn sau 30 giây”, “Điện thoại đã hết pin” và câu hướng dẫn không chứa giá trị vẫn được giữ. Quy tắc có thể chặn nhầm nhãn theo sau dấu phân cách trong văn bản mô tả; ưu tiên không tự gửi.

## Giới hạn riêng tư

`[ĐÃ CHE]` là marker nội bộ, chưa phải câu chữ UI được duyệt. Bản đã che vẫn có thể chứa thông tin cá nhân không thuộc các mẫu này: không log, không telemetry, không dùng nó làm nguồn gửi thay thế. Bộ lọc hữu hạn có thể chặn nhầm (ví dụ chuỗi số hợp lệ Luhn hoặc email trong tài liệu) và bỏ sót bí mật không nhãn, bị mã hoá, viết cách điệu/zero-width, số viết bằng chữ không có nhãn được nhận hoặc tách giữa các ký tự. Kết quả `canSend=true` chỉ xác nhận không thấy các mẫu đã định nghĩa, không xác nhận nguồn không còn dữ liệu riêng tư. Màn nháp/recents và quy tắc quota khi huỷ/lỗi vẫn thuộc các lát sau.

## Kiểm offline

```sh
python3 android/tools/memory_source_vectors.py --check
python3 android/tools/memory_source_vectors_v2.py --check
python3 -m unittest discover -s android/tools -p 'test_memory_source_vectors*.py' -v
ANDROID_HOME=/home/duckcy/Android/Sdk JAVA_HOME=/home/duckcy/Android/jdk-21 \
  ./android/gradlew -p android --offline testDebugUnitTest assembleDebug
```

`memory-source-v1.json` chỉ ở test resources, 65 fixture giả; ghim SHA oracle Python + ba file PC liên quan. `--check` so nguyên artifact và các SHA, không sửa artifact. Nếu PC thay quy tắc, cần review/release vector mới, không âm thầm coi oracle cũ vẫn khớp. Không key thật, tài khoản thật hoặc hội thoại người dùng trong fixture. JVM/build không phải chứng cứ runtime Android hay nghiệm thu riêng tư.

V2 có 103 nguồn + 30 ca ghép messages, ghim oracle Python/PC và SHA artifact v1. Chỉ fixture giả, chưa kiểm regex trên Android thật.

## Hồi quy E05 — code point (review bb4a0879)

View bỏ dấu duyệt NFD theo Unicode code point, không theo từng Char UTF-16; xét Mn/Mc/Me trên Int và appendCodePoint khi giữ. Vector bổ sung riêng `memory-source-codepoints.json` (18 nguồn + 15 messages) dùng Python v2 làm oracle, giữ nguyên v1/v2 lịch sử. Mn U+101FD và Mc U+1D165 ngoài BMP; Me U+20DD trong BMP (Unicode của oracle không có Me ngoài BMP). Emoji/ký tự ngoài BMP an toàn không bị tách hoặc biến đổi trong nguồn trả.

Giới hạn đã đo bởi voice bb4a0879, chưa sửa: E01 zero-width chen trong nhãn; E02 sở hữu “của em”; E03 số CCCD fullwidth; E04 LF chen trong một từ. Oracle Python v2 lẫn Kotlin hiện cho qua; không gọi đây là bảo đảm không có bí mật. Bộ lọc chưa nối POST. Đề xuất mở rộng phải có quy tắc chung Python/Kotlin và review riêng; E05 không tự mở rộng các quy tắc đó.

Kiểm bổ sung: `python3 android/tools/memory_source_codepoint_vectors.py --check`.

## Ứng viên v3 E01–E04 (chờ review)

PC `safe_text` và Kotlin bổ sung chung nhãn mật khẩu/khóa API + CCCD/CMND/căn cước: zero-width tập hữu hạn, “của em”, số fullwidth, LF/literal escape trong nhãn. View chỉ để phát hiện, không biến đổi nguồn an toàn. Các nhóm M2 khác không tự mở rộng theo thay đổi này. PC có thể chặn thêm nguồn tóm tắt và note cũ; xem `server/brain/reviews/MEMORY-EVASIONS-E01-E04.md` trước gộp.

V1/v2/codepoint giữ làm lịch sử; trường pc và SHA nguồn của chúng thuộc phiên bản cũ. Checker hiện hành: `python3 android/tools/memory_source_vectors_v3.py --check` (139 nguồn + 23 messages, kiểm SHA artifact cũ). Các lệnh v1/v2 ở trên chỉ tái lập được trên commit nguồn đã ghim; không dùng để ghi đè vector lịch sử trên PC policy mới.

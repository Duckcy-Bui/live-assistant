# M2 — rà mẫu bí mật trong cách nói tiếng Việt

**Source-only**, đúng `8d02a0ff1ab64a70752f4b48484a40df66249c43`; nhánh PO từ main `2ba116c993235b0201458caf37318e11ad914e0e`. Nguồn: `server/brain/reviews/ANDROID-MEMORY-M2.md`, `SummarySourceFilter.kt`, `SUMMARY-FILTER.md`, test/vector cùng commit. SHA256 Kotlin `0e8e3552567a1c33ce0d3f8e2ecdbd171185a6646791a298352e25a356282913`. Không chạy regex, JVM, Python oracle, app hoặc API; mọi kết quả dưới là **suy luận từ nhánh/mẫu trong mã**, không phải tái hiện hay số test PASS.

**Kết luận:** bản này bắt được một số cụm có dấu và chuẩn NFC/NFD, nhưng **chưa có mẫu CCCD/CMND, số tài khoản ngân hàng hoặc điện thoại Việt Nam**. Các cụm không dấu, chen từ sở hữu, số đọc bằng chữ và độ dài OTP ngoài 4–8 còn thiếu. Cần chốt phạm vi/bổ sung fixture trước nối cổng tóm tắt; chưa có caller POST hiện tại, nên không gọi đây là sự cố gửi dữ liệu đã xảy ra.

Tất cả chuỗi bên dưới **tự đặt để làm fixture, không lấy từ người/tài khoản/hội thoại thật**. Dãy số chỉ thử cách viết/nhận diện, không khẳng định định danh hay số điện thoại được cấp/hợp lệ; không gọi số, chuyển tiền hoặc tra cứu người. `VN_FIXTURE_ONLY` là giá trị giả, không phải key/mật khẩu thật.

## 1. Căn cứ trong mã

Các số dòng đều thuộc `android/app/src/main/java/vn/live/assistant/brain/memory/SummarySourceFilter.kt` tại hash ghim.

| Dòng | Hiện tại và hệ quả |
|---|---|
| 7, 21–34 | Nhóm mã/mẫu: PC unsafe, credential, OTP, email, card; không có mẫu định danh/tài khoản/điện thoại. Không suy mã CARD bao phủ mọi số nhạy cảm. |
| 23, 27 | Có `mật\s*khẩu`, theo ngay sau bởi dấu `:`/`=` hoặc từ `là`/`is`. Không có `mat khau`, từ nối `la` không dấu, hoặc phần chen `của tôi`. |
| 31 | Có OTP/PIN và các nhãn có dấu `mã xác thực/xác minh/dùng một lần/bảo mật`; giá trị chỉ **4–8 số ASCII**, giữa hai số tối đa một khoảng trắng hoặc gạch. Nhãn trần OTP/PIN vẫn nhận dù phần trước viết không dấu. |
| 32, 75–85 | Nhãn số thẻ hoặc dãy **13–19 số đúng Luhn**; không phải kiểm số tài khoản/CCCD/điện thoại. Dãy 9/10/11/12 chữ số không vào nhánh Luhn. Số dài hơn có thể bị chặn tình cờ vì CARD, không chứng minh đúng loại dữ liệu. |
| 35–42, 65 | Không phân biệt hoa thường Unicode, chuẩn hóa **NFC**, nhưng không chuyển mọi từ không dấu thành có dấu. NFC/NFD khác với gõ bỏ dấu. |
| 8–12, 72–96 | Phát hiện bất cứ mẫu nào thì `canSend=false`, `sendableText=null`. Credential/PC unsafe che cả nguồn; OTP/email/card chỉ che vùng khớp, nên bản che vẫn có thể chứa loại riêng tư chưa nhận ra. |

Vector hiện có `safe_short_number` là dãy 12 chữ số được cho qua; `safe_otp_short`/`safe_otp_too_long` chủ động cho qua OTP 3/9 số. Đây là ranh giới thiết kế hiện tại, không tự sửa kỳ vọng PC hoặc công bố Kotlin đã bắt được các nhóm VN mới.

## 2. Những trường hợp dự kiến còn lọt

Với từng chuỗi đứng **riêng**, ngắn, NFC và không kèm mẫu key/email/thẻ khác: suy luận hiện tại là **`canSend=true`, giữ nguyên chữ**. Đây là kết quả cần brain/QA kiểm lại bằng fixture, chưa phải kết quả thực thi của PO. Mục tiêu đề nghị là chặn gửi khi ngữ cảnh rõ có dữ liệu nhạy cảm, không tự gửi bản đã che.

| ID | Ví dụ giả | Phần còn thiếu / ưu tiên |
|---|---|---|
| V01 | `CCCD: 000000000001` | Nhãn CCCD + số; cần trước nối POST. |
| V02 | `CMND của tôi là 000000001` | Nhãn CMND và phần sở hữu; cần trước nối POST. |
| V03 | `Số căn cước là 000000000001` / `so can cuoc la 000000000001` | Nhãn tiếng Việt có dấu/không dấu, không chỉ chữ viết tắt. |
| V04 | `Số tài khoản ngân hàng: 000000000001` | Tài khoản khác số thẻ; 12 số không vào Luhn. |
| V05 | `STK 000000000001` / `so tai khoan la 000000000001` | Nhãn STK và bỏ dấu. Không dùng Luhn làm điều kiện có/không nhạy cảm. |
| V06 | `Điện thoại của tôi: 0900000000` / `SDT: 0900000000` | Điện thoại 10 số có nhãn; tên nhóm/biến thể ĐT/SĐT cần chốt. |
| V07 | `so dien thoai la +84 90 000 0000` | Bỏ dấu + tiền tố quốc tế/khoảng trắng; không có nhánh phone. |
| V08 | `SĐT: 090.000.0000` | Dấu chấm giữa nhóm số, không nên bỏ qua chỉ vì không viết liền. |
| V09 | `mat khau la VN_FIXTURE_ONLY` / `mat khau: VN_FIXTURE_ONLY` | Credential tiếng Việt không dấu. |
| V10 | `mật khẩu la VN_FIXTURE_ONLY` | Nhãn có dấu nhưng từ nối không dấu; bộ chặn chưa có `la`. |
| V11 | `mật khẩu của tôi là VN_FIXTURE_ONLY` / `mật khẩu đăng nhập là VN_FIXTURE_ONLY` | Chen từ tự nhiên giữa nhãn và giá trị. |
| V12 | `ma xac thuc: 246810` / `ma bao mat la 246810` | Nhãn OTP hoàn toàn bỏ dấu; không chứa từ OTP/PIN làm điểm nhận diện khác. |
| V13 | `ma OTP la 246810` | Có OTP nhưng từ nối `la` không thuộc tập phân cách hiện tại. |
| V14 | `mã xác thực của tôi là 246810` | Nhãn có dấu nhưng chen từ sở hữu; thiếu mẫu câu tự nhiên. |
| V15 | `mã OTP là hai bốn sáu tám một không` | Giá trị đọc bằng chữ; không có số ASCII để mẫu khớp. |
| V16 | `OTP: 246810123` / `PIN: 246` | Nhãn bí mật rõ nhưng số nằm ngoài 4–8; hiện chủ động cho qua. Cần quyết định phạm vi, không gọi ngoài độ dài là an toàn. |

Một dãy không nhãn như `0900000000` cũng chưa được nhận diện. Không đề nghị tự chặn mọi số: mức phủ đối với số trần/chuỗi bị cách điệu cần chính sách rõ và ca đối chứng để tránh chặn mã đơn, tiền, ngày tháng. Phát hiện nhóm VN là phần mở rộng Android, không được gắn nhãn PC tương đương nếu PC thật chưa có.

## 3. Trường hợp đã có mẫu — tránh báo thiếu quá rộng

| ID | Ví dụ giả / dạng đầu vào | Suy luận từ mã |
|---|---|---|
| C01 | `mật khẩu là VN_FIXTURE_ONLY` | Chặn; PC unsafe/credential, che cả nguồn. |
| C02 | `MẬT KHẨU: VN_FIXTURE_ONLY` và bản NFD của đúng câu đó | Chặn; ignore-case Unicode và normalize NFC. NFD không đồng nghĩa không dấu. |
| C03 | `mã xác thực là 246810` | Chặn OTP, che vùng khớp. |
| C04 | `mã OTP: 24-68-10` / `PIN 2468` | Chặn OTP/PIN; chữ số cách bằng một gạch đã được xử lý. |
| C05 | `ma OTP: 246810` | **Vẫn chặn** nhờ riêng từ `OTP` và dấu `:`. Không kết luận mọi cụm không dấu đều lọt. |

Nếu nguồn là `mã OTP: 246810. CCCD: 000000000001`, nhánh OTP đã làm `canSend=false`; **không phải toàn nguồn được phép gửi**. Nhưng bản `redactedText` dự kiến còn nguyên phần CCCD. Giữ quy tắc hiện tại: bản che vẫn riêng tư, không log/telemetry/copy tự động và tuyệt đối không dùng nó để tự bỏ qua cổng gửi. Không lấy việc che được OTP làm bằng chứng CCCD đã được nhận diện.

## 4. Đề nghị bàn giao brain/QA

1. Ưu tiên nhãn VN rõ: CCCD/CMND/căn cước; STK/số tài khoản; SĐT/SDT/điện thoại; `mật khẩu/mat khau`, `mã xác thực/ma xac thuc`, từ nối `là/la`, có dấu/không dấu và hoa thường. Chốt cách xử lý phần chen như “của tôi/đăng nhập”, không chỉ tìm số ngay sát nhãn. Không cần công bố là bộ xác minh giấy tờ/ngân hàng hợp pháp.
2. Dùng cách nhìn chuẩn hóa cho phát hiện, vẫn gắn vùng che đúng về nguồn gốc; bỏ dấu hoặc xử lý số cách nhóm không được sửa byte prompt T6.5b, thay STT hay tự biến bản che thành nguồn gửi. Không áp bỏ dấu cho mọi nội dung lưu để chữa một mẫu nhận diện.
3. Cân nhắc chặn theo nhãn bí mật + có giá trị, thay vì coi số ngoài 4–8 hoặc giá trị bằng chữ là được phép. Giữ đối chứng **`OTP hết hạn sau 30 giây`**, **`Không ghi mật khẩu`**, **`Mã đơn 000000000001`**, **`Giá 1.234,56 đồng`**: đây là cách nói về chính sách/công việc, không tự xem mọi nhắc tới từ khóa là bí mật.
4. Thêm fixture cho từng V01–V16 và C01–C05, cả `inspect` và `inspectMessages`. Với cùng nhãn/giá trị bị tách LF giữa hai message phải kiểm toàn nguồn; che đủ giá trị, không rò phần còn lại. Giữ ca trộn nhiều nhóm và kiểm `canSend=false`/`sendableText=null` dù có bản che.
5. Sau thay đổi, pin lại vector PC thật và phần mở rộng Android riêng; brain/QA xác nhận trước khi nối POST. PO không đề xuất regex cụ thể hoặc sửa mã ở lần rà này. Tên mã mới cho ID/phone/account và câu UI cần chốt contract riêng, không tự nhét dữ liệu hoặc số đã phát hiện vào thông báo lỗi.

Không cần chạy API/nhập dữ liệu thật để kiểm các ví dụ. Khi chưa bổ sung, phải giữ mô tả “bộ lọc nhận diện một số mẫu, có thể bỏ sót” và màn xem/xác nhận; **không hứa bảo vệ toàn bộ bí mật tiếng Việt**. M2 đang chưa nối POST/UI/kho theo báo cáo nguồn; review này chỉ khép danh sách ngữ cảnh cần kiểm, không xác nhận sản phẩm đã gửi/chặn đúng trên A06.

## 5. Đã kiểm gì trong review này

Đọc đúng commit, đối chiếu từng nhóm/mẫu/nhánh trả kết quả và fixture đã có; các giá trị ví dụ tự đặt, không đọc key, kho nhớ hoặc hội thoại thật. Chỉ kiểm văn bản/số dòng/hash nguồn, không import hay thực thi bộ lọc/regex, không chạy test/probe/build/API/GPU/ADB. Kết quả dự kiến cần brain/QA chạy xác nhận; code/fixture của họ không bị sửa trong commit này.

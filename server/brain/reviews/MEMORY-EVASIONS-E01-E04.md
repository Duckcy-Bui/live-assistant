# Ứng viên E01–E04: PC và Kotlin cùng chặn nhãn né

Nền `d383dd72`, nhánh `la-brain-memory-evasion`. Source review gốc `bb4a0879`. Chưa gộp, chờ review; không mở POST Android/UI/owner AM1–4.

## Quy tắc và giới hạn

Thêm `memory_secret_labels.py`; `memory_schema.safe_text` giữ chín mẫu cũ, từ chối thêm khi helper phát hiện, vẫn trả lỗi `unsafe_content` không chứa giá trị. Kotlin thêm `SecretLabelEvasions`, đưa cùng nhãn CREDENTIAL/IDENTITY vào cổng hiện có: che toàn nguồn, canSend=false, sendable=null.

Bản dò riêng dùng code point: NFD/bỏ mark, đ→d, chữ thường; bỏ tập hữu hạn U+200B/U+200C/U+200D/U+FEFF và cách viết literal \u200b/c/d/feff; chỉ chữ số fullwidth U+FF10–FF19 chuyển ASCII. Literal \n được biểu diễn bằng LF trong bản dò; **chỉ các chữ bên trong nhãn hữu hạn** được ngăn bằng LF. Không xoá mọi LF, không NFKC/giải mã escape bất kỳ, không đổi nguồn an toàn trả về.

Phạm vi mới chung hai phía: “mật khẩu/khóa API” có giá trị sau `:`, `=`, là/is; CCCD/CMND/(số) căn cước có số theo sau. Cho cụm sở hữu tôi/mình/bạn/**em**, đăng nhập/ngân hàng như pattern. Đủ bốn ca voice nguyên văn: E01/E04 thực ra lưu literal escape; test có cả literal lẫn ký tự thật. Mở rộng này cũng chặn nhãn không dấu, mark ngoài BMP, số căn cước ASCII/fullwidth. **Không tuyên bố mọi token/OTP/email/số điện thoại viết cách điệu được phát hiện**: các rule Android M2 khác vẫn giữ nguyên, PC chưa được nâng toàn bộ thành bộ lọc M2. Bí mật không nhãn/mã hóa/homoglyph khác/đại từ khác vẫn có thể lọt; false positive với tài liệu ví dụ có nhãn+giá trị là chủ ý bảo thủ cần review.

## Thay đổi hành vi PC cần chấp nhận trước gộp

- Nguồn trước đây được phép nay có thể làm yêu cầu tóm tắt bị từ chối **trước gọi provider**. Ca MemoryController thật với 6 biến thể E01–E04 xác nhận provider 0 lần, không nháp; không thay quota/tiền/GO.
- Cùng safe_text còn kiểm nội dung lưu/sửa và khi đọc note PC. Note cũ chứa mẫu mới có thể không xuất hiện trong list, nhận warning `invalid_file`; `get` trả `unsafe_content`. Test kho tạm xác minh file vẫn nguyên byte, **không tự xóa/di trú**. Cần lead/PO nhận tác động này, không coi riêng thay đổi giao diện gửi tóm tắt.
- PC giữ NFC/strip hiện có; Kotlin nguồn an toàn giữ nguyên cách cũ. Không tự gửi bản đã che. Không log source/key; fixture đều giả.

## Vector và bằng chứng

V1/v2 + codepoints giữ nguyên byte so commit nền (SHA ở evidence/summary). Thêm v3 **139 nguồn + 23 messages**, gồm 103 input v2 với quyết định PC hiện hành, 23 biến thể cần chặn và 13 ca an toàn. V3 gọi safe_text PC thật; Kotlin kiểm đầy đủ expected/reasons/che/null và PC-block ⇒ Kotlin-block. Không diễn giải lại trường pc lịch sử của v1/v2 như trạng thái hiện nay.

Hai test frozen Python nay kiểm SHA artifact lịch sử, không đòi SHA memory_schema hiện tại bằng nguồn cũ. Oracle v1/v2 và script codepoint cũ giữ nguyên; lệnh `--check` của chúng ghim code cũ nên không dùng để chứng nhận nhánh mới. **Lệnh hiện hành: `python3 android/tools/memory_source_vectors_v3.py --check`**; kiểm cả artifact v3/source pins và SHA ba artifact cũ. Muốn tái lập nguyên bản v1/v2, dùng commit lịch sử được ghim, không ghi đè chúng.

| Owner thực chạy | Kết quả |
|---|---|
| Đối chứng safe_text từ git show d383dd72 | 23 mẫu trước allowed → nay blocked; 13 ca an toàn giữ |
| Unit oracle Python toàn bộ | 16 PASS, 0,083 s |
| Brain `test_memory*.py`, audit chặn key/data/socket | 56 PASS + 168 subtest, 4,09 s; audit[] |
| Thêm kiểm note cũ sau lượt trên, chạy test_memory_secret_labels | 5 PASS + 168 subtest, 2,20 s; audit[] (không cộng trùng thành tổng ca độc lập) |
| Gradle offline full unit + assembleDebug | 431 PASS, 0 fail/error/skip; 8 s |

Bản nháp đầu dùng gap regex lặp alternation, ca 10.000 LF gây StackOverflow JVM: giữ log/JUnit đỏ. Đã đổi gap thành LF đơn, literal được xử lý ở bản dò; cùng ca hiện PASS cả Python/Kotlin. Đây là lỗi trong ứng viên đang phát triển, không xóa log để lấy xanh.

Evidence `memory-evasion-evidence/manifest.json` ghim log/JUnit/SHA. Không gọi API/key/GPU/adb/CPU hog, không đọc kho thật, không có kiểm Android ICU/thiết bị. Không suy riêng tư end-to-end hay GO từ kết quả CPU.

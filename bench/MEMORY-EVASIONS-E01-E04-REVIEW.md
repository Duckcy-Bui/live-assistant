# Review E01–E04: chặn gộp do xóa và hết hạn note PC

**CHẶN GỘP — P2 xóa/retention, source + fixture.** Pin `684f0b2fa6294f6821eaf06eeb7037178971e703` trên `la-brain-memory-evasion`, nền `d383dd72`. Lead xác nhận phát hiện trái AM2/L-67; sửa sau Q11. Toàn bộ test/build dưới đây đã xong trước lúc tạm dừng để kiểm GO Q11; sau khởi động lại chỉ đọc bằng chứng và viết báo cáo, không chạy lại suite/Gradle/probe. Main vẫn đóng băng `0c1082a9`.

## P2: note mới bị coi unsafe không xóa tay được và không hết hạn

Điểm đưa thay đổi vào đường đọc/xóa: `server/brain/memory_schema.py:26` thêm `secret_labels(text)` vào `safe_text`. `MemoryStore._record` gọi lại `content` tại `server/brain/memory_store.py:140` khi đọc note cũ.

- `memory_store.py:242`: `delete(..., confirmed=True)` gọi `_record` trước khi xóa. Note hợp lệ dưới validator nền nhưng có nhãn mới bị chặn trả `unsafe_content`; không xóa file, không tăng epoch.
- `memory_store.py:159–161`: `_list` bỏ record không qua validator và chỉ trả warning `invalid_file`.
- `memory_store.py:230–233` cùng `_prune:214`: cleanup chỉ xét record đã qua `_list`. Note trên không được xét `expires_at`; vẫn tồn tại sau hạn, trong khi note đối chứng an toàn đã hết hạn bị xóa.

[Probe sở hữu QA](../tests/fixtures/memory-evasions/probe_legacy_retention.py) dùng kho TemporaryDirectory và validator **thực** từ Git nền `d383dd72`: tạo note thường, thay nội dung bằng dữ liệu giả hợp lệ theo nền (`CCCD` + chữ số fullwidth), xác minh toàn bộ content cũ hợp lệ, rồi đọc/xóa/đẩy đồng hồ giả qua expires_at. [Kết quả](results/memory-evasions-684f0b2f/legacy-delete-ttl.json): `delete_reason=unsafe_content`, control bị xóa, file mới unsafe vẫn còn nguyên byte, epoch không đổi sau delete bị từ chối. Không mở note thật.

Đây là tác động bổ sung so với việc đã được chấp thuận “ẩn note cũ, giữ file”: người dùng không xóa được và thời hạn 30 ngày không thực thi cho note đó. Không suy file cần được hiển thị/gửi lại. Cần tách xác minh cấu trúc/định danh/phạm vi/metadata để xóa và dọn hết hạn khỏi kiểm tra an toàn nội dung dùng cho đọc/hiển thị/gửi; giữ xác nhận, epoch, khóa và kiểm tra filesystem. Đây là hướng sửa đã được lead giao brain, QA không sửa production.

Phản ví dụ trực tiếp chỉ chứng minh PC MemoryStore. Android M1 không đổi trong candidate; không gán lỗi PC cho runtime Android khi chưa có bằng chứng. Chưa thử cleanup trên note thật, không xóa dữ liệu chủ dự án.

## Phần lọc E01–E04 đã kiểm

- PC/Kotlin dùng view dò riêng: NFD/bỏ dấu kết hợp, map đ/Đ, một tập zero-width thật/literal hữu hạn, LF thật/literal `\\n`, chữ số fullwidth. Không giải mã escape tùy ý/NFKC hoặc hứa chặn mọi homoglyph. Nội dung an toàn trả về giữ nghĩa/NFC+trim cũ, không lưu view đã làm sạch làm nội dung.
- Mẫu credential “của em” và nhãn CCCD/CMND/căn cước được bổ sung. Kotlin phát hiện thì `canSend=false`, `sendableText=null`, toàn nguồn bị che; không gửi đoạn còn sót. Chín pattern PC cũ giữ nguyên; các cổng runtime chặn trước FakeProvider.
- 120 biến thể QA được PC từ chối đều bị Kotlin chặn; gồm NFC/NFD/uppercase, zero-width thật/literal, LF thật/literal, combining mark supplementary. Có ca 12000 codepoint và ca an toàn giữ output. Đây là tập mẫu hữu hạn, không kết luận bộ lọc hoàn chỉnh cho mọi bí mật.
- Sáu fixture note cũ còn hạn: list ẩn + warning invalid_file, get trả unsafe_content, file/mode0600/epoch không đổi qua hai lần đọc. Việc giữ file đã xác nhận; P2 ở xóa/TTL là phát hiện riêng bên trên.
- v1/v2/codepoints và ba generator lịch sử giữ byte so nền. Không regenerate v1/v2 bằng policy mới. v3 **139 source/23 joined message**, oracle Python/JVM khớp. So actual PC nền→mới trên 139 source có **32 quyết định allowed→blocked**, không chỉ 23 mục E mới; danh sách ID trong evidence, không có dữ liệu owner.

## Bằng chứng trước pause, không cộng số trùng lặp

| Lượt QA | Kết quả |
|---|---|
| Focused PC memory store/budget/runtime/secret-label | 57 PASS +168 subtest, 4,34s; audit blocked_attempts=[] |
| Fixture PC riêng: 6 note cũ +6 safe text | 12 PASS, 0,42s; audit[] |
| Python oracle suite + v3 --check | 16 PASS; ORACLE_MATCH139 sources/23 messages, HISTORY_UNCHANGED |
| Git archive sạch android/profiles/brain | 431 JVM PASS, 0 fail/error/skip; clean assembleDebug/test 28s; 1207 file nguồn giữ SHA |
| Probe Kotlin riêng, 120 parity cases + boundary | 2 PASS, 3,523s JUnit; nguồn archive gốc giữ SHA |
| Xóa/TTL kho giả | Đã tái hiện P2; direct probe 0,084s, không phải suite |

APK archive `9e58bc70728bf04561f01dafce4ffcb23a991e18475e6fc7a1b62eb4725f53d5`, 23884731 byte; không cài và không là bản được phép thay APK A06. Không lint lại trong review này; không full brain, API/key/ADB/GPU/hog/note owner hoặc runtime thiết bị.

Đỏ của QA được giữ: generator uppercase nhầm literal `\\n` thành `\\N` (ngoài contract), rồi shell thiếu set-e chạy Gradle khi resource chưa sinh, gây một lỗi QA-only. Đã sửa generator giữ escape hợp lệ và chạy với set-e, không đổi assertion hay source sản phẩm; log đỏ và bản sửa fixture đều lưu. Không dùng lỗi setup đó làm phát hiện candidate.

[Toàn bộ evidence và SHA](results/memory-evasions-684f0b2f/SHA256.json), [summary](results/memory-evasions-684f0b2f/qa-summary.json). Chờ brain sửa xóa/TTL sau Q11 rồi QA kiểm lại đúng phần đổi; **không gộp candidate hiện tại**.

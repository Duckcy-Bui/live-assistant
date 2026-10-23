# Báo cáo sáng 24/10 — bản nháp cho chủ dự án
**CHƯA GỬI.** Cập nhật lúc 2026-10-24T00:51:01+07:00, gồm bàn giao QA đến 00:45; lead rà việc phát sinh tiếp trước khi gửi.

**Đã gộp vào main từ 22:15 ngày 23/10**
- G2 bù: shop tăng 129,2915đ, app ghi 129,2785đ, lệch −0,01%, không có khoản chưa rõ mới (`9a96704`). 11 lượt chưa đánh dấu nên chưa chấm nội dung; G2-01/02/05 là **miễn đo**, không phải đạt.
- Đã sửa mốc bắt đầu phiên kèm mã phiên (`7249c15`), thông tin tiền giọng đọc kể cả 0đ và công cụ đối soát (`35d8954`, `f741709`). Số buổi G2 cũ giữ nguyên.
- Đã gộp bộ chạy thử T5.70 và bài rà lỗi (`91c9586`); **chưa được chạy trả tiền**. Đã ghi lựa chọn GĐ3/GĐ4 của chủ dự án (`9160f3e`): giữ mục tiêu câu đầu 3,5 giây; dùng thử ba ngày theo luật đã chọn. **Mới 03:15: T5.30 đã gộp cờ tổng tự quan sát/nhớ** (`1360343` + `4035975` + `55213a6`), vẫn tắt theo phiên/hồ sơ; OBS-A40ca chưa chạy, cần GO riêng.
- Android: đã gộp bộ đối chiếu luật tiền (`84f29ce`, QA `1c7b437`), phạm vi A3/A4 (`06099a3`), câu chữ bản thử (`d280312`) và câu lỗi đã khớp mã (`f5dad74`, từ `dfe24e4`). Đây chưa phải bằng chứng app hội thoại hoàn chỉnh chạy trên A06.

**Đã đo trên Galaxy A06 5G, Android 16 — các bản Android ở nhánh thử**
- App đầu tiên đã cài và mở được (`cfb7c07`). Gói nhận giọng tiếng Việt đã tải; có 6 giọng Google đọc không cần mạng.
- Chụp được 64 khung trong 72 giây; nén ảnh trung bình 13,3 ms, 95% không quá 21,1 ms; ảnh trung bình 80 KB. Khung nổi nằm trên app khác, kéo được, Dừng chụp dừng sạch (`da7da35`). Chưa xác nhận chia sẻ riêng một app, chưa đo pin/nhiệt 30 phút.
- Nhận dạng: 27/33 câu tổng hợp có chữ tạm, kết quả cuối rỗng; tỷ lệ sai từ tạm 34,4%, so với Whisper trên máy tính 15,0% hoặc 11,7% có từ gợi ý. Chốt câu trung vị khoảng 1,6 giây (`9115775`); đây chưa phải WER giọng thật.
- Đọc trực tiếp bị chạy chồng, chỉ một câu dùng được, sai 45%; cần đọc lại riêng. Giọng Google có mốc âm đầu khoảng 90–129 ms khi đã sẵn sàng, lần khởi tạo khoảng 1–1,55 giây; chưa phải độ trễ trả lời model nghe ở loa.
- Bản sửa chống chạy chồng, lấy chữ tạm khi chữ cuối rỗng, thử phân đoạn và từ gợi ý đã chuẩn bị (`9115775`, `9944b3d`); chưa đo lại trên điện thoại. A3 đang ghép nghe/đọc, giao diện và phần gọi model; bản UI hiện chỉ trả lời mẫu.

**Chuẩn bị offline sau 23:51 — chưa đo lại trên A06**
- **APK sáng đã chốt `abba1e4`**: 57 test đạt, công cụ rà mã không báo lỗi; chưa có quyền mạng và chưa cài lại lên A06. Đã ghép nghe/đọc, khung nổi và sửa lỗi khóa nhận giọng; câu trả lời vẫn là mẫu, chưa nối model thật. Hướng dẫn thử ở `android/tools/a3-sang.md` nếu lead xác nhận đúng bản.
- **QA module giọng ĐẠT mức JVM**: `06fb3a1` (đã gộp main `c56859c`), 38 test tại bản `a4ae040`; đã đóng ba lỗi về tự nghe lại, treo lượt và vượt khóa nhận dạng. Chưa kiểm lại trên điện thoại.
- **Client trả lời cuối `bb43909`**, gồm lõi và bộ mẫu v2: QA `e518755` cùng bản gốc `98f2eb9` kiểm 125 test JVM đạt, đã đóng ba lỗi về tiền thiếu, vòng đời và chốt tiền khi hết hạn. Bản ghép/HTTP/TLS/SQLite trên Android chưa kiểm; chưa đối soát tiền Android thật.
- **Đọc chữ model theo dòng `6adae6b`**: QA `37fa87d` có 45 test JVM đạt và một phép kiểm riêng; vẫn ngoài APK sáng. Checklist ghép `8529605` + đính chính `b6a3a5d` đã xong; ghi chú QA trong ui-copy `ddd613e` còn chờ lead gộp. Bộ phận đã kiểm riêng chưa chứng minh app ghép đã chạy.

**Cần chủ dự án quyết định sáng nay — đề xuất, chưa tự áp dụng**
1. Giữ Google nhận giọng trên máy làm mặc định A3 và thử từ gợi ý trước? Đề xuất **có**: 0đ tiền nhận dạng, âm không rời máy; vẫn có thể sai từ kỹ thuật.
2. Có cần chế độ phụ dùng Whisper trên máy tính qua cáp USB? Đúng từ kỹ thuật hơn theo số thử, nhưng cần máy tính bật, gỡ lỗi USB và quyền mạng của app để nối nội bộ; chưa làm nếu chưa đồng ý.
3. Giữ không dùng nhận dạng qua ShopAIKey? Đề xuất **không dùng**: giá tham khảo khoảng 488đ/lượt, khoảng 14.600đ/giờ ở 30 lượt, chưa đo và âm rời máy.
4. Duyệt đề xuất A3: 5 lượt, trần 300đ; A4: 10 câu hướng dẫn + 5 câu giới hạn, trần 1.000đ? A4 đề xuất câu đầu ≤6 giây từng lượt, hướng dẫn ≥9/10 không bịa chi tiết quan trọng, giới hạn 5/5, WER ≤10% trên 30 câu. Tiền vẫn phải lệch ≤10%, riêng tư phải đúng; **không nới mục tiêu GĐ3 3,5 giây**.
- Chi tiết câu hỏi ở `status/owner-questions-android.md`, ngưỡng ở `docs/spec/android-a3-a4.md`. Android giữ trần 5.000đ/ngày và 7.000đ/giờ; lead kiểm trần cả team 20.000đ/ngày rồi mới cấp GO riêng.

**Sáng nay cần bấm gì trên điện thoại — sau khi lead xếp lượt máy**
1. Cắm lại A06; lead kiểm bản APK sáng `abba1e4` hoặc bản mới đã được review trước khi cài. Chỉ thử app của team, không mở dữ liệu riêng để làm mẫu.
2. Bấm **“4. Đọc trực tiếp 5 câu”**, đọc theo từng câu trên màn hình; chờ hoàn tất, không chạy nút khác hoặc mở thêm bản app.
3. Lần lượt bấm **2** (bộ câu), chờ xong → **2b** (phân đoạn), chờ xong → **2c** (có từ gợi ý). Không đọc đè; không sửa bộ từ theo đáp án sau khi đo. Team giữ riêng số từng cách, không gộp chọn kết quả đẹp.
4. Chọn chia sẻ **một ứng dụng thử của team**, kiểm khung nổi/kéo/Dừng chụp theo hướng dẫn lead. Đây chưa phải lượt gọi model trả tiền.
5. Nếu có thể dành 30 phút, để team đo pin/nhiệt khi nghe và chụp; ghi điều kiện có cắm sạc hay không. Chưa có kết quả thì giữ “chưa đo”.
6. Sau đợt thử, **tắt USB debugging (gỡ lỗi USB) và bật lại Auto Blocker**. Không cấp thêm quyền ngoài app team.

**Còn chờ:** lead review/gộp client + bridge; xác minh đủ SHA APK; rà lời proposal ghi shutdown tối đa 90 giây vì tiền đã chốt chưa có nghĩa kết nối đã dọn xong. Sau đó đo lại nhận dạng, chia sẻ một app, pin/nhiệt và tiền/âm thật A4 với GO riêng. PC còn OBS-A và các lần tối ưu cần GO; Firefox chưa cho thấy con trỏ thật trong hình chia sẻ.
**Qua đêm chỉ làm offline:** điện thoại đã rút; không adb/A06, API/GET usage trả tiền hoặc GPU chưa được giao. Không có GO qua đêm từ bản báo cáo này.

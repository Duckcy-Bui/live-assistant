# Báo cáo tối 25/10 — NHÁP, chưa gửi chủ dự án

Cập nhật từ 15:30 tới khoảng 17:48; các kết quả chạy máy/tiền dưới đây theo lead và báo cáo team, không phải lượt đo mới của PO.

**Bạn đã chốt (L-67/L-68):** giữ cách trả lời hiện tại; đồng ý đo B2/BCH, thử PC chờ im 3 giây; nhớ và tự quan sát Android theo đề xuất. Đồng ý tăng bộ lọc bí mật với điều kiện ghi chú bị chặn vẫn xóa tay/hết hạn được. Các lựa chọn không tự bật tính năng hoặc cấp GO trả tiền mới.

**Đã gộp vào main:**
- **M4 tự viết ghi chú** (`5b225aea`): lưu trên điện thoại sau xác nhận, không gọi model; đủ 20 bản thì không tự xóa bản cũ để lưu mới. Nhớ vẫn tắt mặc định; chưa nghiệm thu A06.
- **Pin/nhiệt có mốc giờ + công cụ đọc log trên PC** (`bbf9e2c1`): có thời điểm từng mẫu, tính theo thời gian thực đã ghi; log cũ thiếu mốc thì giữ chưa biết, không suy bằng số dòng. Chưa đo hao pin rút cáp trên A06.
- **Kế hoạch tự quan sát Android v2** (`f47439b4`): chỉ nguồn một app kiểm được, không lưu ảnh; bộ lọc chữ không che bí mật trong ảnh. Bộ 40 ca chia nhiều cửa sổ giờ để giữ giới hạn tiền/tần suất. Đây là kế hoạch, chưa bật tự gửi ảnh.
- **Chặn bốn cách né bộ lọc bí mật E01–E04 + sửa xóa/hết hạn PC, theo Q13** (`cfd7b9df`): ghi chú cũ bị chặn không được hiển thị/gửi, vẫn xóa được và hết hạn đúng chính sách. Không hứa lọc được mọi bí mật; phần Android xóa/đếm đã được gộp tiếp ở bản dưới.
- **Trợ năng Android** (cùng `cfd7b9df`): cải thiện nhãn, vùng bấm, tương phản và chữ lớn; kiểm nguồn/JVM/lint đã qua, chưa kiểm trình đọc màn hình thật trên A06.
- **Android xóa/hết hạn + UI “Ghi chú không hiển thị được” + đếm đủ 20 bản** đã gộp main **`15a3724a`**, kiểm chung **770 JVM** và sáu bộ không lỗi. Mục bị chặn chỉ hiện nhãn chung và cho xóa, không lộ nội dung/ID; giới hạn 20 tính cả các mục này. Nhớ vẫn tắt; chưa kiểm trên A06.
- **O0/O1 tự quan sát Android** đã gộp cùng **`15a3724a`**: mới là quy tắc và cổng nguồn ảnh trên dữ liệu thử, **vẫn tắt**. Chưa chứng minh chia sẻ đúng một app/chặn ảnh nhạy cảm trên máy thật, chưa tự gửi ảnh.
- **Q12 PC chờ im 3 giây** (`2875275f`, điều phối `75750d19`): đã gộp cấu hình/câu chữ/test, đủ sáu bộ kiểm không lỗi. Android giữ nguyên; ngập ngừng lâu có thể bị chốt sớm, chưa có kết quả dùng thật của owner.

**Q11 — chưa đủ kết quả, dừng hôm nay:**
- Bốn lượt shop tính lần lượt **0 / 53,20 / 4,05 / 4,05đ**, tổng **61,30đ**; mới **2/42 câu chấm xong**, chưa chọn B2 hoặc đổi mặc định.
- Lượt 1 chết lúc chuẩn bị giọng khi terminal sập; các lượt sau gặp request đầu/sớm chờ 30 giây không có phản hồi đầu. Lượt 4 đã thu hồi GO và nhả slot. Khoản chưa rõ vẫn giữ trong sổ và tính trần, không xóa để làm đẹp đối soát.
- **Chẩn đoán Q11:** cùng request D02 đã qua ở Q8/lượt 2 nhưng treo ở lượt 3/4; bằng chứng nghiêng về shop, **chưa chứng minh nguyên nhân** (`65854e51`), còn thiếu mốc từng pha kết nối/gửi/nhận.
- **Bước tiếp:** thêm ghi mốc các pha request và kiểm offline trước; sau đó chỉ probe riêng **tối đa 2 request, trần 25đ khi lead cấp GO**. Đây chưa phải GO, không tự chạy lại bài Q11.

**Hai sự cố đã khôi phục:** terminal/herdr sập khoảng **15:54** và máy reboot **16:57**. Lượt bị ngắt lúc chuẩn bị chưa có request trả tiền, đối soát **0đ thất thoát**; lúc reboot không có lượt trả tiền đang chạy. Đã mở lại agent đúng cờ; dữ liệu tạm `/tmp` mất phải dựng lại, file trong worktree còn.

**Còn ghép riêng:** test Q11 ghim theo main mới đã có bản sửa `16322522` và báo cáo `e1fe1ef8`, chưa coi đã gộp trong `15a3724a`.
**Tiền ngày khoảng 1.144đ thực trả / trần team 20.000đ**, theo lead; không đồng nhất với số sổ đang giữ chỗ. Chưa phát sinh lượt trả tiền mới từ bản báo cáo này.
**Còn chờ bạn:** không có câu hỏi mới; hẹn buổi cắm A06 để đọc Q9 đủ 30 câu qua cáp và đo nhiệt 30 phút (phần bắt buộc 0đ API). Lead ghim APK clean build và xác nhận cờ trước buổi; nhớ/tự quan sát không tự bật.

Nguồn: status/lead-checks.md tới 17:48, docs/decisions.md L-67/L-68 và hash gộp nêu trên. Bản cập nhật này chưa gửi owner; lead kiểm các việc còn ghép trước khi gửi.

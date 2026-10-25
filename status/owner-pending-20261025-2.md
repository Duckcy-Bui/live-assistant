Ví dụ trả lời, chưa phải quyết định: `Q10=giữ hiện tại, Q11=đồng ý, Q12=thử PC 3s, AM1=đồng ý, AM2=đồng ý, AM3=đồng ý, AM4=a, AO1=a, AO2=a, AO3=a, AO4=b, AO5=a`.

# Câu hỏi đang chờ — bản mới, NHÁP chưa gửi

Mọi đề xuất còn chờ chủ dự án; đồng ý thiết kế không tự bật tính năng hoặc thay GO/trần riêng cho lần chạy trả tiền. Bản cũ giữ nguyên.

**Q10 — Đổi mặc định?** Chọn giữ hiện tại / B (câu đầu ngắn) / BC (B + dùng lại phần đầu yêu cầu để giảm tiền) / BCH (BC + nhận giọng tạm sớm). **Đề xuất giữ hiện tại.** Q8 đúng hướng dẫn B/BC/BCH: 9/10, 9/10, 10/10; giới hạn: 8/10, 10/10, 9/10. BC còn lệnh sai; BCH thiếu cách làm rõ chữ nhỏ và có câu cụt. Mẫu chỉ 10 câu hướng dẫn mỗi bên, chưa đo tại loa thật; nhanh/rẻ hơn không bù lỗi.

**Q11 — Cho đo B2 so với BCH? Đề xuất đồng ý:** 21 ca mỗi bên (20 Q8 + C04 báo riêng); B2 đáp án trước/đủ ý/kết gọn, tối đa 320 token, BCH 240. Dự kiến **300–450đ**, trần **2.500đ/run, 1.250đ/bên**. Chuẩn bị đã kiểm lại **ĐẠT offline trên main 63b4908b** (145 kiểm tra, 50 lượt giả; 42 ca đích + 6 dạo đầu + 2 mồi), **chưa chạy thật/chưa GO**. Rủi ro thiếu ý, sai lệnh, shop chậm/STT sai; B2 thắng vẫn cần bản ≤2400 byte và kiểm lại trước bật sản phẩm.

**Q12 — Thử PC chờ im 5→3 giây? Đề xuất thử PC 3 giây.** Đỡ chờ nhưng có thể chốt sớm lúc ngập ngừng, không bảo đảm nhanh hơn đúng 2 giây. Đổi cấu hình 0đ; đo gọi model cần GO riêng. Android nhận giọng ngay trên điện thoại giữ **3,5 giây sau kết quả cuối + thời gian bộ nhận dạng chốt** (ước tính lịch sử khoảng 5 giây tổng, chưa đo mới); chế độ cáp theo PC. Chưa áp thay đổi.

**AM1 — Nhớ Android:** mặc định tắt cả cờ tổng và từng hồ sơ; mở sau QA, đúng hồ sơ phiên. Không tự tóm tắt hoặc tự gửi ghi chú cũ cùng câu hỏi. **Đề xuất đồng ý**, bạn chủ động bật/yêu cầu.

**AM2 — Lưu/xóa:** chỉ lưu sau xem/sửa/xác nhận; **30 ngày từ lưu/sửa, tối đa 20 bản/hồ sơ**, không đồng bộ/backup. Tắt vẫn xem/xóa bản cũ, không gia hạn; app không chạy thì dọn khi mở lại, không hứa xóa vật lý đúng hạn. **Đề xuất đồng ý.**

**AM3 — Gửi chữ/tiền:** viết/xem/sửa/xóa/nhắc cục bộ **0đ API**. Chỉ yêu cầu tạo tóm tắt mới gửi chữ đủ căn cứ của buổi/hồ sơ hiện tại tới ShopAIKey, không ảnh/âm/ghi chú cũ. Giữ chỗ **≤40đ/lần, ≤3 lần/60 phút**, quỹ **200đ/60 phút chung cả app**, trong trần chung. **Đề xuất đồng ý**; lỗi/hủy sau gửi vẫn có thể mất tiền, lần đo cần GO.

**AM4 — Bảo vệ ghi chú:** **a)** vùng riêng app, hạn chế chụp/chia sẻ màn ghi chú, che hình xem trước, chưa mã hóa riêng; **b)** cần mã hóa riêng trước dùng. **Đề xuất a nếu chỉ ghi việc không nhạy cảm**; không chống máy bị can thiệp. b cần thêm phát triển/kiểm thiết bị, chưa ước thời gian/giá.

Quỹ nhớ 200đ không cộng thêm vào trần; 3×40đ chỉ là 120đ giữ chỗ theo lát hiện tại. Xóa trong app không thu hồi chữ đã gửi shop hoặc bản chép ngoài. Đồng ý AM1–AM4 không tự xác nhận nghiệm thu Android.

**AO1 — Phạm vi ảnh:** **a)** chỉ một ứng dụng đã chọn và kiểm được, không xác minh được thì giữ tắt; **b)** hoãn để thiết kế vùng cắt riêng. **Đề xuất a**, chưa tự gửi toàn màn hình; chọn một app chưa bảo đảm loại mọi lớp nổi/thông báo.

**AO2 — Ảnh được gửi:** **a)** thử ảnh mẫu trước; nội dung thật chỉ mở sau kiểm phạm vi/chặn màn nhạy cảm và có danh sách app bạn cho phép; **b)** chỉ ảnh mẫu, chưa mở nội dung thật. **Đề xuất a theo hai bước.** Ảnh tự gửi ShopAIKey khi có thay đổi; bộ lọc chữ M2 không che mật khẩu/OTP trong ảnh. Cần bạn nêu app được phép trước bước nội dung thật.

**AO3 — Nhịp/quỹ:** **a)** tối đa 12 xem/6 nói/24 lần xin khung trong 60 phút trượt, nghỉ 60/180 giây; quỹ **400đ trong tổng 7.000đ/giờ**, **5.000đ/ngày Android**, giữ **≤20đ/request**, giọng trong máy 0đ; vượt giữ chỗ thì bỏ; **b)** hoãn để thiết kế mức giữ cao hơn cho ảnh lớn. **Đề xuất a**; mẫu cần giữ 20,28–27,30đ sẽ chưa gửi. Im vẫn mất tiền; không tăng trần team **20.000đ/ngày**.

**AO4 — Chủ động:** **a)** mỗi phiên tự bật, tối đa một câu 12 từ, không chen, tắt nghe/nhìn thì ngừng; gợi ý kẹt ≥90 giây chỉ khi đủ bằng chứng, chưa đo được thì im; **b)** lát đầu chỉ báo lỗi/cảnh báo mới, chưa gợi ý kẹt. **Đề xuất b** để ít làm phiền, cả hai đều mặc định tắt.

**AO5 — Đo/lưu:** **a)** chấm 40 ca qua nhiều cửa sổ giờ: nên nói ≥18/20, nên im 20/20; âm thật ≤6 giây, phiên ≥60 phút kiểm quỹ/nhịp, tiền lệch ≤10%. Không lưu ảnh/nhãn thô; metadata theo thời hạn chốt riêng, khoản chưa rõ giữ tới xử lý xong; **b)** chỉ kiểm giả 0đ trước, hoãn đo thật. **Đề xuất a sau cổng riêng tư**; cần lịch/GO/trần riêng, không thể gửi 40 ca trong một giờ với giới hạn 12 xem/giờ.

Nguồn: bản cũ owner-pending-20261025.md; Q11 lead-checks 15:03/main 63b4908b; T5.85 03b0144a; nhớ 73482fc1/56849444; kế hoạch quan sát 979f1a9a và PO 641737c5. Chưa gửi, chưa tự ghi quyết định.

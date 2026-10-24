# Nháp hỏi chủ dự án ngày 25/10 — chưa gửi

Đề nghị trả lời một dòng: `Q1=đồng ý/chưa, Q2=đồng ý/chưa, Q3=đồng ý/chưa, Q4=giữ tắt/bật, Q5=đo trước rồi xét bật/chưa, Q6=đồng ý/chưa`.

**Q1 — Cho làm buổi A4 trên điện thoại, tối đa 1.000đ?** Đề xuất đồng ý có điều kiện: 15 ca hỏi đáp (10 hướng dẫn + 5 giới hạn), đọc riêng 30 câu để đo nhận giọng qua cáp (0đ API), đúng APK đã QA, tắt khung nổi, ghim GO và đối soát tiền trước/sau.
Ảnh đã hiệu chỉnh **15/15 ca đạt lúc 22:26**, cổng sau vẽ ≥0 ms + đúng ảnh duy nhất/không hòa + đủ độ khớp. Còn kiểm đường cáp/giọng thật và xác nhận bản cài cuối trước khi hỏi model. Rủi ro: nghe sai hoặc trả lời sai; lỗi/hỏi lại vẫn có thể tốn tiền, trần 1.000đ không bảo đảm chạy đủ 15 ca.

**Q2 — Cho đo khả năng giảm tiền nhờ dùng lại lời hướng dẫn, tối đa 60đ?** Đề xuất đồng ý sau A3, khi lead đã ghim bản chạy, bảng giá và GO: đúng **3 yêu cầu (POST)**, không tự thử thêm. A3 đã xong; mã kiểm giá/quyền chạy đã qua QA offline. Rủi ro: shop có thể không giảm tiền dù đã dùng lại nội dung; tiền thử vẫn tính. Giá/bản khác kế hoạch thì chặn, không tự nâng quỹ. Đây là phép đo, chưa bật cache khi dùng hằng ngày.

**Q3 — Cho so sánh câu đầu ngắn hơn, trần 1.500đ?** Đề xuất đồng ý sau khi lead ghim kế hoạch: 69 lượt gồm phần đo và làm nóng, **≤750đ mỗi cách**; giữ các yếu tố còn lại giống nhau, đo tốc độ và chấm đủ ý theo cặp.
Rủi ro: câu ngắn có thể thiếu ý, shop chậm có thể che mất lợi ích; không bảo đảm đạt mục tiêu 3,5 giây. Cần GO riêng; không dùng kết quả nhanh hơn để bỏ qua lỗi nội dung.

**Q4 — Giữ nhận giọng tạm sớm (`stt_hint`) TẮT?** Đề xuất giữ tắt, **0đ API**. Trên câu tổng hợp, bật giúp sớm khoảng 0,2–0,3 giây nhưng số lần Whisper chạy tăng khoảng 27%; chưa đủ số giọng thật/tải chung. Rủi ro khi bật: tốn GPU hơn, có thể làm PC và điện thoại chậm nhau.

**Q5 — Chỉ xét bật dùng chung GPU có khóa (`shared_lock`) sau khi đo tải?** Đề xuất đo PC và điện thoại cùng nghe trước (**0đ API**), QA/lead xem kết quả rồi mới xét bật; chưa đạt thì giữ tắt. Rủi ro: tránh xử lý đồng thời nhưng hai bên phải chờ nhau, có thể tăng độ trễ; hiện mới có kiểm offline.

**Q6 — Đồng ý ghi âm 30 câu cáp lần tới để tìm lỗi giọng thật?** Giọng tổng hợp thử 4 cách prompt chỉ sai 4,5–5,3%, cả 6 từ kỹ thuật đều 0 lỗi, nên chưa tái hiện lỗi owner. Đề xuất đồng ý, **0đ API**: chỉ lưu trên laptop, quyền **600**, không gửi đi; **xóa ngay khi phân tích xong**; nếu chưa phân tích, tự xóa tệp quá 7 ngày **khi máy chủ chạy**. Nếu PC tắt lâu hơn 7 ngày, tệp được xóa ở lần mở máy chủ kế tiếp, **trước mọi việc khác**. Rủi ro: giọng thật có thể nằm trên laptop quá 7 ngày khi PC tắt.

Tổng quỹ ba lượt trả tiền đề nghị: **≤2.560đ**, vẫn nằm trong trần team **20.000đ/ngày**; lead phải kiểm tiền đã dùng/giữ chỗ và chốt trần chính xác trước từng GO. Mỗi lúc chỉ một lượt chạy; đồng ý nháp này không tự mở API hay giao điện thoại.
Nguồn để lead đối chiếu: lead-checks 22:19/22:26; L-57/L-60/L-61/L-62; nháp GO T5.40 `1f4f240` (sau `cf52f15`); cổng ảnh QA `449d892` và tài liệu PO `ce76dcdd`. Lead duyệt/cập nhật trước khi gửi.

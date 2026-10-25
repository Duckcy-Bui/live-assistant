Ví dụ trả lời một dòng, chưa phải quyết định: `Q10=giữ hiện tại, Q11=đồng ý, Q12=thử PC 3s, AM1=đồng ý, AM2=đồng ý, AM3=đồng ý, AM4=a`.

# Các câu đang chờ chủ dự án — NHÁP, chưa gửi

Các đề xuất dưới đây chưa được tự coi là đã duyệt; mỗi lần chạy trả tiền vẫn cần lead cấp GO và trần riêng.

**Q10 — Có đổi mặc định?** Chọn **giữ hiện tại / B / BC / BCH**. B là câu đầu ngắn; BC thêm dùng lại nội dung đầu vào để giảm tiền; BCH thêm nhận giọng tạm sớm. **Đề xuất giữ hiện tại**, vì còn lỗi nội dung.
Q8: B/BC/BCH đúng hướng dẫn **9/10, 9/10, 10/10**; giới hạn **8/10, 10/10, 9/10**. BC có lệnh sai; BCH thiếu cách làm rõ chữ nhỏ và có câu cụt. Nhanh/rẻ hơn không bù lỗi; mẫu chỉ 10 câu hướng dẫn mỗi bên, chưa kiểm tốc độ tại loa thật. Chọn đổi có nghĩa chấp nhận rõ các giới hạn này; đổi cài đặt không tự chạy trả tiền.

**Q11 — Cho đo B2 so với BCH?** **Đề xuất đồng ý**: so 21 ca mỗi bên, B2 trả ý chính trước/đủ ý/kết gọn và cho câu trả lời dài tối đa 320 token; đối chứng 240. Dự kiến **300–450đ, trần 2.500đ/run**, đã có kiểm giả/QA; chưa chạy thật.
Rủi ro: vẫn có thể thiếu ý/sai lệnh, shop chậm hoặc nhận giọng sai che lợi ích. Giữ mặc định trong lúc đo; B2 thắng vẫn cần bản đủ gọn và kiểm lại trước khi đưa vào sản phẩm.

**Q12 — Thử giảm chờ im trên PC từ 5 xuống 3 giây?** **Đề xuất thử PC 3 giây**, chưa đổi mặc định trước khi bạn đồng ý. Có thể đỡ chờ, nhưng dễ chốt sớm khi bạn ngập ngừng/nói tiếp; không bảo đảm nhanh hơn đúng 2 giây nếu câu trả lời chưa sẵn. Đổi cấu hình không tốn API; lượt đo gọi model vẫn cần GO/quỹ riêng.
**Android nhận giọng trên điện thoại:** chờ **3,5 giây sau kết quả cuối** cộng thời gian bộ nhận dạng tự chốt, thường được mô tả **khoảng 5 giây tổng**; đây là ước tính lịch sử, chưa phải phép đo mới. **Nhận giọng qua cáp dùng thời gian PC**. Không đổi nhầm Android 3,5 giây thành 3 giây trong lần thử PC. Nguồn T5.85 `03b0144a`.

**AM1 — Bật nhớ trên Android:** cờ tổng và từng hồ sơ mặc định tắt; chỉ mở sau QA, dùng đúng hồ sơ phiên. Không tự tóm tắt hoặc tự đưa ghi chú cũ vào câu hỏi. **Đề xuất đồng ý**; bạn chủ động bật/yêu cầu.
**AM2 — Lưu/xóa:** chỉ lưu sau xem/sửa/xác nhận; **30 ngày từ lần lưu/sửa**, tối đa **20 bản/hồ sơ**, không đồng bộ/backup. Tắt vẫn xem/xóa bản cũ, không gia hạn. App không chạy thì dọn khi mở lại, không hứa xóa vật lý đúng hạn. **Đề xuất đồng ý**; muốn giữ lâu hơn cần sửa/lưu lại.
**AM3 — Gửi chữ/tiền:** viết/xem/sửa/xóa/nhắc cục bộ **0đ API**. Chỉ bấm tạo tóm tắt mới gửi phần chữ đủ căn cứ của buổi/hồ sơ hiện tại tới ShopAIKey, không ảnh/âm/ghi chú cũ. Giữ chỗ **≤40đ/lần**, **≤3 lần/60 phút**, quỹ **200đ/60 phút chung cả app**, nằm trong trần ngày/giờ. **Đề xuất đồng ý**; hủy/lỗi sau gửi vẫn có thể mất tiền, đo thật cần GO riêng.
**AM4 — Bảo vệ ghi chú:** **a)** vùng riêng app, hạn chế chụp/chia sẻ màn ghi chú, che hình xem trước khi đổi app, chưa mã hóa riêng; **b)** cần mã hóa ghi chú riêng trước khi dùng. **Đề xuất a nếu chỉ ghi việc không nhạy cảm**; không chống máy bị can thiệp. b cần thêm phát triển/kiểm thiết bị, chưa ước được thời gian/giá.

Quỹ 200đ không cộng thêm vào trần; 3×40đ là tối đa 120đ giữ chỗ theo lát hiện tại. Xóa trong app không thu hồi chữ đã gửi tới shop hoặc bản đã chép ra ngoài. Đồng ý AM1–AM4 không tự bật nhớ hoặc xác nhận nghiệm thu Android.
Nguồn: bản hỏi Q10/Q11, review T6.5c `73482fc1`/kế hoạch `56849444`, T5.85 `03b0144a`. Lead duyệt rồi mới gửi; chưa thay câu trả lời owner vào bất kỳ quyết định nào.

# Live Assistant — bản thiết kế GĐ1 để duyệt

**Bản trình duyệt 22/10/2026, chưa phải kết quả nghiệm thu.**

**Cách dùng.** Trong Firefox, chọn hồ sơ Code, Nghiên cứu NestWidget, Viết tài liệu hoặc Chung. Cho phép micro, chia sẻ cửa sổ rồi nói. Trợ lý xem hình mới nhất/con trỏ, trả lời tiếng Việt ngắn, chỉ vị trí bằng lời; bạn tự bấm/gõ. Có nút dừng nghe/nhìn và đồng hồ tiền. GĐ2 dùng loa: trợ lý nói thì ngừng nhận lời; GĐ3 mới kiểm chứng nói chen.

**Dữ liệu và tiền.** Nhận dạng giọng trong máy; gửi chữ, bối cảnh cần thiết và hình qua ShopAIKey để trả lời; gửi chữ trả lời tới dịch vụ đọc. Chỉ gửi hình khi đổi, không lưu hình mặc định. Nơi nhận, kể cả dự phòng, phải được phép trước. API phát triển cả team tối đa **20.000đ/ngày**, báo ở **16.000đ**.

**Ngưỡng đã chốt:** GĐ2 nói liền **10 phút**, câu trả lời đầu **≤6 giây**, tiền lệch shop **≤10%**. GĐ3: lượt nhẹ **≤3,5 giây**, nặng **≤5 giây**, nói chen dừng **≤0,5 giây**, API **≤7.000đ/giờ** khi nói liên tục, gồm giọng đọc. GĐ4: dùng **3 ngày làm việc liền**, không khởi động lại tay. Độ trễ tính từng lượt, từ âm cuối của bạn đến tiếng trả lời có ích.

**Đề xuất cần duyệt theo L-04:** GĐ2 ≥30 lượt; GĐ3 ≥30 lượt nhẹ, ≥30 lượt nặng, 20 lần nói chen; đo chi phí đủ 60 phút. Nghe sai ≤10% trên ≥30 câu/300 từ; hướng dẫn đúng ≥18/20, không bịa chi tiết quan trọng; thiếu hình 10/10 lần nói rõ giới hạn; chọn đúng hồ sơ 20/20; nhớ đúng việc cũ ≥9/10, không bịa việc đã làm. Mạng trở lại thì nối trong ≤30 giây (5 lần thử); 5 lần thử dịch vụ lỗi; nút tạm dừng hiệu lực ≤0,5 giây. Mỗi ngày dùng thử ≥60 phút/30 lượt. Chi tiết cách chấm ở `acceptance.md`.

**Các quyết định của la-lead — tóm tắt L-01 đến L-09:**

| Mã | Nội dung |
|---|---|
| L-01 | “Nói xong” tính ở khung cuối có giọng, không tính từ lúc máy chốt câu muộn hơn khoảng 0,7 giây. |
| L-02 | la-frontend lo kết nối trang–máy chủ; la-brain lo vòng nghe–nghĩ–đọc. |
| L-03 | Khi bắt đầu nói, phần kết nối yêu cầu hình mới; phần nghe chỉ báo sự kiện. |
| L-04 | Cỡ mẫu và ngưỡng bổ sung ở trên vẫn cần chủ dự án duyệt. |
| L-05 | Giọng mặc định là coral của `gpt-4o-mini-tts`; Gemini TTS là lựa chọn cấu hình. |
| L-06 | Gom chia sẻ cửa sổ thật và đo giọng thật vào buổi GĐ2; team tự đo tiếng vọng trước. |
| L-07 | Bật máy lại thì khôi phục đúng phiên la-lead; không đụng pane khác, la-verify chưa bật. |
| L-08 | Mỗi hồ sơ có prompt ngắn và từ gợi ý Whisper riêng; chỉ nạp hồ sơ đang chọn. |
| L-09 | GĐ2 dùng loa thì tạm ngừng nghe khi trợ lý nói; chỉ hạ micro 50% để thử rồi trả mức cũ. |

**Nhờ chủ dự án trả lời qua la-lead:**

1. Có duyệt cách hoạt động và dữ liệu/nơi nhận nêu trong bản thiết kế kèm theo không?
2. Có duyệt toàn bộ ngưỡng **đề xuất** trên không; nếu sửa, muốn đổi mục nào?
3. Sau khi xem số đo tiếng vọng, có đồng ý dùng mức thu micro khoảng **50% lâu dài** không? Mức này ảnh hưởng ứng dụng khác; hiện chưa tự đổi lâu dài.

Buổi GĐ2 dự kiến **18–20 phút**, có giọng thật và cửa sổ thật chứa dữ liệu mẫu. la-lead sẽ trình kết quả đo; duyệt thiết kế không đồng nghĩa sản phẩm đã đạt.

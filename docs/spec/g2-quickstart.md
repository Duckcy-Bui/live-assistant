# Dùng thử Live Assistant — giai đoạn 2

**Thiết kế GĐ1 đã được duyệt (L-17–L-22).** Buổi thử khoảng **18–20 phút**; la-lead xác nhận ứng dụng thật sẵn sàng, người phụ trách chuẩn bị máy và ghi số đo.

L-24 chốt lệnh team chuẩn bị: `python -m server.app --config config/config.toml` (module thật; thêm `--fake` để thử giả). La-po chưa chạy thử launcher này.

**1. Mở trang.** Dùng Firefox tại địa chỉ la-lead cung cấp, mặc định [http://127.0.0.1:8770/](http://127.0.0.1:8770/), chọn hồ sơ **Chung**. Nếu trang không mở hoặc chỉ trả lời giả, báo người phụ trách trước khi nghiệm thu.

**2. Chia sẻ cửa sổ.** Bấm **Chia sẻ cửa sổ**, chọn cửa sổ mẫu team mở sẵn trong hộp thoại GNOME. Đóng nội dung riêng tư và thông báo. Di chuyển con trỏ thật; mũi tên vẽ trong hình không thay cho con trỏ thật.

**3. Nói và gửi.** Cho phép micro, bấm **Bắt đầu**, nói bình thường. Khi bạn ngừng, trang hiện “Đang chờ bạn nói tiếp”. Im lặng đủ **5 giây** thì gửi; nói tiếp trước đó vẫn cùng câu hỏi và đếm lại. Muốn gửi ngay, nói “Lỗi này nói gì, **xong**” hoặc thêm “**hết**” ở cuối câu; cũng có thể bấm **Enter/Space** ở vùng điều khiển trang. Từ gửi ngay không nằm trong câu hỏi. GĐ2 dùng loa: chờ trợ lý nói xong rồi hỏi tiếp, hoặc dùng nút hủy/Esc.

**4. Thử theo lịch.**

| Thời gian | Việc bạn làm |
|---|---|
| Phút 0–2 | Mở trang, cho phép micro, chọn cửa sổ và kiểm tra con trỏ |
| Phút 2–5 | Đọc 30 câu chuẩn bằng giọng thường ngày; chỉ nhận dạng trong máy |
| Phút 5–15 | Hỏi đáp liên tục 10 phút, khoảng 30 lượt; thử chờ 5 giây, nói tiếp và gửi ngay theo hướng dẫn |
| Phút 15–18 | Thử nghe/nhìn, hủy lời, dừng phiên; xem số đo |
| Phút 18–20 | Góp ý hoặc đọc bù câu vấp; giữ mọi lỗi đã đo |

Các nút vẽ trong **hình mẫu** không điều khiển ứng dụng. Dùng nút trên trang **Live Assistant**:

| Bạn muốn | Cách làm |
|---|---|
| Hủy câu đang phát, giữ phiên | **Hủy câu trả lời** hoặc **Esc** |
| Không gửi thêm hình | **Tạm dừng nhìn**; bấm **Tiếp tục nhìn** để bật lại |
| Không nhận lời mới | **Tạm dừng nghe**; bật lại bằng nút/phím tắt vì micro đã dừng |
| Kết thúc cả phiên | **Dừng phiên**: dừng nghe/nhìn/phát và cuộc gọi mới; bật lại bằng nút/phím tắt |

**5. Dữ liệu và tiền.** Giọng được nhận dạng trong máy. Ngay lúc bạn ngừng ngắn, chữ tạm, bối cảnh và hình có thể gửi qua ShopAIKey để soạn câu trả lời; dịch vụ đọc chuẩn bị giọng ở nền. Nói tiếp thì hủy phần cũ, nhưng **tiền đã phát sinh vẫn tính**, kể cả chưa nghe tiếng. Phần soạn nền có trần 20đ/bốn bản mỗi lượt. Không phát trước khi gửi/chốt lượt. Mặc định không lưu hình; dừng không thu hồi dữ liệu đã gửi. Trợ lý chỉ hướng dẫn, bạn tự bấm/gõ.

**6. Xem kết quả.** GĐ2 cần 10 phút không lỗi, câu trả lời có ích **≤6 giây từ lúc chốt lượt**, không tính 5 giây chờ; tiền lệch shop **≤10%**; nhận dạng giọng thật sai **≤10%** trên bộ câu chuẩn. Tiền shop chưa cập nhật thì ghi **chưa đối chiếu**. Báo lỗi cho người phụ trách; thấy nội dung không nên chia sẻ thì bấm **Dừng phiên**.

# Buổi cắm A06 tới — NHÁP, chưa gửi chủ dự án

Dự kiến **40–50 phút**, chưa gồm hỏi đáp trả tiền tùy chọn. Lead hẹn giờ, chuẩn bị máy tính và giữ riêng A06. **Phần bắt buộc 0đ tiền API**; không mở phiên hỏi đáp A3 để đo nhận giọng.

| Bước | Bạn bấm/làm gì | Thời gian dự kiến | Tiền API |
|---|---|---|---|
| 1. Cài app | Cắm A06, mở khóa, bật Gỡ lỗi USB, bấm Cho phép cho máy tính của bạn. Chờ lead cài APK từ main và ghi bản/SHA; không tự gỡ app hoặc xóa dữ liệu/key. | 5–10 phút | 0đ |
| 2. Chuẩn bị | Mở A2 giọng theo lead. Dùng micro A06, cầm cách miệng 20–30 cm và giữ mức thu ban đầu. Lead nối cáp, nạp câu, bật bộ đo nhiệt T6.2b. | 2–3 phút | 0đ |
| 3. Q9: đọc 30 câu | Bấm **5. Đọc 30 câu qua cáp**. Câu hiện, chờ khoảng 1,5 giây rồi đọc; xong im tới câu sau. Vấp/nhận sai vẫn tiếp, không chọn đọc lại. Báo lead khi hết 30 câu. | Khoảng 6–7 phút, nằm trong 30 phút đo nhiệt | 0đ, chỉ nhận giọng |
| 4. Đủ 30 phút nhiệt | Giữ A2 mở và cáp nối. Phút 10/20 có thể đọc thêm nếu bạn muốn; không bắt buộc. Lead tách lượt phụ, chỉ 30 câu đầu là điểm WER chính. | Tới đủ 30 phút từ khi bắt đầu đo, không cộng thêm 30 phút sau bài đọc | 0đ |
| 5. Xem Cài đặt | Sau bài nhiệt: mở Live Assistant → **Cài đặt** → chọn hồ sơ → **Lưu cài đặt**. Xem **Hồ sơ đã lưu**, đóng/mở lại để kiểm. **Về mặc định** cần bấm Lưu cài đặt; không cần xóa key. | 3–5 phút | 0đ |
| 6. Tùy chọn hồ sơ thật | T6.5b đã gộp, APK từ main có sẵn tính năng; cờ mặc định tắt. Chỉ thử sau khi lead cài bản mới và bật cờ. Chọn hồ sơ → Lưu cài đặt; hồ sơ áp dụng từ phiên sau, Chung giữ cách trả lời cũ. Cờ tắt thì chọn hồ sơ chưa đổi trả lời. | Xem/lưu 2–3 phút; hỏi đáp hẹn riêng | Xem/lưu 0đ; hỏi thật cần GO/trần tiền riêng trước khi hỏi |
| 7. Kết thúc | Báo lead, chờ kéo kết quả/dọn cáp rồi mới rút máy. Nếu có phiên tùy chọn, bấm **Dừng phiên**, chờ thu nốt tiền. Tắt Gỡ lỗi USB, bật lại Auto Blocker khi không thử nữa. | Khoảng 2 phút | Không mở yêu cầu mới |

**Ghi âm Q6:** lead xác nhận đúng lượt và trạng thái **Máy tính sẵn sàng ghi âm bài cáp** trước đọc. Chỉ giữ âm 30 câu đầu trên laptop, quyền 0600, không gửi đi; xóa sau phân tích. Nếu chưa phân tích, âm quá 7 ngày được dọn khi máy chủ chạy hoặc ở lần mở kế tiếp nếu PC đã tắt. Lead tắt ghi âm trước lượt phụ; không ghi âm thì vẫn đọc Q9 bình thường.

**Kết quả cần lấy:** Q9 đủ 30 câu/379 từ, sai ≤10%; câu không có chữ vẫn tính. T6.2b báo nhiệt khi đọc/nghỉ xen kẽ có USB, **chưa phải hao pin rút cáp hoặc nghe liên tục**. T6.2c đo rút cáp là bài riêng, không tự bật.

**Lead chuẩn bị:** ghim main/APK/config mới; giữ hint/shared_lock tắt. Đã gộp T6.5a `65217555`, hướng dẫn `8faf9cd4`, T6.2b `2c0ef568`, T6.2c `b8cd6ffc` mặc định tắt và sửa ICU. T6.5b đã gộp main `a80d6cb1` (điều phối `25a3bc5f`), APK từ main có sẵn; cờ mặc định tắt, lead quyết định có bật cho bước 6 hay không. Bản nháp không cấp slot/GO, chưa gửi chủ dự án.

Nguồn: [runbook T6.2b](../docs/spike/t6.2b-a06-runbook.md), [bài cáp](../docs/spike/android-stt-usb-thu.md), [Cài đặt](../docs/spec/android-user-guide.md).

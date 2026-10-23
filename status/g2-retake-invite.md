Mời bạn làm buổi G2 bù, dự kiến 10–15 phút; đây là ước tính, chưa hứa kết quả. Không đọc lại WER. Bắt đầu khi lead báo sẵn sàng.

1. Nếu app đang chạy: bấm **Dừng phiên**, chờ lead kiểm sạch rồi **Ctrl+C** ở terminal đã bật app. Đo click khi máy chủ app đã tắt.
2. Đặt/kiểm micro 50%: `wpctl set-volume @DEFAULT_AUDIO_SOURCE@ 0.5 && wpctl get-volume @DEFAULT_AUDIO_SOURCE@`. Firefox cần dùng đúng micro này.
3. Mở trang đo click bằng lệnh:
   ```sh
   cd ~/work/live-assistant && (timeout 600 python3 -m http.server 8776 --bind 127.0.0.1 --directory bench/calibration >/dev/null 2>&1 &) && firefox http://127.0.0.1:8776/
   ```
4. Bấm **Đo 5 click bằng thiết bị thật** (khoảng 15 giây, chờ tới khi hiện kết quả), cho phép micro; chép JSON để QA lưu `calibration.json`. Nếu `weak_match`, tăng loa một nấc rồi đo lại, giữ micro 50%; nếu vẫn null thì báo lead. Đóng trang đo.
5. Bật app: `cd ~/work/live-assistant && bin/live-assistant`. Chờ Firefox mở, đổi địa chỉ thành `http://127.0.0.1:8770/?do_g2=1`; giữ terminal này mở, chọn hồ sơ **Chung**.
6. Ở terminal khác, mở mẫu: `firefox --new-window file:///home/duckcy/work/live-assistant/tests/fixtures/g2/viewer.html`. Bấm **Chia sẻ cửa sổ**, chọn **CỬA SỔ/Window** đúng viewer, tránh cả màn hình. Mở **Đo đạc → Nguồn**, đọc cho lead dòng loại nguồn, ví dụ **“Cửa sổ (theo mediaSource)”** hoặc **“chưa rõ”**. Nếu trang cảnh báo nguồn chưa rõ thì vẫn tiếp tục, miễn đã chọn đúng cửa sổ viewer. Sau đó bấm **Bắt đầu**, cho phép micro.
7. Hỏi đủ **30 thẻ R1-A..R3-J** theo thứ tự QA hướng dẫn (**đến R1-C làm ngay bước 8 rồi tiếp tục thẻ còn lại**): chọn thẻ, bấm **Xác nhận thẻ TRƯỚC khi nói**, đợi **Đã đánh dấu câu tiếp** rồi hỏi. Không đọc mã thẻ vào micro; chờ trợ lý nói xong. Để gửi ngay: ngừng một nhịp rồi nói rõ **“Xong.”**, sau đó im; nếu chưa thấy gửi thì bấm **Gửi ngay**.
8. Ở **R1-C**, kiểm X→Y→X: X = **Tạm dừng nhìn** là câu thẻ chính; hai câu sau chọn lượt phụ **Con trỏ sang Y** (Y = **Bắt đầu**) và **Con trỏ về lại X**. Mỗi câu xác nhận riêng trước nói, rồi rê con trỏ trở đúng đích trong viewer; không bấm nút mẫu.
9. Nếu tiếng ồn dùng mất nhãn, câu thật thành **UNMARKED**: chọn/xác nhận lại thẻ rồi hỏi lại; QA giữ các lượt cũ.
10. Thêm **2 câu nghĩ kỹ**: chọn lượt phụ **Nghĩ kỹ**, xác nhận rồi nói “Nghĩ kỹ…”; làm tương tự với **Nghĩ kĩ** và “Nghĩ kĩ…”. Hai câu này tách khỏi 30 thẻ.
11. Thử **Tạm dừng/tiếp tục nghe và nhìn**; chọn lượt phụ **Thử Hủy câu trả lời**, xác nhận rồi hỏi một câu và bấm **Hủy/Esc** khi trợ lý nói. Cuối cùng bấm **Dừng phiên**.
12. Bấm **Chép hội thoại (JSON)**, dán nguyên và lưu vào tệp **0600 QA đã tạo sẵn**: `/home/duckcy/work/live-assistant/data/acceptance/g2-retake-20261023-151617/hoi-thoai.json`. Nếu hiện ô chữ chọn sẵn thì Ctrl+C rồi dán; giữ trong máy.
13. Báo lead đã dừng phiên và lưu hội thoại; giữ trang/terminal app mở để QA kiểm cổng sạch; lead sẽ báo khi được tắt máy chủ và chốt tiền.

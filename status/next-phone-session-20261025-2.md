# Buổi cắm A06 tới — bản mới, NHÁP chưa gửi

**Phần bắt buộc khoảng 40–50 phút, 0đ API.** Đo hao pin rút cáp là phần tùy chọn thêm 30–60 phút; không tự cấp quyền dùng máy hoặc GO từ bản này.

1. **Lead chuẩn bị bản cài:** lấy APK mới từ main, ghim commit/SHA và bảng cờ QA. Bản sau M4 đã QA build (`cec0318b`, APK `c38afa87…`); có Cài đặt/chọn hồ sơ, kho nhớ M1, lọc M2, xem/sửa/xóa M3 và tự viết M4. Mã có sẵn không có nghĩa đã bật hoặc đã kiểm trên A06.
2. **Giữ các cờ TẮT:** nối prompt hồ sơ, cờ tổng nhớ và từng hồ sơ, tự quan sát, đo pin và ghi âm đều không tự bật. Cài đè có thể giữ cờ cũ: lead phải kiểm trạng thái thực trước thử; chưa có trả lời owner thì không bật nhớ/tự quan sát/hỏi đáp trả tiền.
3. **Cắm máy:** mở khóa A06, bật Gỡ lỗi USB, bấm Cho phép cho máy tính của bạn; chờ lead cài bản đã ghim. Không gỡ app/xóa dữ liệu hoặc key. Lead giữ riêng A06 và chuẩn bị máy chủ cáp chỉ nhận giọng, không gọi model trả tiền.
4. **Chuẩn bị Q9 + nhiệt T6.2b:** mở A2 giọng; dùng micro A06, nói thường, cách miệng 20–30 cm, giữ cài đặt thu ban đầu. Lead nối cáp và bắt đầu bộ đo nhiệt có USB trong 30 phút; ghi mốc bắt đầu/nghỉ của từng đợt đọc.
5. **Q9 bắt buộc:** bấm **5. Đọc 30 câu qua cáp**. Mỗi câu hiện thì chờ khoảng 1,5 giây rồi đọc, sau đó im chờ câu kế; vấp/nhận sai vẫn tiếp, không chọn đọc lại. Khoảng 6–7 phút, nằm trong 30 phút đo nhiệt, **0đ API**.
6. **Chờ đủ 30 phút nhiệt:** giữ A2 mở và cáp nối. Phút 10/20 có thể đọc thêm nếu muốn; lead tách lượt phụ, chỉ 30 câu đầu tính WER chính (đủ 30 câu/379 từ, mục tiêu ≤10%, câu bị từ chối vẫn tính). Không cộng thêm 30 phút sau bài đọc; bài này không đo hao pin khi rút cáp hoặc nghe liên tục.
7. **Ghi âm nếu đã đồng ý lượt này:** chỉ đọc khi lead xác nhận trạng thái sẵn sàng ghi âm; chỉ giữ âm 30 câu đầu trên laptop, quyền 0600, không gửi ngoài. Tắt ghi âm trước lượt phụ; xóa sau phân tích, hoặc dọn âm quá 7 ngày khi máy chủ chạy/mở lại. Không đồng ý ghi âm vẫn làm Q9 bình thường.
8. **Xem Cài đặt, 3–5 phút:** mở Live Assistant → Cài đặt → chọn hồ sơ → Lưu cài đặt; xem Hồ sơ đã lưu rồi đóng/mở lại kiểm. Về mặc định vẫn cần Lưu cài đặt. Khi cờ nối hồ sơ tắt, thao tác này chỉ lưu lựa chọn, chưa đổi cách trả lời. Không thử tạo/sửa ghi chú khi nhớ chưa được duyệt/bật.

**Tùy chọn — đo hao pin thật khi rút cáp (T6.2c, 0đ API):** chỉ làm khi owner đồng ý thời gian và lead cấp file GO đo riêng, không phải GO trả tiền.
9. Lead chỉ dùng APK đã gộp và QA phần **mốc giờ mỗi mẫu** (`elapsed_ms`, `wall_ms`); bản `c38afa87…` ở trên chưa có phần này. Nếu chưa gộp/build lại thì hoãn phần pin, không dùng số dòng ×60 giây để suy thời lượng. Lead đặt/đọc lại `files/go/pin-nhiet.json` đúng lượt, còn hạn, kiểm phiên đo không phát yêu cầu trả tiền.
10. Bắt đầu phiên đo theo lead, **rút cáp**, dùng điện thoại bình thường **30–60 phút**; nhớ/tự quan sát/hỏi đáp trả tiền vẫn tắt/chặn. Ghi giờ đầu/cuối, mức pin, cách dùng và lần gián đoạn; không cắm sạc trong lúc đo. Bộ ghi chỉ lấy mẫu khi phiên chạy và không cắm nguồn, không tự mở app khác hoặc gọi API.
11. Hết thời gian bấm Dừng phiên, cắm lại theo lead. Lead lấy đúng log của lượt bằng **run-as**, giữ bản sao 0600, rồi chạy **android/tools/pin_nhiet_report.py** trên PC. Báo thời lượng thực, mức hao pin và nhiệt; thiếu mốc/mẫu thì để chưa đủ/null, không tự bù. Tool không tự lấy dữ liệu điện thoại.
12. **Kết thúc:** chờ lead lấy đủ kết quả, gỡ cờ đo riêng rồi mới rút máy. Tắt Gỡ lỗi USB, bật lại Auto Blocker khi không thử; không tự bật tính năng chưa duyệt.

Nguồn: docs/spike/t6.2b-a06-runbook.md; status/apk-main-20261025-2.md; android/tools/PIN-NHIET.md; công cụ/schema giờ 502eeae3 + 725f9d0a/11820f87 (chờ gộp/ghim APK). Lead xác nhận bản cuối trước hẹn; bản cũ giữ nguyên, chưa gửi owner.

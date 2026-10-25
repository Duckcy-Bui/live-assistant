# Báo cáo chiều 25/10 — NHÁP, chưa gửi chủ dự án

**Từ báo cáo trưa tới khoảng 14:56:** team làm trong máy, chưa chạy trả tiền thêm.
- **Main từng lỗi một lần do T5.84:** helper test bị import sai khi kiểm chung. Đây là lỗi quy trình của lead vì đã gộp khi chưa chờ đủ kết quả kiểm; đã hotfix (`930f16a9`). Nay phải chờ đủ **6 bộ kiểm** trước khi gộp.
- **Test chờ theo đồng hồ thật:** đã sửa hết danh sách **21 file brain, lô 1–5**; lô cuối đã gộp `17a7ea40`. Cũng đã sửa hai ca trong `test_runtime` (`dd724e3f`), đang kiểm để gộp. Không đổi thời hạn sản phẩm; không coi đã hết mọi lỗi dưới mọi tải.
- **T5.85:** PC/cáp hiện chờ im **5 giây trước khi chốt câu**; đây khác thời gian model trả lời sau chốt. Đã chuẩn bị thử 3 giây, **chưa áp**, chờ Q12. Android Google vẫn 3,5 giây sau kết quả cuối cộng thời gian bộ nhận dạng tự chốt.
- **Lịch sử Android** đã gộp `59529d0b`: chỉ giữ các đoạn giọng đọc xác nhận xong, không lấy toàn bộ chữ model đã viết làm lời đã nghe. Đây vẫn là lịch sử trong RAM, không phải nhớ qua buổi; còn phải kiểm loa thật.

**Nhớ Android — các cờ vẫn TẮT, chưa tự gửi thêm dữ liệu:**
- **M1 kho ghi chú** đã gộp `5e4c3b75`: tách hồ sơ, 30 ngày/tối đa 20 bản, xem/xóa được khi tắt. Chưa kiểm độ bền và quyền tệp trên A06.
- **M2 lọc bí mật:** đã có bộ lọc và bản bổ sung CCCD/CMND, tài khoản, điện thoại, cụm OTP/mật khẩu tiếng Việt; đã sửa cách xử lý ký tự hiếm **ngoài BMP** (`9cacf0e1`), đang chờ kiểm cuối/gộp. Không hứa nhận ra mọi bí mật; phát hiện thì chặn gửi, không tự gửi bản đã che.
- **M3 xem/sửa/xóa:** mã đã qua review; lỗi hiện “Chưa có ghi chú” trong lúc đang đọc/lỗi đã sửa và PO/QA khép (`20ef23d0`, `3b5f55ba`), chờ gộp. Chưa kiểm màn bảo vệ/recents/kho thật trên A06.
- **M4 tự viết đang làm:** chỉ lưu trên điện thoại sau xác nhận; đủ 20 bản còn hạn thì không lưu mới, không tự xóa bản cũ. Không gọi model/tóm tắt; câu chữ đã chốt `a112039e`.

**SQLite “database is locked”:** đã khép điều tra với kết luận **không tái hiện**, chưa xác định nguyên nhân lần lỗi cũ (`173b98ea`). Đã sửa đóng kết nối đúng cách bằng `closing()` (`3a3d1fb4`), không khẳng định đây là nguyên nhân đã được chứng minh.
**APK cho buổi A06:** đã có bản main SHA `112fec2e…`, hồ sơ ở `status/apk-main-20261025.md`; chưa cài trong đợt này. Bản đó build trước M1 nên chưa có phần nhớ mới; muốn thử nhớ phải để lead ghim APK mới sau khi gộp/kiểm xong.
**Tiền hôm nay vẫn 1.082,96đ / trần team 20.000đ.** Không có lượt trả tiền thêm từ Q8; các kiểm tra sau đó là offline.

**Còn chờ bạn:** Q10 chọn mặc định (đề xuất giữ); Q11 cho đo B2/BCH (ước 300–450đ, trần 2.500đ); Q12 thử PC 3 giây; AM1–AM4 về nhớ Android; hẹn buổi cắm A06 khoảng 40–50 phút, phần bắt buộc 0đ API. Từng lần trả tiền vẫn cần lead cấp GO riêng.
Nguồn: `status/lead-checks.md`, báo cáo trưa, bản gom câu hỏi và báo cáo QA/PO đã ghim. Lead cập nhật các hàng đang chờ gộp trước khi gửi; chưa gửi chủ dự án.

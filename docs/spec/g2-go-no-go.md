# GĐ2: khi nào nên mời chủ dự án nghiệm thu?

Ngày 22/10/2026. **Hiện HOÃN: L-36 đang HOLD mọi API thật, kể cả một request thử.** [Hiện trạng và bằng chứng](g2-readiness.md). **Cổng mời đề xuất để la-lead chốt**, không thay [ngưỡng đã duyệt](acceptance.md#3-giai-đoạn-2-vòng-nói-chuyện-cơ-bản). Chỉ mời khi đủ tự test; phần đo trong buổi vẫn ghi chưa đo.

| Mã | Tự test tối thiểu trước khi mời | Chỉ chốt trong buổi với chủ dự án | Thiếu gì thì hoãn |
|---|---|---|---|
| **G2-01** | Một phiên **≥10 phút/≥30 lượt** trên bản ứng viên, không rớt/treo/mất câu/khởi động lại tay; log phát từng đoạn. Chạy dài với dữ liệu giả chỉ bổ trợ. | Giọng thật, nghe đủ trên thiết bị thực; ≥10 phút/≥30 lượt. | Chỉ có phiên ngắn/bản cũ/phát giả lập chưa rõ mất câu. T4.29 có 22 phiên riêng, không thay mẫu liên tục. |
| **G2-02** | **≥20 lượt thường**, 10 gửi ngay/10 chờ 5 giây; từng lượt tới byte TTS **≤6 giây**, không timeout/mất tiếng. Đủ mốc, sẵn công cụ căn giờ/hiệu chỉnh. Think ghi riêng, không đổi nhãn. | [L-21](acceptance.md#độ-trễ): **playback_start_ms − turn_final_ms + device_roundtrip_ms ≤6 giây từng lượt**; dùng loa/micro thực. Think theo ngưỡng ≤10 giây, ghi model thật. | Còn lượt thường >6 giây; thiếu mốc/công cụ đo. Byte ≤6 chỉ là lọc sơ bộ, chưa bảo đảm nghe thật đạt; thiếu số thiết bị không thay bằng 0. |
| **G2-03** | **≥1 lần chạy sạch sau sửa**, shop_delta >0, lệch tuyệt đối **≤10%**, đủ LLM/TTS/soạn hủy/dự phòng. `shop_usage` trước/sau và sau từng ca, không API của nơi khác; đợi tác vụ nền kết thúc. Không khoản tăng shop bất thường chưa giải thích; giữ đối soát khi đo bản cuối. | Đối soát tiền chính buổi đó; chỉ xác nhận khớp khi có số shop thật. | Chỉ có dự báo như T4.25, thiếu usage, còn khoản chưa xác định, lệch >10% hoặc phí hủy lạ. Ledger dưới trần không đủ; shop vượt trần thì dừng. |
| **G2-04** | Đề xuất **≥18/20 hướng dẫn đúng đầy đủ bằng audio coral**, 5 ca/hồ sơ; **0 bịa chi tiết quan trọng**, thêm **10/10 ca giới hạn**. Giữ lỗi STT trong mẫu; hai think/prelude riêng theo L-33. | WER giọng thật **≤10%** trên ≥30 câu/≥300 từ/≥10 từ-cụm kỹ thuật; hướng dẫn ≥18/20 và giới hạn 10/10 theo đáp án chuẩn. | Dưới 18/20, có bịa quan trọng, thiếu ca/đáp án hoặc loại lượt nghe sai. **14/20 qua hai cột hẹp của T4.36 chưa đủ**, không dùng WER coral thay giọng thật. |
| **G2-05** | Kiểm Firefox nguồn giả: chia sẻ/con trỏ vẽ, Bắt đầu/Dừng phiên/Hủy, chữ hai bên/tiền. Tạm dừng đúng nguồn; Dừng phiên chặn gọi mới. Sẵn danh sách T5.21/cửa sổ mẫu. | Người dùng chọn cửa sổ qua Firefox/portal, đổi nội dung/di con trỏ; kiểm khung nhận có con trỏ thật, nút và tiền trên trang. | Nút lỗi, chưa có cách kiểm nguồn/con trỏ. Con trỏ vẽ không thay con trỏ thật; nếu buổi thử không nhận được con trỏ thì chưa đạt G2-05. |

## Thứ tự ngày mai

1. **Chủ dự án xem log shop 22:20–22:31** của T4.29; dùng log có sẵn, không gọi API thử nguyên nhân.
2. **La-lead xác nhận nguyên nhân L-36**, bản sửa/ngân sách, rồi ghi GO mở API. Chưa xác nhận thì HOLD; không bật Sonnet/Gemini tái hiện phí.
3. **Một lần chạy sạch G2-03**, theo trần và usage từng ca. Lệch >10%/vượt trần/phí lạ thì dừng, đối chiếu và hoãn.
4. **Đo prompt v4 + JPEG 0,9**, rồi hoàn tất các tự test còn thiếu trong bảng. Lead/QA chuẩn bị bản đo riêng: v4 `23e4712` từ worktree la-po, JPEG `0a4d2ac`; **chưa gộp main**. Ghi commit/config/nguồn ảnh-audio, SHA prompt thực nạp; giữ đối soát tiền. Chấm đủ mẫu, không lấy lượt tốt nhất.
5. **La-lead kiểm đủ bằng chứng rồi mời**, dùng [kịch bản GĐ2](g2-owner-session.md). Thiếu bất kỳ cổng tự test nào thì hoãn; sau khi mời vẫn có thể chưa đạt phần đo thật. Chủ dự án mới quyết định nghiệm thu.

Mọi phép đo trả tiền chờ GO theo [L-36](../decisions.md); giới hạn phát triển cả team vẫn 20.000đ/ngày. Đây là điều kiện mời, không cấp quyền API hoặc công bố GĐ2 đạt.

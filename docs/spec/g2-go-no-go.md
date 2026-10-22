# GĐ2: khi nào nên mời chủ dự án nghiệm thu?

Cập nhật T4.57 ngày **23/10/2026**. **Hiện HOÃN:** B mới **16/20 hướng dẫn qua hai cột hẹp**, có N01 mất câu/N02 chậm; còn bài liên tục và ca giới hạn. L-43 đã mở API **theo GO/trần từng lần, key riêng, mỗi lúc một lần chạy**; không còn HOLD tuyệt đối, không tự coi có quyền gọi. [Hiện trạng/bằng chứng](g2-readiness.md). Cổng mời dưới đây để la-lead kiểm, không thay [ngưỡng đã duyệt](acceptance.md#3-giai-đoạn-2-vòng-nói-chuyện-cơ-bản) hoặc quyết định nghiệm thu của chủ dự án.

| Mã | Tự test tối thiểu trước khi mời | Chỉ chốt trong buổi | Thiếu gì thì hoãn |
|---|---|---|---|
| **G2-01** | Một phiên bản cuối **≥10 phút/≥30 lượt**, không rớt/treo/mất câu/khởi động lại tay; log từng đoạn phát. | Giọng thật và nghe đủ trên thiết bị thực, cùng cỡ mẫu. | T4.56 chưa đo; A/B là nhiều phiên ngắn, B mất N01. Soak/fake/bản cũ không thay bài này. |
| **G2-02** | **≥20 thường**, 10 gửi ngay/10 chờ 5 giây, từng lượt tới byte TTS **≤6 giây**, không timeout/mất tiếng; sẵn công cụ căn giờ/click. Think tách riêng. | **L-21:** playback_start_ms − turn_final_ms + device_roundtrip_ms **≤6 giây từng lượt**; think **≤10 giây**, model thật. | B N02 8.031 ms/N01 null; thiếu mốc/hiệu chỉnh hoặc còn mất câu. Byte ≤6 chỉ lọc sơ bộ; thiết bị null không thay 0. |
| **G2-03** | **≥1 lần chạy sạch trên bản cuối**, delta shop >0, lệch tuyệt đối **≤10%**, đủ LLM/TTS/nền/dự phòng; `shop_usage` trước/sau/sau từng ca, đợi drain, không phí lạ chưa giải thích. | Đối soát đúng tiền buổi đó, credit/đồng/UI/ledger/shop; thiếu thì chưa kết luận. | A +8,41% và B +7,64% trong biên nhưng còn unknown lần lượt 19,6991đ/20,1053đ. Phải đối chiếu phần này, không tự trừ để làm đẹp; thiếu usage/không tách nguồn/ngoài biên hoặc shop vượt trần thì hoãn. |
| **G2-04** | Coral **≥18/20 hướng dẫn đúng đầy đủ**, 5 ca/hồ sơ, **0 bịa chi tiết quan trọng**, thêm **10/10 ca giới hạn**. Giữ lỗi STT, think/prelude riêng L-33. | WER thật **≤10%**, ≥30 câu/≥300 từ/≥10 từ-cụm kỹ thuật; hướng dẫn ≥18/20 và giới hạn 10/10 theo đáp án. | **B 16/20 hẹp chưa đủ**: C03 thiếu 3 pass, D01 thiếu kiểm nguồn, D02 đổi đơn vị, N03 sai ưu tiên; N01 loại (b). Không bỏ lỗi STT/mất câu hoặc lấy WER coral thay giọng thật. |
| **G2-05** | Firefox nguồn giả: chia sẻ/con trỏ vẽ, Bắt đầu/Dừng phiên/Hủy, chữ/tiền, tạm đúng nguồn, dừng chặn gọi mới. **T4.58 đã đạt 9/9 trên main B**; kiểm lại nếu bản cuối thay luồng liên quan. | Portal/cửa sổ/đổi hình/con trỏ thật, nút/bảng tiền và bàn phím/Orca. | Nút/nguồn lỗi hoặc không có cách kiểm thật. Con trỏ vẽ không thay con trỏ thật; không nhận được con trỏ thì G2-05 chưa đạt. |

## Thứ tự tiếp theo

1. **Đã xong:** chủ dự án xác nhận key chung AB Slides (L-42), có key riêng (L-43). Giữ raw T4.29 cũ **UNASSESSED**, không tiếp tục quy 6.840đ cho phí huỷ Sonnet. Giữ drain, Sonnet vẫn tắt.
2. **Đã xong:** A/B và chấm B; gộp v4 + gợi ý đổi ảnh + JPEG 0,9 vào main `e36b5af`. Trên 18 cặp thường có trả lời, **13/18 → 15/18**; G05B/N04 think là bổ sung. Không gán riêng prompt/JPEG gây cải thiện hoặc gọi đã đủ ngưỡng.
3. **Đang chuẩn bị:** review/gộp **L-44/T4.51** cho lỗi deadline, kiểm chuẩn hoá/cắt câu **L-45/T4.59** đã gộp. **T4.60 thử Haiku 5.5** theo đúng nhóm giá; probe chỉ sau GO mới, chưa biết khả dụng/độ đúng. Không bật Sonnet hoặc lấy quyết định sửa làm bằng chứng đã đạt.
4. **La-lead chọn/pin bản cuối**, cấp GO và trần cho từng phép đo: kiểm lại nội dung/độ trễ/tiền, **T4.55 mười ca giới hạn**, **T4.56 một phiên ≥10 phút/≥30 lượt**. Giữ snapshot trước/sau/sau từng ca, unknown và mọi lỗi; không chọn lượt đẹp hoặc đổi model giữa phép so. Soak sau sửa Player vẫn cần lần chạy lại riêng.
5. **Đủ tất cả cổng mới mời**, theo [kịch bản G2](g2-owner-session.md). VieNeu → coral → Piper, Haiku hiện tại; L-40 chỉ chặn tự ngủ. Cờ quan sát/nhớ giữ tắt qua buổi G2, mở sẵn sau nghiệm thu theo L-41 rồi chủ dự án chủ động bật; không gộp bài G3 vào G2.

Trần phát triển cả team vẫn **20.000đ/ngày**. Tài liệu này không cấp GO hoặc kết luận G2 đạt; số còn thiếu giữ **chưa đo**. Buổi thật đối soát lại tiền, giữ riêng giọng/model/thiết bị và mọi chuyển dự phòng.

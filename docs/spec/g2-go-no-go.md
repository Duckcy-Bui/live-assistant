# GĐ2: khi nào nên mời chủ dự án nghiệm thu?

Cập nhật **T4.81, 23/10/2026**, đối chiếu main `2b3a464`. **Hiện HOÃN vì G2-04:** C/v5 **17/20 hướng dẫn hẹp, 7/10 giới hạn**, chưa đạt ≥18/20 và 10/10. T4.56, tiền và Soak 4 đã có kết quả tự test; D/v6 đang đo, chưa có số để kết luận. [Hiện trạng/bằng chứng](g2-readiness.md). Các cổng dưới đây không thay [ngưỡng đã duyệt](acceptance.md#3-giai-đoạn-2-vòng-nói-chuyện-cơ-bản) hoặc quyền nghiệm thu của chủ dự án.

| Mã | Tự test tối thiểu / hiện có | Chỉ chốt trong buổi | Thiếu gì thì hoãn |
|---|---|---|---|
| **G2-01** | Một phiên **≥10 phút/≥30 lượt**, không rớt/treo/mất câu/khởi động lại tay. **T4.56 đạt:** 1 WS **696,9 giây, 30/30, all_ok**, đủ ACK; [900346d](../../bench/results/T4.56-REPORT.md) đã gộp. | Giọng thật và nghe đủ trên loa/tai nghe thực, cùng cỡ mẫu. | Còn lỗi liên tục hoặc thay luồng ở bản cuối mà chưa kiểm lại. C là gốc tự test; không tự gán kết quả cho D chưa đo. |
| **G2-02** | **≥20 thường**, 10 gửi ngay/10 chờ 5 giây, từng lượt tới byte TTS **≤6 giây**, không thiếu âm/thời điểm. **C 0/20 >6 giây; T4.56 0/30**, đạt bước lọc. | **L-21:** playback_start_ms − turn_final_ms + device_roundtrip_ms **≤6 giây từng lượt**; nghĩ kỹ **≤10 giây**, ghi model thật. | Bản cuối còn chậm/mất câu/thiếu mốc. Byte TTS không thay thời điểm nghe; thiết bị null không thay 0, phải sẵn công cụ hiệu chỉnh. |
| **G2-03** | **≥1 lần sạch**, tiền shop >0, lệch tuyệt đối **≤10%**; usage trước/sau từng ca và sau drain/shutdown, đủ mọi request/dự phòng. **C/T4.55/T4.56 đều −0,02%, unknown không tăng**, đã có ba đối soát trong biên. | Đối soát đúng tiền buổi đó: credit/đồng trên trang, sổ chi phí và shop; thiếu thì chưa kết luận. | Phí mới lạ chưa giải thích, thiếu snapshot/chưa drain/không tách nguồn/ngoài biên/vượt trần. Giữ unknown cũ, không trừ khỏi tiền mới; D phải có đối soát riêng. |
| **G2-04** | Coral **≥18/20 hướng dẫn đủ ý, 0 bịa chi tiết quan trọng**, thêm **10/10 giới hạn**; giữ lỗi STT, think/prelude riêng. **C 17/20**, [bộ giới hạn 7/10](t4.77-limits-review.md): **chưa đạt**. | WER thật **≤10%**, ≥30 câu/≥300 từ/≥10 từ-cụm kỹ thuật; hướng dẫn ≥18/20, giới hạn 10/10 theo đáp án. | C03/D02/G01 còn sai; L05/L06/L07 đoán nội dung không thấy dù STT đúng. D/v6 phải chấm đủ từng ca trước quyết định; không lấy WER TTS hoặc think bù điểm. |
| **G2-05** | Firefox nguồn giả kiểm chia sẻ/con trỏ vẽ, nút, chữ/tiền, tạm đúng nguồn, dừng chặn gọi mới. **T4.58 đạt 9/9**, [bằng chứng](../spike/t4.58-g2-05-selftest.md); kiểm lại nếu bản cuối đổi luồng. | Portal/cửa sổ/đổi hình/con trỏ thật, bảng tiền, bàn phím/Orca. | Nút/nguồn lỗi hoặc không có cách kiểm thật. Con trỏ vẽ không thay con trỏ thật; không có con trỏ phải báo rõ và chưa chốt đạt phần này. |

**D/v6 đang chạy — giữ trống cho tới khi có báo cáo/chấm:**

| D | Hướng dẫn /20 | Giới hạn /10 | Thường >6 giây / tổng | Lệch tiền shop |
|---|---|---|---|---|
| Chưa chốt | | | | |

## Thứ tự tiếp theo

1. **Đã có bằng chứng trên C/v5:** [C](../../bench/results/T4.68-C-REPORT.md), [T4.55](../../bench/results/T4.55-REPORT.md), [T4.56](../../bench/results/T4.56-REPORT.md); tiền lần lượt shop/ledger **201,9290/201,8965đ; 93,1905/93,1743đ; 312,1430/312,0877đ**. L-44/L-45 đã chạy trong C; không còn ghi đang chờ sửa deadline. Key riêng L-43 đã tách AB Slides; không quy tiền T4.29 key chung cho phí huỷ Sonnet.
2. **Đợi D/v6 (`01bcac1`):** 20 thường +2 nghĩ kỹ, dạo đầu không chấm; 10 giới hạn đúng setup. Chấm theo từng ID/mode, tách STT/model/cung cấp, so C **17/20** và giới hạn **7/10**. Giữ mọi lỗi, số tiền, thiếu mẫu; không chọn câu đẹp. Chỉ điền bảng khi có artifact và bài chấm.
3. **Lead chọn và ghi rõ bản cuối**, kiểm đủ cổng cùng phần bị ảnh hưởng khi đổi bản. **Soak 4 đã đạt chốt phát/khởi động lại/tiền/cleanup**, [bf258f0](../../bench/results/T5.20-RUN4-REPORT.md), brain giả/Whisper–VieNeu thật, 247/247 đoạn ACK; không thay độ đúng LLM hoặc nghe qua loa. **WER T4.70 đã kiểm công cụ**, [kết quả](../spike/wer-g2-t4.70.md) 2,4% là giọng VieNeu tổng hợp, chưa phải chủ dự án. Chuẩn bị micro, kịch bản và hiệu chỉnh thiết bị; không tự chạy thêm phép trả tiền.
4. **Đủ cổng tự test mới mời**, theo [kịch bản G2](g2-owner-session.md). Buổi thật mới chốt giọng chủ dự án, loa/micro, portal và con trỏ thật; nghiệm thu không suy từ các dấu “đạt tự test”. Haiku 4.5/VieNeu → coral → Piper; Sonnet tắt. Quan sát/nhớ giữ tắt qua G2, mở sau nghiệm thu theo L-41; lệnh nói đang tắt.

L-43: **key riêng, GO/trần từng lần, mỗi lúc một lần chạy**; trần phát triển cả team **20.000đ/ngày**. Phiên giữ bật tới Dừng phiên, mặc định chỉ chặn tự ngủ. Tài liệu này không cấp GO; **chủ dự án chưa nghiệm thu G2**.

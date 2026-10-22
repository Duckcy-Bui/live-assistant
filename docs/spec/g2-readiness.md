# GĐ2: đã kiểm được gì, còn cần đo gì?

Cập nhật ngày 22/10/2026, trước T4.29. **Chưa đủ bằng chứng nghiệm thu GĐ2.** Theo [tiêu chí đã duyệt](acceptance.md#3-giai-đoạn-2-vòng-nói-chuyện-cơ-bản); tự test không thay buổi với chủ dự án.

| Mã / ngưỡng | Trạng thái tự test và bằng chứng |
|---|---|
| **G2-01 — ≥10 phút, ≥30 lượt, không lỗi** | Đủ thời lượng/số lượt trong [T4.12 bản cuối](../../bench/results/t4.12-final-analysis.json): 676 giây, 32 lượt, không rớt phiên; 73/73 đoạn được báo đã phát. **Chưa xác nhận nghe đủ trên loa thật**: phản hồi phát đang giả lập. |
| **G2-02 — mỗi lượt ≤6 giây từ lúc chốt** | **Chưa đạt ở phép tự test**: 7/15 lượt Enter vượt 6 giây. Trung vị/mốc 90%: Enter 5,538/7,069 giây; chờ 5 giây 1,143/1,961 giây ([JSON gốc](../../bench/results/t4.12-final-20261022-32.json)). Đây là thời gian tới byte TTS, chưa có hiệu chỉnh thiết bị nên chưa phải số nghe thực tế L-21. Hai lượt nghĩ kỹ trượt STT; chưa đo được Sonnet ≤10 giây. |
| **G2-03 — tiền lệch shop ≤±10%** | **Chưa đạt ở lần đo cũ**: shop 604,383đ, ứng dụng 695,6112đ, lệch +15,09% ([đối soát](../../bench/results/t4.12-final-usage-diff.json)). [T4.25](../../server/brain/T4.25-NOTES.md) tính lại offline còn 655,800652đ, dự báo +8,51%; **chưa phải kết quả đo bản sửa**, cần T4.29. |
| **G2-04 — nghe, hướng dẫn và biết giới hạn đúng** | **Chưa đạt bộ hướng dẫn**: [T4.24](t4.24-prompt-v3-review.md) chấm bộ 20 ca chọn trước được 10/20, dưới 18/20; còn sai tiền/đơn vị và suy chưa dữ liệu thành chưa ai trả lời. Tổng 19/32 qua hai cột chấm hẹp, chưa phải hướng dẫn hoàn toàn đúng. Chưa đo giọng thật: WER ≤10% trên ≥30 câu/≥300 từ, có ≥10 từ/cụm kỹ thuật; chưa chấm đủ 10/10 ca giới hạn quan sát. |
| **G2-05 — chia sẻ, con trỏ và các nút/thông tin phiên** | **Mới kiểm một phần bằng nguồn giả**: [Firefox smoke](../spike/frontend.md#4-bằng-chứng-đã-có-nguồn-giả-không-dùng-màn-hình-thật) có khung hình/con trỏ giả và tạm dừng nghe/nhìn. Còn kiểm trang thật: Bắt đầu/Dừng phiên, Hủy câu trả lời, lời hai bên và tiền phiên. **Chưa xác nhận chia sẻ cửa sổ/con trỏ thật**. |

## Giới hạn cần nhớ

- [T4.16](../../bench/results/t4.16-l29-selftest-20261022-2108.json) là mốc cũ: 8 lượt, không mất câu theo log/phát giả lập. Cấu hình TTS đã thay; không suy bản hiện tại đạt.
- Hiện chỉ dùng giọng chính OpenAI và Piper trong máy, **không Gemini**. Theo [L-32](../decisions.md), Piper dự phòng câu đầu từ 1,8 giây, câu sau 4 giây; có thể đổi giọng giữa các câu. Model trả chữ chậm vẫn có thể làm lượt gửi ngay vượt 6 giây.
- Giọng tổng hợp chưa đại diện giọng chủ dự án. “Nghĩ kỹ” thành “Mỹ thủy”/“Nhi tĩ”; runner còn thiếu ảnh A, có thể lẫn lịch sử các ca. Chờ runner T4.30/audio coral T4.31 trước quyết định sửa prompt.
- Lệnh nói điều khiển đang tắt mặc định; dùng nút/Esc. Gửi ngay bằng “xong”/“hết”/Enter/Space và tiền tố “nghĩ kỹ/kĩ” là luồng riêng. Tự quan sát và nhớ qua buổi cũng đang tắt.

## Chỉ chốt được trong buổi với chủ dự án

Theo [kịch bản GĐ2](g2-owner-session.md): đo ≥10 phút/≥30 lượt giọng thật; chờ 5 giây/nói tiếp/gửi ngay, nghe đủ câu, kiểm tiếng vọng và dừng. Hiệu chỉnh theo [bộ đo loa–micro](../../bench/calibration/README.md), căn đồng hồ; tính **playback_start_ms − turn_final_ms + device_roundtrip_ms**, giữ thêm số từ speech_end_ms. Thiếu hiệu chỉnh ghi chưa đo, không thay bằng 0.

Chủ dự án chia sẻ cửa sổ chứa dữ liệu mẫu, đổi nội dung, di con trỏ và kiểm các nút/thông tin phiên. Khung nhận phải có con trỏ thật; thiếu thì nói rõ. Đo WER theo [lời chuẩn](g2-wer-script.tsv), chấm đủ hướng dẫn/giới hạn; đối soát usage trước/sau trong khoảng không có API của agent khác. Không lưu ảnh màn hình hay âm thanh cá nhân làm bằng chứng.

**Mục chờ cập nhật T4.29:** dẫn kết quả đã commit, bản chạy/cấu hình, lượt >6 giây theo cách chốt, giọng câu đầu, tiền và nội dung mới. Kế hoạch 20 ca thường + 2 nghĩ kỹ chưa phải kết quả. La-po chỉ docs, không API, không tự xác nhận nghiệm thu.

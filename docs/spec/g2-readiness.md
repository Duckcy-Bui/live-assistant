# GĐ2: đã kiểm được gì, còn cần đo gì?

Cập nhật sau T4.29, ngày 22/10/2026. **Chưa đủ bằng chứng nghiệm thu GĐ2; HOLD mọi API thật theo L-36, kể cả một request thử.** Nguồn mới: QA `f28a94e`, máy chủ `0b89d05`; [báo cáo và giới hạn](../../bench/results/T4.29-REPORT.md). Tự test không thay buổi với chủ dự án.

| Mã / ngưỡng theo [acceptance](acceptance.md#3-giai-đoạn-2-vòng-nói-chuyện-cơ-bản) | Trạng thái tự test và bằng chứng |
|---|---|
| **G2-01 — ≥10 phút, ≥30 lượt, không lỗi** | [T4.12 cũ](../../bench/results/t4.12-final-analysis.json): 676 giây/32 lượt, không rớt phiên, 73 đoạn báo đã phát. **Chưa xác nhận loa thật.** [T4.29](../../bench/results/t4.29-analysis.json): 513 giây, 22 phiên riêng/22 ca + 2 lượt dạo đầu, không thay một phiên liên tục 10 phút. Yêu cầu chạy liên tục L-34 còn cần kiểm. |
| **G2-02 — mỗi lượt ≤6 giây từ lúc chốt** | **Chưa đạt:** T4.29 có **1/20 ca thường >6 giây**, D01 Enter **6.918 ms**. Trung vị/mốc 90%: Enter 5.478/5.704 ms, chờ 5 giây 1.923/4.323 ms ([JSON gốc](../../bench/results/t4.29-20261022-22.json)). Đây là tới byte TTS, phát giả lập/thiếu roundtrip, chưa phải nghe thật L-21. Hai think: 10.361/9.810 ms, Haiku thắng sau Sonnet primary; một lượt >10 giây. |
| **G2-03 — tiền lệch shop ≤±10%** | **FAIL:** shop +**6.840,522đ**, ledger +**456,371188đ**, thấp hơn shop **93,33%** ([đối soát](../../bench/results/t4.29-usage-diff.json)). Vượt trần lần chạy 2.000đ. [T4.25 +8,51%](../../server/brain/T4.25-NOTES.md) chỉ là dự báo offline từ lần cũ, không chứng minh bản sửa đạt. Nguyên nhân phí Sonnet chưa xác nhận; API HOLD [L-36](../decisions.md). |
| **G2-04 — nghe, hướng dẫn và biết giới hạn đúng** | **Chưa đạt:** [T4.36](t4.36-g2-04-review.md) chấm **14/20 qua hai cột hẹp**, so [T4.24 cũ 10/20](t4.24-prompt-v3-review.md); dưới 18/20, còn suy 0/sai tiền/đơn vị. Hai think 2/2 nội dung, không cộng mẫu 20; hai dạo đầu không chấm. Chưa đo WER giọng thật ≤10% (≥30 câu/≥300 từ/≥10 từ-cụm kỹ thuật), chưa đủ 10/10 ca giới hạn. |
| **G2-05 — chia sẻ, con trỏ và nút/thông tin phiên** | **Mới kiểm một phần:** [Firefox smoke nguồn giả](../spike/frontend.md#4-bằng-chứng-đã-có-nguồn-giả-không-dùng-màn-hình-thật); ca con trỏ T4.29 là hình vẽ sẵn. Còn kiểm trang thật: chia sẻ cửa sổ/con trỏ, Bắt đầu/Dừng phiên, Hủy câu trả lời, lời hai bên và tiền phiên. |

## Giới hạn cần nhớ

- [T4.16](../../bench/results/t4.16-l29-selftest-20261022-2108.json): 8 lượt không mất câu theo log, cấu hình TTS cũ; không suy bản hiện tại đạt. T4.29 có 49 đoạn ca chấm + 5 đoạn dạo đầu ACK giả lập đầy đủ, chưa chứng minh loa thật.
- Hiện chuỗi OpenAI → Piper, **không Gemini**. L-32 mở Piper câu đầu từ 1,8 giây/câu sau 4 giây; 13/20 ca thường có Piper câu đầu, 7 OpenAI suy từ log. Giọng có thể đổi từng câu; model chậm vẫn vượt 6 giây. L-36 tạm ngừng Sonnet, yêu cầu dùng Haiku cho nghĩ kỹ.
- Coral vẫn nghe sai; WER khoảng 8,1% la-voice báo là **giọng tổng hợp**, không thay giọng chủ dự án. T4.29 đã đúng phiên riêng/A-B L-33, nhưng mô tả A có thể bỏ số cần nhớ. Đề xuất thử thêm **Brief, Canvas, AI Generation** cho Whisper NestWidget **chưa áp dụng**: danh sách tiếng Anh dài từng làm nghe lệch sang tiếng Anh; giữ manifest, đo bằng giọng thật trước quyết định.
- Lệnh nói điều khiển, tự quan sát và nhớ qua buổi đang tắt mặc định; dùng nút/Esc. Nghĩ kỹ và “xong”/“hết” là luồng riêng; HOLD hiện tại vẫn áp dụng.

## Phần cần buổi với chủ dự án

Theo [kịch bản GĐ2](g2-owner-session.md): giọng thật ≥10 phút/≥30 lượt; chờ 5 giây/nói tiếp/gửi ngay, nghe đủ câu, kiểm tiếng vọng và dừng. [Hiệu chỉnh loa–micro](../../bench/calibration/README.md), căn đồng hồ; đo **playback_start_ms − turn_final_ms + device_roundtrip_ms**, giữ thêm số từ speech_end_ms. Thiếu hiệu chỉnh ghi chưa đo, không thay bằng 0.

Chia sẻ cửa sổ dữ liệu mẫu, đổi nội dung và di con trỏ; khung nhận phải có con trỏ thật, thiếu thì nói rõ. Đo WER theo [lời chuẩn](g2-wer-script.tsv), chấm hướng dẫn/giới hạn; đối soát shop trong khoảng không có API của agent khác **chỉ sau khi lead mở lại**. Không lưu ảnh/âm thanh cá nhân làm bằng chứng. Chủ dự án chưa nghiệm thu GĐ2.

# GĐ2: đã kiểm được gì, còn cần đo gì?

Cập nhật **T4.81 phần 2, 23/10/2026**, đối chiếu main `123cc89`. **G2-04 vẫn HOÃN.** Đã có [bài chấm D](t4.80-d-review.md), nguồn **b311a4b**, ứng viên D/v6 `01bcac1`; prompt v6 đã gộp main **32bce39**. Số C/v5 `62fd72e` giữ để so sánh, không thay bằng điểm D. L-43 vẫn yêu cầu **key riêng, GO và trần tiền từng lần, mỗi lúc một lần chạy**.

| Mã / ngưỡng theo [acceptance](acceptance.md#3-giai-đoạn-2-vòng-nói-chuyện-cơ-bản) | Tự test và bằng chứng trên main |
|---|---|
| **G2-01 — ≥10 phút, ≥30 lượt, không lỗi** | **Đạt tự test T4.56:** một phiên/một kết nối WebSocket **696,9 giây, 30/30 lượt, all_ok=true**, không rớt/treo/mất câu theo runner. **80/80 đoạn** ở các lượt chấm và 9/9 dạo đầu có ACK. [Báo cáo](../../bench/results/T4.56-REPORT.md), [JSON](../../bench/results/t4.56-20261023.json), nguồn **900346d** đã gộp. Phát mô phỏng, chưa chứng minh tai người nghe. |
| **G2-02 — từng lượt ≤6 giây từ chốt** | **Đạt bước lọc tới byte TTS:** [C](../../bench/results/T4.68-C-REPORT.md) **0/20 thường >6 giây**, [T4.56](../../bench/results/T4.56-REPORT.md) **0/30**; [D](../../bench/results/T4.80-D-REPORT.md) **0/20 thường và 0/10 giới hạn >6 giây**, không thiếu số đo. C gửi ngay p50/p90 **3.797/4.339 ms**; T4.56 **3.822/4.099 ms**. Chờ 5 giây có soạn sẵn nên byte có thể tới rất sớm sau chốt. Playback giả lập, device_roundtrip=null: **chưa chốt độ trễ nghe L-21**. |
| **G2-03 — tiền lệch shop ≤±10%** | **Ba lần đối soát trong biên, đều −0,02%:** C shop/ledger **201,9290/201,8965đ**; [T4.55](../../bench/results/T4.55-REPORT.md) **93,1905/93,1743đ**; [T4.56](../../bench/results/T4.56-REPORT.md) **312,1430/312,0877đ**. Đã chụp trước/sau từng ca/sau drain và shutdown, không thêm tiền sau ca cuối; unknown không tăng. Không coi tiền LLM ước tính là hoá đơn. Số unknown cũ 58,5447đ vẫn giữ, không trừ vào delta mới. |
| **G2-04 — nghe/hướng dẫn/giới hạn đúng** | **Chưa đạt:** [D/T4.80](t4.80-d-review.md) **18/20 hẹp, 37/40 ý**; C03 vẫn thiếu số test đạt, D02 đổi đơn vị. So [C](t4.68-c-g2-04-review.md) 17/20, ca tăng duy nhất G01 có ảnh lỗi font: **G01 A/B/C/D chỉ là chẩn đoán**; bỏ G01 thì C/D cùng **17/19, 36/39 ý**, không dùng 19 ca thay bộ nghiệm thu. D **7/10 giới hạn**, so [T4.55](t4.77-limits-review.md) 7/10: L06 hết bịa nhưng thiếu cách làm rõ; **L05/L07 còn critical dù STT đúng**. N03 lại sai ưu tiên dù qua điểm hẹp. Think D 2/2 riêng, dạo đầu không chấm. Ngưỡng vẫn **≥18/20, không bịa chi tiết quan trọng, và 10/10 giới hạn**, cùng WER thật ≤10%. |
| **G2-05 — chia sẻ/con trỏ/nút/chữ/tiền** | **Nguồn giả 9/9 đạt:** [T4.58](../spike/t4.58-g2-05-selftest.md), đã gộp **751e150**, trên main B. Firefox dùng ảnh/con trỏ vẽ và tiếng giả, không qua portal thật. Chưa thay xác nhận cửa sổ/con trỏ thật hoặc bàn phím/Orca với người dùng; kiểm lại nếu bản cuối đổi luồng liên quan. |

**Kết quả D đã chấm, chưa phải nghiệm thu:**

| Lần D | Hướng dẫn /20 | Giới hạn /10 | Thường >6 giây / tổng | Lệch tiền shop |
|---|---|---|---|---|
| [D/v6](t4.80-d-review.md) | **18/20 hẹp**; G01 chẩn đoán | **7/10**; L06 cần QA kiểm lại | **0/20** | Hướng dẫn **−0,02%**; giới hạn **−0,03%** |

[D/QA](../../bench/results/T4.80-D-REPORT.md): shop/ledger hướng dẫn **202,7610/202,7220đ**, giới hạn **84,8185/84,7925đ**; tổng **287,5795/287,5145đ (−0,02%)**, unknown không tăng, chốt sau shutdown. Nếu QA tính câu hỏi L06 đủ làm rõ thì giới hạn lên 8/10, vẫn chưa 10/10; D05 có độ nhạy cách chấm ý dữ liệu giả, xem bài chấm. Không làm tròn điểm hẹp thành G2-04 đạt.

## Bằng chứng bổ sung và giới hạn

- **Ảnh mẫu lỗi font mono — T4.82 đang sửa:** general-01, general-05, owner-table-03 và dòng tiếng Việt của code-01/04/05 in sai dấu chồng. A/B/C/D đều dùng các ảnh cũ; ghi chú này giới hạn cách quy lỗi cho model, nhất là **G01 chỉ dùng chẩn đoán**. Sau sửa phải giữ hash ảnh mới và đo lại, không coi điểm cũ là đã chạy với ảnh sửa. C03/D02 không tự được miễn lỗi vì lỗi font ở ảnh khác.
- **T4.78, phóng 1280×720 →1456×819:** trên v5/Haiku 4.5, D02 đọc đúng “mẫu” ở 3/3 ảnh phóng nhưng **“lượt” vẫn thành “lựa chọn”**. [Báo cáo](../../server/brain/T4.78-REPORT.md) chưa chứng minh lợi ích chung; **chưa bật 1456**, mặc định 1280. G01 của thử này cũng dùng ảnh hỏng nên không làm bằng chứng nghiệm thu.
- **Soak 4 đạt các chốt phát/tiền/cleanup của bài thử:** **60 phút, 247/247 đoạn ACK**, gồm 125/125 sau khởi động lại; [báo cáo](../../bench/results/T5.20-RUN4-REPORT.md), **bf258f0** đã gộp. Brain giả, Whisper/VieNeu thật, 0đ; không đo chất lượng LLM, hoá đơn shop hoặc nghe qua loa. Không suy mọi audio đầu vào đều có trả lời hay một tiến trình không rò rỉ suốt 60 phút từ phép thử có restart.
- **Công cụ WER T4.70 đã kiểm:** [báo cáo](../spike/wer-g2-t4.70.md), gộp **95c2882**. VieNeu tổng hợp **2,4% trên 30 câu/379 từ** chỉ kiểm đường dùng file; **micro/giọng chủ dự án chưa đo**. Coral khoảng 8% của bộ khác không thay số giọng thật. Giữ bốn tên gợi ý NestWidget; mở rộng chỉ sau đo thật.
- **Haiku 4.5** cho thường và nghĩ kỹ/kĩ; Sonnet tắt. Haiku 5.5 chưa có bằng chứng khả dụng trên key hiện tại. **VieNeu Ngọc Huyền → coral shop → Piper**, không Gemini; chuyển sang shop là có gửi chữ ra ngoài. C/T4.55/T4.56/D không thấy dự phòng, engine suy từ config/log, chưa có trường winner trực tiếp.
- **L-44/L-45 đã có trong C:** không cắt tổng 12 giây khi đã có chữ, giữ trần xử lý ≤30 giây từ request; chuẩn hoá/chia đoạn TTS đã sửa. Không lấy trần xử lý làm mục tiêu độ trễ. Phiên tới Dừng phiên; chỉ chặn tự ngủ (màn hình vẫn tự khóa). Quan sát/nhớ đã duyệt nhưng tắt qua G2; lệnh nói đang tắt.

## Chỉ chốt trong buổi với chủ dự án

Theo [kịch bản G2](g2-owner-session.md): **giọng thật ≥30 câu/≥300 từ/≥10 từ-cụm kỹ thuật, WER ≤10%**, giữ lỗi và lần đọc lại; dừng máy chủ trước khi nạp công cụ WER vì bộ nhớ GPU không đủ cho hai Whisper cùng VieNeu. Phiên thật ≥10 phút/≥30 lượt phải nghe đủ, không chỉ có ACK.

[Hiệu chỉnh loa–micro](../../bench/calibration/README.md), căn giờ rồi tính **playback_start_ms − turn_final_ms + device_roundtrip_ms**; giữ thêm số từ speech_end_ms. Thiếu hiệu chỉnh là chưa đo, không thay null bằng 0. Thử Firefox/portal chọn cửa sổ fixture, con trỏ thật, đổi hình, cỡ chữ, nút/bảng tiền, bàn phím/Orca và đối soát tiền đúng buổi. Không lưu ảnh/âm thanh cá nhân. Giữ [điều kiện mời](g2-go-no-go.md) ở HOÃN; **chủ dự án cần chọn hướng tiếp theo** trong [các phương án G2-04](g2-04-options.md), như đổi model hoặc OCR. Trang phương án còn mốc A/B; hiện trạng mới dùng số D ở đây. **Chủ dự án chưa nghiệm thu G2**.

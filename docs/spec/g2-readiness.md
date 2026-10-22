# GĐ2: đã kiểm được gì, còn cần đo gì?

Cập nhật **T4.81, 23/10/2026**, đối chiếu main `2b3a464`. **Chưa đủ điều kiện mời nghiệm thu: G2-04 chưa đạt.** Các số dưới đây thuộc ứng viên C/v5 `62fd72e`; v5 đã gộp main `6986c62`. Lần D/v6 đang chạy, chưa có kết luận để thay số C. L-43 vẫn yêu cầu **key riêng, GO và trần tiền từng lần, mỗi lúc một lần chạy**.

| Mã / ngưỡng theo [acceptance](acceptance.md#3-giai-đoạn-2-vòng-nói-chuyện-cơ-bản) | Tự test và bằng chứng trên main |
|---|---|
| **G2-01 — ≥10 phút, ≥30 lượt, không lỗi** | **Đạt tự test T4.56:** một phiên/một kết nối WebSocket **696,9 giây, 30/30 lượt, all_ok=true**, không rớt/treo/mất câu theo runner. **80/80 đoạn** ở các lượt chấm và 9/9 dạo đầu có ACK. [Báo cáo](../../bench/results/T4.56-REPORT.md), [JSON](../../bench/results/t4.56-20261023.json), nguồn **900346d** đã gộp. Phát mô phỏng, chưa chứng minh tai người nghe. |
| **G2-02 — từng lượt ≤6 giây từ chốt** | **Đạt bước lọc tới byte TTS:** [C](../../bench/results/T4.68-C-REPORT.md) **0/20 thường >6 giây**, [T4.56](../../bench/results/T4.56-REPORT.md) **0/30**, không thiếu số đo. C gửi ngay p50/p90 **3.797/4.339 ms**; T4.56 **3.822/4.099 ms**. Chờ 5 giây có soạn sẵn nên byte có thể tới rất sớm sau chốt. Playback giả lập, device_roundtrip=null: **chưa chốt độ trễ nghe L-21**. |
| **G2-03 — tiền lệch shop ≤±10%** | **Ba lần đối soát trong biên, đều −0,02%:** C shop/ledger **201,9290/201,8965đ**; [T4.55](../../bench/results/T4.55-REPORT.md) **93,1905/93,1743đ**; [T4.56](../../bench/results/T4.56-REPORT.md) **312,1430/312,0877đ**. Đã chụp trước/sau từng ca/sau drain và shutdown, không thêm tiền sau ca cuối; unknown không tăng. Không coi tiền LLM ước tính là hoá đơn. Số unknown cũ 58,5447đ vẫn giữ, không trừ vào delta mới. |
| **G2-04 — nghe/hướng dẫn/giới hạn đúng** | **Chưa đạt:** [chấm C](t4.68-c-g2-04-review.md) **17/20 hẹp, 36/40 ý**, còn C03 thiếu số test đạt, D02 đổi đơn vị, G01 nhầm dòng tiền. [Chấm T4.77](t4.77-limits-review.md) **7/10 giới hạn**, L05/L06/L07 mắc lỗi nghiêm trọng dù STT đúng. Hai nghĩ kỹ C đạt riêng 2/2, không cộng vào mẫu thường; dạo đầu không chấm. Ngưỡng vẫn **≥18/20, không bịa chi tiết quan trọng, và 10/10 giới hạn**, cùng WER thật ≤10%. |
| **G2-05 — chia sẻ/con trỏ/nút/chữ/tiền** | **Nguồn giả 9/9 đạt:** [T4.58](../spike/t4.58-g2-05-selftest.md), đã gộp **751e150**, trên main B. Firefox dùng ảnh/con trỏ vẽ và tiếng giả, không qua portal thật. Chưa thay xác nhận cửa sổ/con trỏ thật hoặc bàn phím/Orca với người dùng; kiểm lại nếu bản cuối đổi luồng liên quan. |

**Chờ D/v6 (`01bcac1`):** để trống số cho tới khi có artifact và bài chấm; không dùng số C điền thay hoặc coi đang chạy là đạt.

| Lần D | Hướng dẫn /20 | Giới hạn /10 | Thường >6 giây / tổng | Lệch tiền shop |
|---|---|---|---|---|
| Đang đo, chưa chấm/chốt | | | | |

## Bằng chứng bổ sung và giới hạn

- **Soak 4 đạt các chốt phát/tiền/cleanup của bài thử:** **60 phút, 247/247 đoạn ACK**, gồm 125/125 sau khởi động lại; [báo cáo](../../bench/results/T5.20-RUN4-REPORT.md), **bf258f0** đã gộp. Brain giả, Whisper/VieNeu thật, 0đ; không đo chất lượng LLM, hoá đơn shop hoặc nghe qua loa. Không suy mọi audio đầu vào đều có trả lời hay một tiến trình không rò rỉ suốt 60 phút từ phép thử có restart.
- **Công cụ WER T4.70 đã kiểm:** [báo cáo](../spike/wer-g2-t4.70.md), gộp **95c2882**. VieNeu tổng hợp **2,4% trên 30 câu/379 từ** chỉ kiểm đường dùng file; **micro/giọng chủ dự án chưa đo**. Coral khoảng 8% của bộ khác không thay số giọng thật. Giữ bốn tên gợi ý NestWidget; mở rộng chỉ sau đo thật.
- **Haiku 4.5** cho thường và nghĩ kỹ/kĩ; Sonnet tắt. Haiku 5.5 chưa có bằng chứng khả dụng trên key hiện tại. **VieNeu Ngọc Huyền → coral shop → Piper**, không Gemini; chuyển sang shop là có gửi chữ ra ngoài. C/T4.55/T4.56 không thấy dự phòng, engine suy từ config/log, chưa có trường winner trực tiếp.
- **L-44/L-45 đã có trong C:** không cắt tổng 12 giây khi đã có chữ, giữ trần xử lý ≤30 giây từ request; chuẩn hoá/chia đoạn TTS đã sửa. Không lấy trần xử lý làm mục tiêu độ trễ. Phiên tới Dừng phiên; chỉ chặn tự ngủ (màn hình vẫn tự khóa). Quan sát/nhớ đã duyệt nhưng tắt qua G2; lệnh nói đang tắt.

## Chỉ chốt trong buổi với chủ dự án

Theo [kịch bản G2](g2-owner-session.md): **giọng thật ≥30 câu/≥300 từ/≥10 từ-cụm kỹ thuật, WER ≤10%**, giữ lỗi và lần đọc lại; dừng máy chủ trước khi nạp công cụ WER vì bộ nhớ GPU không đủ cho hai Whisper cùng VieNeu. Phiên thật ≥10 phút/≥30 lượt phải nghe đủ, không chỉ có ACK.

[Hiệu chỉnh loa–micro](../../bench/calibration/README.md), căn giờ rồi tính **playback_start_ms − turn_final_ms + device_roundtrip_ms**; giữ thêm số từ speech_end_ms. Thiếu hiệu chỉnh là chưa đo, không thay null bằng 0. Thử Firefox/portal chọn cửa sổ fixture, con trỏ thật, đổi hình, cỡ chữ, nút/bảng tiền, bàn phím/Orca và đối soát tiền đúng buổi. Không lưu ảnh/âm thanh cá nhân. Xem [điều kiện mời](g2-go-no-go.md); **chủ dự án chưa nghiệm thu G2**.

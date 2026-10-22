# GĐ2: đã kiểm được gì, còn cần đo gì?

Cập nhật T4.57 ngày **23/10/2026**, mốc main `29538af`, sau [A](../../bench/results/T4.29-A-REPORT.md) và [B](../../bench/results/T4.29-B-REPORT.md). **Chưa đủ điều kiện mời nghiệm thu.** B đã gộp main `e36b5af`: prompt v4/gợi ý đổi ảnh/JPEG 0,9; không có nghĩa G2 đạt. L-43 đã mở API có điều kiện: **key riêng, GO/trần tiền cho từng lần, mỗi lúc một lần chạy**; không dùng key cũ hoặc tự gọi lại.

| Mã / ngưỡng theo [acceptance](acceptance.md#3-giai-đoạn-2-vòng-nói-chuyện-cơ-bản) | Tự test và bằng chứng hiện có |
|---|---|
| **G2-01 — ≥10 phút, ≥30 lượt, không lỗi** | **Chưa chứng minh trên bản cuối.** A 453,7 giây, G05A bị cắt; B 519,1 giây/22 phiên riêng, N01 mất toàn câu. Không thay một phiên liên tục. [T4.12 cũ](../../bench/results/t4.12-final-analysis.json) 676 giây/32 lượt thuộc bản cũ. T4.56 sẽ đo lại sau L-44/GO; chưa có kết quả. |
| **G2-02 — mỗi lượt ≤6 giây từ chốt** | **Chưa đạt.** B: 20 thường gồm **18 ≤6 giây, N02 8.031 ms, N01 không audio/timing**. Enter p50/p90 **4.461,5/5.135 ms**, chờ 5 giây **110/5.573 ms** trên 9 lượt có số; không đổi null thành 0. A có 19 thường ≤6 giây nhưng G05B UNRUN/prelude lỗi. Đây là tới byte TTS, ACK giả lập/roundtrip null, chưa đo nghe thật L-21. |
| **G2-03 — tiền lệch shop ≤±10%** | **Hai phép đối soát trong biên, còn unknown:** A shop **192,6405đ**, ledger **208,8393đ**, **+8,41%**; B **216,164đ / 232,6846đ, +7,64%**. A unknown **19,6991đ**, B **20,1053đ**, không coi usage đã xác nhận hoặc tự bỏ đi. Giữ cổng chạy sạch trên bản cuối. [T4.29 cũ](../../bench/results/T4.29-REPORT.md) key chung là **UNASSESSED** theo L-42, không còn kết luận FAIL do phí huỷ Sonnet. [T4.25](../../server/brain/T4.25-NOTES.md) chỉ là dự báo offline. |
| **G2-04 — nghe/hướng dẫn/giới hạn đúng** | **Chưa đạt:** [B/T4.54](t4.54-b-g2-04-review.md) **16/20 hẹp, 35/40 ý giao**; C03/D01/D02 thiếu ý, N01 lỗi cung cấp. [A/T4.49](t4.49-a-g2-04-review.md) **14/19**; 18 cặp thường có trả lời: **13/18 → 15/18**, N05/G01 tốt hơn. G05B 3/3 và N04 think 2/2 chỉ B có, không tính A trượt. N03 vẫn sai ưu tiên dù qua điểm hẹp. Còn WER thật và **10/10 ca giới hạn**, T4.55 chưa đo model. |
| **G2-05 — chia sẻ/con trỏ/nút/chữ/tiền** | **Nguồn giả 9/9 đạt** trên main B `e36b5af`: [T4.58](../spike/t4.58-g2-05-selftest.md), gộp `751e150`; unit 46/46, smoke-ws 99/99, Firefox 16/16, a11y 19/19. Còn portal/con trỏ thật và thao tác bàn phím/Orca với người dùng. Con trỏ vẽ/“phát hiện chuyển động giống con trỏ” không thay xác nhận bằng mắt. |

## Giới hạn và hướng tiếp

- **Haiku 4.5** cho thường/cả “nghĩ kỹ/kĩ”; Sonnet tắt L-36/L-43. **Haiku 5.5/T4.60 đang chuẩn bị thử**, chưa xác nhận khả dụng/độ đúng. Không gán số A/B cho model đó.
- **VieNeu Ngọc Huyền → coral shop → Piper**, không Gemini (L-37). A/B có âm đều suy là VieNeu từ config/log, chưa metadata winner trực tiếp. Shop mở thì chữ đã ra ngoài, kể cả giọng local thắng. [T4.16](../../bench/results/t4.16-l29-selftest-20261022-2108.json) thuộc chuỗi cũ.
- **L-44:** tiếp tục sau chữ đầu tới hết/stream im/trần ≤30 giây từ request, không còn cắt cứng tổng 12 giây khi đang có chữ. T4.51 đang review bản sửa, **A/B chưa đo bản này**. [L-45/T4.59](../spike/textnorm-t4.59.md) chuẩn hoá chữ/cắt câu đã gộp, chưa đo nghe thật sau sửa.
- Coral khoảng 8%/8,1% là giọng tổng hợp, không WER thật. Giữ gợi ý NestWidget bốn tên; thêm Brief/Canvas/AI Generation chỉ đề xuất sau đo giọng thật. Q1–Q8 đã duyệt, nhưng **observe/memory/voice_commands còn tắt qua G2**; quan sát/nhớ mở cờ sau nghiệm thu theo L-41.
- Phiên bật tới Dừng phiên (L-34); chạm trần vẫn bật nhưng không trả lời trả tiền mới. Mặc định chỉ chặn tự ngủ, màn hình vẫn tự khóa (L-40). Soak 60 phút sau sửa Player còn phải chạy lại; A/B không thay soak.

## Chỉ buổi chủ dự án mới đo được

Theo [kịch bản](g2-owner-session.md): giọng thật ≥30 câu/≥300 từ/≥10 từ-cụm kỹ thuật, **WER ≤10%**; phiên ≥10 phút/≥30 lượt, nghe đủ. [Hiệu chỉnh loa–micro](../../bench/calibration/README.md), căn ping rồi tính **playback_start_ms − turn_final_ms + device_roundtrip_ms**, giữ số từ speech_end_ms. Thiếu hiệu chỉnh giữ chưa đo, không thay 0.

Chia sẻ cửa sổ chứa fixture, kiểm cỡ chữ sau thu nhỏ/ảnh mới/con trỏ thật, thao tác dừng/nghe/nhìn/bảng tiền; đối soát shop đúng buổi và GO. Không lưu ảnh/âm thanh cá nhân. [Điều kiện mời](g2-go-no-go.md) chưa đủ; **chủ dự án chưa nghiệm thu G2**.

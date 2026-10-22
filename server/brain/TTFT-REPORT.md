# T2.2 — phân bố TTFT có ảnh, 22/10/2026

Đo tuần tự xen kẽ Sonnet 5.5 / Haiku 4.5 / Gemini 3.1 flash-lite, 8 lượt mỗi model. Ảnh `tests/fixtures/terminal-error.jpg`; yêu cầu đúng một câu ≤20 từ, max_tokens=80; không cache_control, không gọi song song. Mốc thời gian chính xác từng request nằm trong `ttft-distribution-20261022.json`. Đợt bổ sung Haiku 5.5 ở `ttft-haiku55-20261022-maxrate.json`.

| Model | Có text / lượt gọi | Lỗi trước text | p50 mẫu có text (s) | p90 mẫu có text (s) | Max mẫu có text (s) |
|---|---:|---:|---:|---:|---:|
| Sonnet 5.5 | 4/8 | 4 | 6,301 | 8,410 | 8,410 |
| Haiku 4.5 | 8/8 | 0 | 2,805 | 3,357 | 3,357 |
| Gemini 3.1 flash-lite | 4/8 | 4 | 2,788 | 9,363 | 9,363 |
| Haiku 5.5 | 0/1 | 1 (HTTP 503 model_unavailable) | Không có | Không có | Không có |

p50 là median; p90 dùng nearest-rank `ceil(0.9*n)`. n=8 làm p90 trùng max. Số liệu Sonnet/Gemini chỉ là phân bố **có điều kiện có text**, không phải p90 toàn bộ. 8 lỗi của hai model này đều không có text, trả lỗi kết nối trong chế độ socket timeout 30 s; 7 lỗi có đo thời gian lỗi khoảng 30,05 s, lỗi đầu chưa ghi error_elapsed_s nên giữ null. Không có TTFT để điền cho mẫu lỗi, không gán 30 s thành TTFT thật. p90/max TTFT toàn bộ của Sonnet/Gemini chưa xác định; trải nghiệm chờ lỗi khoảng 30 s là dữ liệu riêng phải giữ trong báo cáo.

Haiku 5.5 không có trong nhóm claude_code ở /pricing. Preflight đầu dừng trước gọi model, ghi ở `ttft-haiku55-20261022.json`. Theo yêu cầu lead đã probe một lần với giá tham chiếu bảo thủ 1/5 của claude_code_max (không ép route); upstream trả 503 model_unavailable sau 0,411 s. Dừng 7 mẫu còn lại vì chưa có channel; không coi đây là số đo tốc độ Haiku 5.5. Không thay đổi nhóm key hoặc gọi endpoint khác.

## Ngân sách và giới hạn bằng chứng

Đợt ba model: estimated + reservation = 156,9477đ. Haiku 5.5 giữ reservation 9,425đ do không có usage, không coi lỗi là miễn phí. Tổng = **166,3727đ**, dưới trần 300đ; khoản này gồm dự phòng các lỗi chưa đối soát. Giá lấy /pricing version `a42d372ccf0b5dd13ecf71203521f9d2`, nhóm claude_code (Sonnet/Haiku 4.5) và gemini; snapshot mỗi dòng và hash config nằm trong JSON.

Đây không phải hoá đơn: chỉ chủ dự án đối soát được usage thực thu. Request timeout vẫn có thể bị tính tiền. Không cộng lại chi phí dự phòng như tiền thực thu. Ba lượt T1.3 trước đó 17,668625đ là đợt riêng; tổng hai đợt theo cách estimated + reserved = 184,041325đ.

Một ảnh, một loại câu và một khoảng giờ không đại diện mọi tác vụ hoặc giờ tải. Không đo chất lượng câu trả lời, thời gian câu đầu trọn vẹn, TTS hoặc end-to-end. Bốn timeout liên tiếp của Sonnet và lỗi xen kẽ Gemini có thể liên quan shop/channel; bench này chưa xác định nguyên nhân. Không thể giả định hai request cùng shop có độ trễ độc lập.

## Đề nghị L-11 cho la-lead

1. Lượt thường dùng **Haiku 4.5**, model ổn định nhất trong đợt hiện tại. Chưa chọn Haiku 5.5 vì không khả dụng. Không chọn Gemini làm hedge mặc định lúc này.
2. Nếu duyệt hedge: lượt thường mở thêm một request Haiku 4.5 sau **3,9 s** chưa có text (p90 3,357 + 0,5); winner text đầu được dùng, loser đóng ngay. Tối đa hai attempt, giữ ngân sách cho cả hai, đo riêng số lần hedge và tiền loser. Đây là giả thuyết giảm đuôi, chưa có bằng chứng thắng lợi từ benchmark hedge.
3. Sonnet chỉ khi “nghĩ kỹ”, UI báo “đang nghĩ kỹ”; hedge sang Haiku 4.5 sau **5 s**. Thông báo UI không tính là câu trả lời có ích khi đo GĐ2.
4. Tách timer hedge, deadline chữ đầu từng attempt (đề xuất 8 s) và deadline toàn lượt (12 s), không dùng timeout socket 30 s của bench cho hội thoại.
5. STT sớm là đề xuất opt-in trong thiết kế; đệm text tới final khớp, không nói trước speech_end. Speech_resume/final đổi phải huỷ và giữ chi phí bị bỏ. API đã thống nhất với la-voice ở contract 4674442, chưa triển khai runtime.
6. Log theo model + giờ: attempts, errors/timeouts/rate, TTFT có text + n thiếu, số hedge, winner/loser/cost_status; không nội dung. Dùng số này để lead thay config theo thực tế.

Thiết kế chi tiết, race/cancel/ledger/profile ở `CONTRACT.md`; config nháp `config/brain-policy.toml` để hedge_enabled=false và speculative_stt=false trước duyệt. Chưa tuyên bố đạt GĐ2 ≤6 s hoặc GĐ3.

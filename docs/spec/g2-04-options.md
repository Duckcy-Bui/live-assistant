# G2-04: chọn cách cải thiện độ đúng

**Sáng 23/10/2026 — chưa đạt 18/20.** B mới **16/20 theo bảng chấm**: C03 bỏ số test đạt, D01 bỏ kiểm nguồn trước chia sẻ, D02 đổi “lượt” thành “lựa chọn”. D01 nghe sai; N01 mất câu cần kiểm sửa L-44; N03 còn sai ưu tiên dù qua điểm hẹp. [Chấm B](t4.54-b-g2-04-review.md).

| Phương án | Tiền ước tính mỗi lượt¹ | Rủi ro / tình trạng | Chủ dự án cần làm gì? |
|---|---|---|---|
| **1. Sửa chỉ dẫn trả lời — prompt v5** | **Khoảng 9–10đ**, cùng Haiku 4.5; chỉ dẫn dài hơn có thể tăng tiền chữ | **Chưa đo.** T4.68 đo sau Soak 4 và sửa bộ đo; chưa biết chỉ dẫn mới có giúp đủ 18/20 không. | Chưa cần đổi key/model. Chờ chấm đủ 20 ca, so với B. |
| **2. Haiku 5.5** | **Cùng đơn giá**, nhưng **9–10đ chỉ là mốc A/B Haiku 4.5**; phải đếm lại token³, giá/lượt 5.5 chưa đo² | Một lần thử: **HTTP 503**, chưa có câu trả lời/tốc độ/độ đúng; key mới chưa chắc hết 503. Cần tắt thinking và đo lại³. T4.69 tách key đã chuẩn bị, **chưa gộp/bật**. | **Tạo khóa truy cập (key) nhóm Claude Code Max**, nhờ lead đặt đúng nơi, không gửi vào chat. Giọng shop giữ key hiện tại; đối soát phải cộng cả hai key. |
| **3. Sonnet 5.5 cho lượt thường** | **Khoảng 18–20đ** nếu cùng lượng token/số request như A/B; giá **gấp 2** Haiku ở nhóm `claude_code` | Có thể vượt **≤6 giây/lượt**; chưa đo bộ 20 ca thường, chưa bảo đảm đúng hơn. **Đang tắt L-36/L-43.** | **Duyệt Sonnet cho lượt thường, trần tiền mỗi lượt và đợt thử**; lead mới đo đúng/trễ/tiền. |
| **4. Đọc chữ trong ảnh bằng OCR trong máy** | **OCR: 0đ API**; phần trả lời khoảng **9–10đ** nếu tương đương A/B, cộng tiền chữ OCR thêm chưa đo | Thêm thư viện/công sức và độ trễ chưa biết. Có thể sai dấu/hàng/cột; đúng chữ chưa chắc đúng nghĩa. **Chưa triển khai/đo.** | Duyệt công sức thử OCR, không cần key mới. Chốt chữ nhận dạng nào gửi model trước khi bật; chỉ cài thư viện trong dự án. |

¹ **Mốc ledger A/B:** A **208,8393đ / 22 lượt = 9,49đ**; B **232,6846đ / 24 lượt = 9,70đ**, gồm dạo đầu/lỗi/dự phòng và **19,6991đ / 20,1053đ chưa xác định** (chưa phải phí shop xác nhận). VieNeu 0đ API giọng; giọng shop/thêm chữ/bản soạn sẽ tăng tiền, chưa tính điện/máy. [A](../../bench/results/T4.29-A-REPORT.md), [B](../../bench/results/T4.29-B-REPORT.md).

² Haiku 5.5 nhóm **Claude Code Max** (`claude_code_max`): **1 credit/triệu token đầu vào**, **5 credit/triệu token đầu ra**, bằng đơn giá Haiku 4.5 nhóm Claude Code. Probe `c1c06b4`, `server/brain/T4.60-PROBE.md` (chưa gộp): một request **503**, shop chưa tăng tại snapshot; **18,7403đ chưa xác định** không phải phí đã thu hoặc bằng chứng miễn phí.

³ **Haiku 5.5 — thông tin tài liệu API, CHƯA ĐO trong app (kiểm ngày 23/10):**

- **Thinking:** mặc định tự suy nghĩ (`adaptive`), mức `effort=medium`. Để ưu tiên độ trễ, team phải gửi `thinking: {"type":"disabled"}`; chỉ hợp lệ khi `output_config.effort` là **low/medium/high** (≤high); `xhigh/max` trả lỗi 400. Vẫn phải đo lại độ trễ/độ đúng, không hứa tắt là đạt ≤6 giây. [Anthropic: thinking và effort](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-haiku-5-5#use-effort-to-control-thinking).
- **Ảnh:** Haiku 5.5 thuộc **High-resolution**, tối đa **2.576 px cạnh dài / 4.784 token ảnh**; Haiku 4.5 thuộc **Standard: 1.568 px cạnh dài / 1.568 token ảnh**. Gửi khung lớn hơn có thể giúp đọc chữ nhỏ, nhưng tốn thêm token ảnh; đây là trần, không phải mọi ảnh đều tính 4.784 token. [Anthropic: độ phân giải và tiền ảnh](https://platform.claude.com/docs/en/build-with-claude/vision#resolution-and-token-cost). Tài liệu còn báo số token của cùng nội dung chữ đầu vào tăng khoảng **30%**, nên **cùng đơn giá không có nghĩa cùng tiền/lượt**. Chưa tự tăng khung hay đổi cấu hình; phải đo lại. [Anthropic: chuyển từ Haiku 4.5](https://platform.claude.com/docs/en/models/haiku-5-5/migration-guide#recount-tokens).

**Thứ tự đề xuất:** đo v5 trước, cân nhắc key Claude Code Max song song. Mỗi lần thử cần GO/trần riêng của lead, chỉ một lần trả tiền cùng lúc; cả team **20.000đ/ngày**. Vẫn phải đo **≥18/20, không bịa chi tiết quan trọng**, giọng thật/10 ca giới hạn/trễ/tiền theo [điều kiện G2](g2-go-no-go.md).

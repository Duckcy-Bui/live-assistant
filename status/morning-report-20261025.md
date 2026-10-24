# Nháp báo cáo sáng 25/10 — lead điền phần đêm trước khi gửi

## Đã xong tối 24/10

- **A3 đã chạy được trên A06:** chủ dự án nghe và chấm cả 5 câu ĐẠT (L-62). Có 7 request vì hỏi lại, tốn 28,46đ; tiền khớp shop khoảng 0,003%. Báo cáo đối soát vẫn BLOCKED vì vượt kế hoạch 5 request.
- **Đã kiểm ảnh A4 trên A06: 15/15 ca đạt điều kiện khung ảnh.** Các khung sau vẽ đã thu đều khớp ảnh mẫu 1,0. Đây là kiểm ảnh, chưa phải kết quả hỏi đáp A4.
- **Bài nhận giọng qua cáp đã chạy trên A06:** sai 12,1% (46/379 từ), 29/30 câu có chữ; **chưa đạt mức ≤10% của A4**. W19 bị loại, vẫn tính vào điểm chính; số 9,0% khi bỏ W19 chỉ để tìm lỗi.
- **Đã sửa lỗi kết nối cáp:** mã nhận diện GUID của WebSocket và phần bắt tay đã được sửa, kiểm lại; cần xác nhận trên bản cài cuối khi dùng A06.
- **Đã gộp main `a4a32632`:** có ứng viên A4 `997188a` và review QA/brain; APK tham chiếu `7d288a6d…`. Kiểm trên mã không thay buổi nghiệm thu thật.
- **La-voice và la-frontend đã chuyển sang Codex**, công việc/bàn giao giữ nguyên. A06 đã rút; chưa thao tác điện thoại thêm.

## Việc làm trong đêm — lead điền theo bằng chứng

| Việc | Đã làm/kết quả | Còn thiếu/bằng chứng |
|---|---|---|
| W19 và từ kỹ thuật (branch, heading, PDF, traceback, WebSocket, Word) | ___ | ___ |
| Đo tải GPU khi PC và điện thoại cùng nghe; có bật shared_lock không | ___ | ___ |
| T5.40 — 3 yêu cầu kiểm cache, quỹ 60đ | **23:26 bị chặn `blocked_pricing_changed`: 0 POST/0đ**; giá lúc chạy có SHA khác bảng đã ghim 18 phút trước. Chưa đo được cache. | Lead đã thu hồi GO; brain đang chẩn đoán `/pricing` động và đề xuất ghim đúng tập con giá dùng thật. Chưa chốt cách mới; GO mới nếu có sẽ mang ngày **25/10**. |
| T5.70 — so sánh câu đầu ngắn hơn, quỹ đề nghị 1.500đ | ___ | ___ |
| Tiền đã tiêu trong đêm; ngày tính tiền; unknown/giữ chỗ | ___đ; ngày ___ | ___ |

Mục chưa chạy giữ UNRUN; không điền 0đ hoặc ĐẠT khi thiếu số. Mỗi lần trả tiền vẫn cần GO riêng có trần của lead, trong 20.000đ/ngày cho cả team.

## Cần chủ dự án khi thuận tiện

1. Cắm lại A06, mở khóa và cho phép kết nối để lead chuẩn bị đúng APK/cấu hình; làm buổi **A4: 10 câu hướng dẫn + 5 câu giới hạn**, quỹ tối đa 1.000đ sau khi đủ điều kiện và có GO.
2. Đọc lại đủ **30 câu qua cáp** theo kịch bản đã chốt để đo giọng thật, giữ W19 và các từ kỹ thuật; không bỏ câu khó hoặc đọc lại chỉ vì nhận sai. Số 12,1% hiện có chưa thay lần đo giọng thật này.
3. Trả lời 6 câu trong [nháp câu hỏi](owner-questions-20261025.md): GO A4, đo cache, A/B câu đầu; giữ stt_hint tắt; chỉ xét bật shared_lock sau đo tải; xin phép ghi âm 30 câu, xóa ngay sau phân tích; nếu chưa phân tích thì dọn tệp quá 7 ngày khi máy chủ chạy, hoặc trước mọi việc khác ở lần mở máy chủ kế tiếp nếu PC tắt lâu. Lead cập nhật theo kết quả đêm trước khi hỏi.

Nguồn: L-62; [kết quả A3](a3-result-20261024.md); lead-checks 22:26/22:42/22:55/22:56 và 23:27 (T5.40 đã thu hồi GO, main mở băng `d25fc2d`). Nháp này chưa gửi chủ dự án.

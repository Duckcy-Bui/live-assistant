# Fixture tổng hợp GĐ4 — chỉ dữ liệu giả

Mọi PID, session, mốc, kết quả kiểm và tiền trong thư mục này đều tự tạo. Không phải ngày dùng thật,
không phải câu trả lời Q1–Q5 của chủ dự án, không phải bằng chứng nghiệm thu. `policy-test-only.json`
chỉ đi vào test khi truyền rõ; runner không tự nạp tệp này.

- `health-2026-10-23.jsonl`: một run sạch, 09:00–10:10 giờ +07, heartbeat mỗi phút, dừng phiên/server.
- `trial-2026-10-23.jsonl`: Bắt đầu, Bắt đầu lặp, Nghỉ và xác nhận không cứu tay.
- `turns-2026-10-23.jsonl`: 30 lượt thật giả định đã chốt, có ACK và cost; thêm observe, draft, model fake
  và cost lặp để phát hiện đếm nhầm lượt/tiền.
- `evidence.json`: xác nhận QA **giả lập** đầy đủ, đối soát 300đ/300đ, chỉ thử nhánh đủ bằng chứng.
- `policy-test-only.json`: tham số **giả lập**, không mang sang báo cáo dùng thật.

Không policy: 70 phút, 30 lượt/30 có đáp, restart tay 0 đã xác nhận, app counter 300đ; kết luận
**chưa đủ bằng chứng**, cả Q1–Q5 “chưa chốt”. Khi truyền cả evidence và policy test-only: nhánh có điều
kiện trả “đạt” cho một ngày; `acceptance` vẫn `unassessed`. Ngày 24 không có trial → UNRUN/null.

Các biến thể trong `tests/test_g4_daily.py` tự tạo thêm: khoảng chồng/qua đêm, quên Nghỉ, restart,
mất mạng, reboot/cứu worker, tiền muộn/unknown, nguồn lỗi và note không được xuất. Thời gian hệ điều
hành là giờ máy; fixture dự kiến kiểm trên máy dự án Asia/Bangkok (+07).

Xem lệnh và giới hạn: `bench/T5.67-NOTES.md`. `SHA256SUMS` ghim 5 tệp JSON/JSONL gốc bên trên.

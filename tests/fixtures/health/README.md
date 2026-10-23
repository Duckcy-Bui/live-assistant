# JSONL sức khoẻ giả cho review T5.56 / sửa T5.61

Toàn bộ PID/session/timestamp/commit là dữ liệu tổng hợp; không lấy log buổi G2, không chạy server/GPU/API. `at_ms` là epoch ms; hai thư mục qua đêm dùng múi giờ +07 như máy. Các fixture còn lại dùng giây tương đối ×1000, đủ kiểm số học/state, không phải lịch sử vận hành thật.

- `clean.jsonl`: một phiên bật30s, dừng sạch.
- `crash-restart.jsonl`: cùng cổng, PID101 thiếu stop, PID202 bắt đầu; phiên cũ chỉ có60s được xác nhận tới sự kiện cuối (lower bound), phiên mới60s.
- `eof-unclosed.jsonl`: hết log khi còn một start chưa stop; chỉ xác nhận60s, không thể phân biệt tiến trình còn sống hay bị kill từ log này.
- `reconnect-replaced.jsonl`: reconnect cùng SID đến trước disconnect của socket cũ (`replaced`,4001), rồi socket mới idle; một phiên79s. Reconnect không tự chứng minh lỗi mạng trước đó đã được khôi phục.
- `multi-tabs.jsonl`: SID A bị thay bởi SID B; A vẫn active tới TTL theo L-34. Tổng **session-seconds**61+10=71s lớn hơn63s tường máy chủ. Không dùng tổng này làm số giờ làm việc/uptime.
- `stopped-expiry.jsonl`: phiên đã dừng10s, TTL tới không được cộng thêm một phiên.
- `midnight/`: phiên23/10 23:59→24/10 00:01, stop ghi active_s120s. Toàn phiên120; phân bổ theo ngày phải60+60, không phải50+120=170. Có sự kiện23:59:50 để thấy sai số EOFcut, không có restart.
- `midnight-restart/`: start23/10 23:58 thiếu stop; start mới cùng cổng00:00:10 ngày24. Ngày24 phải có1 unclean restart. Thời điểm chết của PID101 vẫn chưa biết, không tự cộng tới start mới.
- `parallel-ports.jsonl`: server8770 và8775 cùng log, cả hai dừng sạch;0unclean,2phiên,40session-seconds. Không cắt tiến trình8770 chỉ vì có start8775. Bản e2467b5 báo1unclean,3phiên,48s (8sA bị cắt rồi30sA cộng lại).
- `malformed/`: metadata hỏng (PIDlist, số1e309 thànhinf, v/clockbool). Đầu đọc phải loại/báo hỏng, không crash hoặc in tổng inf. Đây là ca chịu lỗi file, không phải đầu ra bình thường của JsonlLog.

`SHA256SUMS` pin12 fileJSONL. Test ở `tests/test_health_report_review.py`. Bản e2467b5:6control PASS,4ca lỗi expectedFailure; không gọi đây là10testđạt. Khi frontend sửa T5.61, QA sẽ bỏ expectedFailure sau review. Để xem assertion đúng còn lỗi mà không sửa file test, xoá cờ `__unittest_expecting_failure__` ở các method test_H* trong tiến trình test rồi chạy suite.

Cập nhật sau T5.61 main89aed84: QA đã bỏ4expectedFailure, giữ nguyên assertion;10/10PASS. Mô tả kết quả sai phía trên là lịch sử của e2467b5, không phải kết luận về main đã sửa.

# Q11 telemetry pha HTTP — review chéo voice

**ĐẠT source/CPU, không blocker mới trong phạm vi review.** Candidate **a517c92c1591aebfcb5483c0bc2d0c80ccaaf36c**, nền **6f88955b2d60b106e5b73abca97d395066945a56**, nhánh review `la-voice-review-http-phases`. Rà toàn diff tám file, không sửa production. Herdr khởi động lại17:55 nhưng chưa có lượt test bị ngắt ở việc này; chỉ chạy suite sau khôi phục.

## Kết luận nguồn

- Adapter `TransportTrace` map đúng năm pha connect_tcp/tls/request_headers/request_body/response_headers và ba trạng thái started/complete/failed. Set `(phase,state)` dùng chung tên hook HTTP/1.1 và HTTP/2, nên **tối đa15event/adapter request**, không nhân đôi theo protocol/hook lặp. Mỗi request tạo adapter mới; không global hook hoặc task/queue mới.
- `info` không được đọc, iterate, repr/str hoặc chuyển tiếp. Bốn trường output duy nhất là hai enum và elapsed_ms/phase_ms số hữu hạn không âm (phase_ms cho phép null); bool, NaN/Infinity, quá24giờ hoặc duration>elapsed bị bỏ. Các lớp adapter→engine→OperationalTrace đều lọc lại schema pha. ID/model/provider là metadata nối do engine dựng, không lấy từ header/body/exception.
- Timing dùng monotonic riêng provider sau đọc key, khác mốc reserve/attempt_start. Callback Exception được adapter nuốt, không hủy HTTP/drain/usage/settlement; lỗi callback vẫn đánh dấu đã thấy để không spam retry. Không đổi timeout/retry/parser/body/key path. Event pha không được yield thành chữ cho người dùng.
- Closure giữ đúng attempt ID/model/source, kể cả hedge thua/delivery đã detach; pump tiếp tục ghi pha đến EOF/usage hoặc hạn drain. Không thay cách quyết toán, giữ unknown khi không có usage.
- DNS vẫn nằm trong connect backend; không bịa DNS_ms. Thiếu hook không đủ kết luận reuse. response_headers.complete là parse header, không phải byte đầu trên wire; request_body.complete không chứng minh shop đã xử lý. Tên hook được rà với httpcore **1.0.9** đang cài, HTTPX **0.28.1**. HTTP/2 ở review chỉ kiểm mapping/biên, chưa mô phỏng toàn stack HTTP/2.

## Reviewer chạy

| Kiểm | Kết quả |
|---|---|
| Toàn brain trên đúng a517c92c, audit offline có sẵn | **830 PASS +3366 subtest PASS /4SKIP,110,16s**, exit0; audit blocked_attempts=[] |
| Năm probe reviewer độc lập | **5 PASS /0,28s**, audit blocked_attempts=[] |
| Off-equivalence hiện có | Test xanh, **13 kịch bản khớp**; helper/baseline/expected không đổi so nền |
| Source readback | Tám file candidate khớp Git/SHA trước đóng evidence; không sửa production |

Bốn SKIP là lịch fake dài69/Q7/Q8/Q11 không bật flag; không cộng thành PASS. Brain chạy CPU thường, CUDAẩn/HFoffline/nohog; load1m thực tại khởi chạy **1,9478**, cuối **1,9927** (12,45 là quan sát trước khi bắt đầu, không phải load lúc suite khởi chạy). Guard pytest chặn key/kho dữ liệu thật và socket, audit thuộc tiến trình pytest, không tuyên bố kế thừa mọi subprocess.

Năm probe dùng fixture: (1) duyệt mọi hook/protocol/state lặp ba lần, chỉ15 tổ hợp và PoisonInfo không thể đọc; (2) clock/schema sai không tiêu hao event hợp lệ, bỏ extra fields; (3) callback OSError vẫn bounded và pha sau tiếp tục; (4) HTTPX/httpcore HTTP/1.1 thật với backend RAM: callback off/on giữ **request bytes và toàn delivery text/usage/done bằng nhau**, chỉ khác10phase; (5) OperationalTrace loại sentinel trong headers/body/key/exception/host/stream/reason/outcome/usage/cost, từ chối pha/số sai. Không TCP/DNS thật.

Probe reviewer lần đầu4PASS/1FAIL vì fixture Haiku5.5 thiếu thinking=disabled trước HTTP. Sửa đúng model_requests giả, không sửa production hoặc nới assert; lần cuối5PASS. Giữ cả hai raw/audit/JUnit, không tính lần lỗi fixture là lỗi telemetry.

Không API/key/GPU/adb/model thật/CPUhog/mainmerge. Chưa đo shop/TCP/TLS/DNS thật, không backfill attempt Q11 cũ, chưa đo overhead ghi log/độ trễ thật; source/CPU xanh không cấp GO hoặc thay nghiệm thu runtime. Chỉ cherry-pick commit report/evidence này, không gộp cả nhánh candidate qua review.

Bundle `http-phase-voice/SHA256.json`: **f83475382028fb886d53141e316d87bb84fcd1d4e13e8ff023ef5072dc46e41a**; 13 file đọc lại khớp. Raw stdout/JUnit gzip mtime0, SHA trước nén và giải nén kiểm byte trong `raw-bytes.json`.

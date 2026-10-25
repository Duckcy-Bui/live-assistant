# Telemetry pha HTTP Q11 — source và CPU

Ứng viên từ main `6f88955b2d60b106e5b73abca97d395066945a56`, nhánh `la-brain-http-phase-telemetry`. Theo lead: chỉ thêm bằng chứng cho no-header, không chạy probe25đ hay lượt Q11 mới.

## Thay đổi

- `transport_trace.py`: adapter bất đồng bộ cho HTTPX/httpcore trace, allowlist tên sự kiện → pha/trạng thái, lấy monotonic; không đụng `info` dù có request/key/exception. Số/enum được kiểm tại adapter, engine và operational log; bounded15event/request; callback Exception không phá request.
- `async_provider.py`: capability và callback tùy chọn; gắn `extensions.trace` vào đúng request. Không monkeypatch resolver/backend, không global hooks, không thay retries/header/read/write/pool/drain, body, key path hoặc cách parse usage.
- `engine.py`: closure theo attempt, đưa `attempt_transport_phase` vào trace cùng ID/model/provider. Không yield sự kiện mới vào luồng chữ, không thêm task/queue chờ trước HTTP. Callback vẫn sống trong pump khi delivery đã tách.
- `runtime.py`: OperationalTrace lưu trường mới; với event pha, lọc về ID + metadata số/enum; không lưu các trường cost/body/exception lẫn vào event mới.
- Contract mô tả DNS gộp trong connect, không đo DNS_ms riêng; header complete là parse header, không packet/byte đầu. Thiếu connect/TLS không tự suy reuse. Direct provider không callback thì không ghi pha.

## Kiểm offline

HTTPX0.28.1/httpcore đang cài, HTTP/1.1 parser/trace thật; thay **network backend** bằng stream RAM, không cổng hay DNS thật. Fixture key chỉ trong RAM. Không chạm ledger/key/data thật; ledger tạm chỉ trong worktree.

10 test mới, gồm:

1. Chuỗi connect→TLS→request headers→body→response headers; không có secret từ `info`.
2. Request thứ hai tái dùng connection thật trong pool giả: không bịa connect/TLS/DNS event.
3. Connect/TLS/write/read lỗi riêng; mã `network_error` cũ giữ, exception nhạy cảm không ra trace (4 subtest).
4. Callback lỗi vẫn giao đủ text/usage/done.
5. MockTransport không có hook: không có pha giả.
6. Chữ đầu hết hạn8s, header về10s: trace ID đúng, không output muộn, usage settle known.
7. Hedge thắng, primary muộn: mỗi attempt có 10event riêng, thời gian kể từ provider riêng, loser vẫn settle.
8. Header không về30s: body complete đã quan sát, header failed, unknown giữ đủ20đ.
9. Poison info không được đọc/repr; event lạ/lặp và NaN/Infinity/bool/negative/số cực lớn bị bỏ.
10. OperationalTrace giữ ID/pha hợp lệ và bỏ nội dung giả được cài vào field ngoài schema.

Focused ban đầu: **37 passed +10 subtests**, 18,49s, audit[]. Sau thêm ca hedge: **10 passed +4 subtests**, 0,86s, audit[]. Không cộng hai lượt thành số test duy nhất. Bộ focused có `test_fallback_off_equivalence`: **13/13 kịch bản cũ khớp**, không sửa expected/baseline để lấy PASS. MockTransport không sinh trace phase nên thứ tự cũ giữ.

Toàn brain: **830 passed, 4 skipped, 3366 subtests**, 116,61s, audit[]. [Evidence JSON](Q11-TRANSPORT-PHASES-EVIDENCE.json) ghim SHA code/log/JUnit và audit. Không CPU hog. Lệnh audit: `CUDA_VISIBLE_DEVICES= PYTHONDONTWRITEBYTECODE=1 <venv-chính>/bin/python -m server.brain.reviews.check_t584c_offline <out-mới> server/brain`.

## Chưa chứng minh

Chưa có TCP/TLS/DNS/HTTP hoặc shop thật; không backfill ba attempt Q11 cũ. Chưa đo overhead ghi log trên latency thật. Không tách thời gian DNS khỏi connect vì hook thư viện không cung cấp; không thêm resolver riêng làm đổi đường mạng. Header byte đầu và server nhận/xử lý body vẫn chưa đo. Các GO cũ đã revoke, không được tái dùng; probe2POST25đ chờ QA/gộp/GO riêng.

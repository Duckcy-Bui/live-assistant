# L-63 — kiểm kế hoạch offline, 25/10/2026

Nền `2fec5871137012f1ca1971ebe9b74627d0d473b6`; không thay mã runner, config sản phẩm hoặc guard. Chỉ thêm hai tài liệu thiết kế, bộ tính phụ lục offline và JSON kết quả.

Tái tạo từ thư mục gốc worktree:

```sh
CUDA_VISIBLE_DEVICES= PYTHONDONTWRITEBYTECODE=1 /home/duckcy/work/live-assistant/.venv/bin/python -m server.brain.reviews.l63_plan_bounds > /tmp/l63-rebuilt.json
cmp server/brain/reviews/L63-PLAN-BOUNDS.json /tmp/l63-rebuilt.json
```

Đã tái tạo byte-identical; SHA256 file JSON: `194cde5697f10df04dcd2b82af4337a3480f521b4ac761003079986ebfc61185`.

12 kiểm bằng Python chuẩn/Decimal đạt: tái tạo byte; digest canonical; đúng bốn payload B→A; L02 đích không ảnh/history chưa biết; tổng cận trên×2; làm tròn932/468; lịch72 gồm20+3+1 mỗi condition;20case duy nhất; prelude đúng C05/L02/L03;6hoán vị có số lần3/3/3/3/4/4; tổng reserve520,29656250–1107,55125000/condition; audit không ghi lần chặn nào.

Helper gắn audit trước khi import runtime/preflight: cấm mở thư mục key hoặc data chính/worktree, cấm connect/bind/DNS/sendto/sendmsg. Chỉ đọc giá/fixture đã commit và tính payload với `_Captured` trước provider. Không tạo BudgetLedger/RuntimeFactory/HTTP client/model/worker; không dùng A06/adb/GPU hoặc slot. Không phải end-to-end72lượt, không phải test hành vi condition/cache/hint mới, không có GET/POST hoặc bằng chứng chạy thật.

**Chưa sẵn GO:** Q7 cần subset/warmup tùy chọn và QA; Q8 cần ba condition/budget3000/binding prefix B/voice hint/metadata và QA. JSON là `DESIGN_ONLY_NOT_EXECUTABLE_NOT_GO`, không phải file để đưa cho CLI hiện hành. Giá dùng ở đây thuộc snapshot run3, không phải giá mới.

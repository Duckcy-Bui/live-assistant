# Cổng tiền theo lần chạy Android — L-60

Nền 5f9ec70. Lead 24/10 10:36/10:40: A3 300đ, A4 có thể 1000đ; cap hợp lệ >0 và ≤5000đ. Không đổi trần ngày 5000/giờ7000 hoặc giá/settle.

## Interface với app (frontend sở hữu)

`RunBudget(runId, capVnd, goRef, expiresAtMillis=null)`; cap là chuỗi thập phân thường tối đa64 ký tự, không exponent. `RunBudget.fromGoJson(text)` trả null khi sai dạng. JSON ≤4096 byte: version=1 (integer), run_id/go_ref `[A-Za-z0-9_.:-]{1,64}`, cap_vnd chuỗi; het_han tuỳ chọn ISO8601 có múi giờ, không nhận null/trường lạ/duplicate. Không đọc file/Intent/key trong brain.

```json
{"version":1,"run_id":"a3-20261024-1","cap_vnd":"300","go_ref":"L-60-a3-1","het_han":"2026-10-24T18:00:00+07:00"}
```

Đây là **ví dụ, chưa cấp GO/run thật**. Lead đặt `files/go/a3-run.json` của app; frontend đọc và kiểm `validAt(now)`, không tự tạo run hay cho intent không tin cậy đổi GO. Không gọi đây là chữ ký mật mã. Khi ghép, truyền vào `TurnBudgetGate(ledger,bucket,speculative=false,runBudget=run)`.

Client luôn dùng `reserveForPost`. Thiếu run → RUN_REQUIRED; quá trần/hết hạn/cap thay đổi cùng run → RUN_BUDGET. Cả hai thành delivery/outcome `budget_denied`, budgetReason `GO` (wire go), NOT_SENT, reserved=false, status/vnd=null: chưa đọc key, chưa HTTP, không row mới. Trần ngày/giờ vẫn budgetReason UNKNOWN như cũ. API `reserve` cũ còn phục vụ admission cục bộ/vector; nó không mở HTTP. Các test client phải cấp run giả rõ ràng, không nới guard production.

## Ledger và SQLite

`reserve(...,runBudget=...)` kiểm tổng amount của mọi row cùng run, mọi phiên/ngày, trong **cùng transaction** với ngày/giờ/bucket/INSERT. RESERVED và UNKNOWN giữ đủ reserve; settle thật chỉ giải phóng phần dư. Tổng không làm tròn, boundary decimal chính xác. Dòng đầu ghim cap; cùng run đổi cap bị từ chối (300.0 bằng300). Không xoá sổ hoặc reset run khi đổi phiên/mở app.

Row thêm runId/runCapVnd (SQLite `run_id`, `run_cap_vnd`). DB vẫn `brain-ledger-v1.db`, schema user_version=2: migration v1 chỉ ALTER ADD hai cột nullable. Dòng cũ giữ nguyên tiền/status, run=null; không đoán ngược cohort. Quota run không thay quota ngày/giờ, không trừ unknown hoặc truncate giá thực nếu shop trả cao hơn cận.

JVM test gồm: parser âm; atomic2thread200+200/cap300; unknown+reopen+đổi phiên; settle một lần/ghim cap; ngày/giờ/qua ngày; hết hạn; client thiếu/full/expired không đọc key/mở HTTP. Toàn brain JVM và assembleDebugAndroidTest: kết quả `RUN-BUDGET-BUILD.json`. AndroidTest thêm2ca: migrationv1→v2 giữ row unknown và quota; race2helper run300 rồi reopen giữ run/cap/unknown. **Mới build, chưa chạy2ca này trên A06 tại mốc commit code.** Kết quả device phải có báo cáo riêng sau lượt lead10:44.

Không sửa phien/UI, manifest, quyền, build.gradle; frontend cần ghép binding và fixture app trước full-suite. Không API/GET/key thật/GPU/adb trong mốc source này.

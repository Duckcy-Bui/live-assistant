# Cấu hình lượt thử trả tiền A3 (L-60)

App chỉ gửi câu hỏi tới ShopAIKey khi có tệp cấu hình GO trong vùng riêng của app. Không có tệp, tệp sai dạng, có trường lạ, trần không hợp lệ hoặc đã hết hạn thì app báo "Chưa có lượt thử được duyệt…" và không gửi gì.

- **Tệp:** `files/go/a3-run.json` trong vùng app `vn.live.assistant`, tối đa 4 KB.
- **Chỉ gồm 5 trường; app đọc bằng chính `RunBudget.fromGoJson` của la-brain:**
  - `version` (số 1, bắt buộc);
  - `run_id`;
  - `cap_vnd` (chuỗi số thập phân thường, không số mũ, > 0 và ≤ 5000);
  - `go_ref`;
  - `het_han` (tuỳ chọn, ISO-8601 có múi giờ).
- `run_id` và `go_ref` khớp `[A-Za-z0-9_.:-]{1,64}`.
- **Không đặt key hay bất kỳ bí mật nào vào tệp này.** App từ chối tệp có trường lạ.

Trần theo `run_id` và hạn dùng do sổ tiền của la-brain giữ, cùng giao dịch với giữ chỗ (`TurnBudgetGate(runBudget)` → `reserveForPost`). Thiếu lượt thử hoặc vượt trần: `budget_denied`, `budgetReason` GO, không gửi. Sổ SQLite v2 có thêm cột `run_id`, `run_cap_vnd`.

## Lead đặt tệp (APK debug, `run-as`)

```bash
ADB=$HOME/Android/Sdk/platform-tools/adb
cat > /tmp/a3-run.json <<'JSON'
{"version":1,"run_id":"a3-smoke-20261024-1","cap_vnd":"300","go_ref":"L-60-a3-1","het_han":"2026-10-24T18:00:00+07:00"}
JSON
$ADB shell run-as vn.live.assistant mkdir -p files/go
$ADB shell run-as vn.live.assistant sh -c 'cat > files/go/a3-run.json' < /tmp/a3-run.json
$ADB shell run-as vn.live.assistant cat files/go/a3-run.json
```

Sau khi có tệp, lượt nói tiếp theo mới dùng cấu hình mới: app đọc lại tệp ở mỗi lượt.

## Gỡ lượt thử

```bash
$ADB shell run-as vn.live.assistant rm -f files/go/a3-run.json
```

Logcat `LA-A3` chỉ ghi `luot_thu run=… go=… tran=…`, hoặc `chua_co_luot_thu`.

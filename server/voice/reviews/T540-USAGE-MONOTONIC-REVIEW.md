# c40092e — ĐẠT source/CPU theo exposure đơn điệu lead00:40

Candidate `c40092ed959bae5ddc309c838d9f6d26e7acd6b2`; thay đổi production ở
`808bc49b`, sau `c1427d8`. Kiểm theo lead00:51, đã bắt đầu khi brain gửi hash.
Nhánh/worktree riêng `la-voice-review-usage-monotonic`. Chỉ report/probe/evidence;
không sửa production, main hoặc source của peer. Không thấy blocker mới trong
phạm vi review này. Hai đường P2 của voice `3df3683` và `1620720c` đã khép.

## Kết quả độc lập

| Kịch bản | Kết quả trên c40092e |
| --- | --- |
| cp lặp/giảm sau a10, shop130→110, b20 | Exposure50→50; reserve c30 bị chặn cap60 |
| a30 estimated→final5 trước b20, rồi cp110 | Exposure50→50; c30 bị chặn |
| a30 estimated→final5 sau b20, rồi cp110 | Exposure50→50 |
| b reserve20→final5 | Exposure50→50 theo policy mới; ledger b vẫn5 final |
| Reserve40 rồi final1 ngay, không poll giữa hai lệnh | Đã ghim40 trước khi trả caller; reserve21 bị chặn |
| Duplicate, local0, reserve vượt cap và underlying daily denial | Không cộng thêm exposure trong các ca kiểm; denied không có hàng SQL |
| Hai arm cùng reserve35 dưới run cap60 | Một được cấp, một bị chặn; final thấp hơn không mở lại admission |
| Pending/unknown, cap đã chạm, dưới baseline | Giữ reserve/lý do dừng; save mẫu trước block; không mở POST mới |
| Finalizer 0/30/120, mẫu giảm trên baseline | Giữ đủ mẫu; final delta10 đối soát với ledger10, max delta30 giữ riêng |

`totals()` chỉ gán exposure bằng `max(previous, các bound hiện tại)`, không có
nhánh ghi giảm trong cửa sổ. Gate kiểm `exposure+upper` trong lock trước SQL;
reserve thành công gọi `totals()` trước trả caller. Settlement tiếp tục ghi
actual/final vào ledger, đồng thời giữ exposure đã ghim. T5.40 report ghi
`admission_exposure_vnd` riêng; finalizer vẫn dùng ledger và mẫu usage cuối để
đối soát. Không lấy exposure làm tiền đã trả.

Chính sách lead00:40 đã thay yêu cầu settlement trả headroom của bản trước:
ca b20→final5 từng đòi nhả15, nay phải nhả0. Reviewer giữ nguyên hai helper
gốc trong `server/voice/reviews/`; helper mới kế thừa 9 ca của `1620720c`, chỉ
override đúng kỳ vọng này và thêm bốn ca. Không dựa vào bản peer copy do brain
chỉnh để kết luận độc lập, không đổi assertion hai ca estimated→final.

Property bổ sung của voice dùng **16 seed ×24 event =384 sự kiện**, seed gốc
251048. Không poll totals giữa reserve và settle. Sau từng sự kiện kiểm exposure
không giảm và không thấp hơn cohort ledger; reserve được cấp phải thỏa cap,
denied không có row. Có reserve→estimated, estimated→final, checkpoint tăng/
giảm/lặp và dưới baseline. Đã đi 100 reserve thành công, 8 denied, 62 final,
214 checkpoint; 5 mẫu dưới baseline được giữ trước block.

## Bằng chứng và lệnh

Từ root review worktree, dùng `/home/duckcy/work/live-assistant/.venv/bin/python`:

- `server/brain/reviews/usage_correction_offline.py`: **176 PASS +2769 subtest,
  54,36s**, exit0, audit `blocked_attempts=[]`.
- `server/voice/reviews/usage_monotonic_voice_probe.py > server/voice/reviews/usage_monotonic_voice_evidence.json`:
  **13/13 PASS, 7,907s**, exit0, audit `blocked_attempts=[]`; gồm 9 ca cũ theo
  policy mới và 4 ca bổ sung, có property384 event. JSON chứa cả mẫu finalizer,
  mẫu dưới baseline, hai route estimated→final, no-poll và số đếm event.
- SHA source, helper nhập từ peer review cũ và evidence ở
  `usage_monotonic_voice_manifest.json`. `git diff --check` sạch.

Kết quả QA `30e0e3960bd28f09d3b939f16d0f7a13f2482df6` đến sau khi voice đã
chạy xong probe và suite riêng; không cộng số test QA vào số voice ở trên.

Audit chặn mở key thật, data/SQLite cây chính, socket connect/bind/DNS/sendto.
Chỉ SQLite tạm/usage giả, không API/key/GPU/model/listener/owner audio/A06,
không build/cài APK, không đọc kho run trả tiền. ĐẠT này là source/CPU trên SHA
đã ghim, không chứng minh billing/runtime hoặc cấp GO mới. Không gộp/push main.

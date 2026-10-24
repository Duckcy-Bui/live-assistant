# Review chéo usage hiệu chỉnh giảm — CHƯA ĐẠT source/CPU

Ứng viên: `f9f831756e5155d5fa828013508c854bf0ca0ae7`, nền
`fe47be7f957ec256ea3f5cea601e09aae7e078eb`. Review theo lead 25/10 00:29,
trên nhánh riêng `la-voice-review-usage`. Không sửa production, main hoặc
artifact run thật; chỉ thêm report/probe/evidence trong `server/voice/reviews/`.

## P2 — Checkpoint mới xoá chi phí sau mốc max_seen dù usage chưa ghi nhận thêm

Vị trí: `server/brain/t570_budget.py:89–94`, kết hợp `totals():56–65`.
`shop_delta` giữ max đúng, nhưng mỗi checkpoint hợp lệ đều thay
`checkpoint_ids` bằng **mọi** request hiện có. Vì vậy `extra` biến mất dù
sample giảm hoặc đứng yên, chưa xác nhận chi phí request mới đã nằm trong
high-water trước đó. Việc chuyển excess thành warning trong ứng viên làm
đường này có thể tiếp tục; nền cũ đã dừng ở excess đầu tiên.

Probe SQLite tạm, mọi request đã settle `final`, không pending/unknown:

| Bước | Ledger tổng | Usage tổng | Max delta | Exposure từ `totals()` |
| --- | ---: | ---: | ---: | ---: |
| Baseline | 0 | 100 | 0 | 0 |
| Request a = 10; checkpoint | 10 | 130 | 30 | 30 |
| Shop hiệu chỉnh giảm; checkpoint | 10 | 110 | 30 | 30 |
| Request b = 20; settle | 30 | chưa chụp thêm | 30 | 50 |
| Checkpoint vẫn 110 | 30 | 110 | 30 | **30** |
| Reserve request c = 30 | 60 gồm reserve | chưa chụp thêm | 30 | **được cấp**, cap 60 |

Đối chứng cùng chuỗi, bỏ checkpoint 110 cuối: reserve c = 30 **bị từ chối**
vì exposure 50 + 30 = 80 > 60. Chỉ thêm GET không đổi giá trị đã trả lại
20đ headroom. Đây là giảm mức giữ quỹ sau quan sát thiếu xác nhận, dù trường
max_seen không giảm và cap đã chạm trước đó vẫn giữ đóng. Billing ghi trễ
có thể làm chi mới chưa xuất hiện ở GET này; probe không đo số tiền thật và
không khẳng định 80đ đã bị tính trên shop.

Cần giữ phần chi mới chưa được chứng minh nằm trong mốc shop, hoặc giữ
anchor/cohort của high-water để checkpoint giảm/đứng yên không tự hấp thụ
request mới. Không chỉ kiểm tính đơn điệu của `shop_delta`. Bổ sung test
**checkpoint sau request mới**, gồm mẫu giảm và mẫu đứng yên; các test hiện có
mới kiểm exposure ngay sau reserve, trước checkpoint kế tiếp. Brain sở hữu
phương án sửa; reviewer không đổi production.

## Những cổng đã kiểm đúng trong phạm vi này

- Settle ≥ baseline lưu đủ 0/30/120, giữ warning; đối soát dùng mẫu cuối,
  không dùng max hoặc mẫu có sai số đẹp nhất. Probe: max delta 30, final 10,
  ledger 10, diff 0. `reconciled=false`, `billing_window_complete=null`.
- Dưới baseline: mẫu 99 được save khi còn `POST_SHUTDOWN_USAGE`, sau đó
  `BLOCKED_ERROR / usage_below_baseline`, không lấy +120.
- Cap đã chạm không mở lại sau correction; pending/unknown lưu mẫu và giữ
  reserve, không hạ số tiền hoặc cấp request mới.
- Đường T5.40 lưu `shop_after` trước xử lý checkpoint; finalizer save từng
  snapshot trước xử lý error. T5.70 lưu mẫu gốc trong `shop_snapshots`; parent
  khôi phục high-water và ghi rõ `restored_high_water`. Chưa thấy mất mẫu hợp
  lệ trên các đường bình thường này. Không coi là chứng minh chịu crash/fsync.

## Bằng chứng CPU

1. Bộ ứng viên qua helper audit của brain:

   `/home/duckcy/work/live-assistant/.venv/bin/python server/brain/reviews/usage_correction_offline.py`

   **172 PASS + 199 subtest, 41,79s**, exit 0; audit `blocked_attempts=[]`.
   Đây là số chạy lại của voice trên đúng SHA, khác thời gian owner đã báo.

2. Probe độc lập:

   `/home/duckcy/work/live-assistant/.venv/bin/python server/voice/reviews/usage_settle_review_probe.py > server/voice/reviews/usage_settle_review_evidence.json`

   **6 ca tái hiện/đối chứng PASS, 0,240s**, audit `blocked_attempts=[]`.
   Ca `test_reproduce_headroom_reopened_by_unconfirmed_checkpoint` assert hành
   vi lỗi để tái hiện; số PASS này **không** biến ứng viên thành ĐẠT.
   Evidence JSON có chuỗi mẫu, exposure 50→30, admission true, snapshot/diff,
   mẫu dưới baseline cùng kết quả audit. Metadata SHA ở
   `usage_settle_review_manifest.json`.

Audit chặn mở key thật, data/SQLite cây chính, socket connect/bind/DNS/sendto.
Chỉ fake usage và SQLite tạm, không HTTP/API thật, GPU/model, listener, audio
owner, A06, build/cài APK hoặc gọi key. Không đọc lại kho dữ liệu run trả tiền.
GO cũ không được khôi phục bởi review này.

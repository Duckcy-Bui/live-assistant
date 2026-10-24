# Kiểm lại c1427d8 — case cũ khép, còn P2 với estimated→final

Theo lead 25/10 00:38. Candidate
`c1427d8224807239e5b48362d0acae960dca49d9`, con `f9f8317`.
Nhánh/worktree reviewer `la-voice-review-usage-fix`; kế thừa report/probe
`3df3683189a731d95b88e79e68afb77ed5e6d1dd` bằng commit report-only `280b88ac`.
Không sửa production hoặc main. **CHƯA ĐẠT source/CPU** trong phạm vi ngân sách
hỗ trợ chuyển `estimated→final`; chưa xác nhận runner live tự đi đường này.

## P2 còn lại — floor không bao phủ high-water khi ledger cũ được chốt thấp hơn

Vị trí: `server/brain/t570_budget.py:65–68,97–101,168–173`; transition hợp lệ
ở `server/brain/ledger.py:101–114`.

`shop_excess_vnd` chỉ tăng khi shop trừ **ledger ở lúc checkpoint** còn dương.
Nếu ledger đã khớp shop khi lấy high-water, excess là 0. Một hàng `estimated`
chuyển `final` thấp hơn làm ledger giảm sau mốc đó; phần high-water nay không
còn được ledger bao phủ chưa trở thành excess. `totals()` vẫn giữ high-water
cộng request mới cho đến khi checkpoint thay cohort, rồi mất phần `extra` đó.

| Bước | Ledger | Max delta | Excess | Exposure |
| --- | ---: | ---: | ---: | ---: |
| Baseline usage 100 | 0 | 0 | 0 | 0 |
| Reserve a30, settle a30 `estimated`; cp130 | 30 | 30 | 0 | 30 |
| Settle a5 `final` | 5 | 30 | 0 | 30 |
| Reserve b20, settle b20 `final` | 25 | 30 | 0 | **50** |
| cp110 | 25 | 30 | 0 | **30** |
| Reserve c30, cap60 | 55 gồm reserve | 30 | 0 | **được cấp** |

Đảo thứ tự cho a chuyển final **sau** khi b20 settle cũng làm checkpoint
50→30. Probe có hai assertion bất biến `after == before` đỏ; một ca ghi cả
`admitted=true`. Chính checkpoint giảm exposure; settlement diễn ra trước đó
và exposure vẫn là 50. Không có unknown/pending trước checkpoint hoặc trạng
thái dừng được xoá. Cùng điểm hấp thụ cohort của P2 cũ, với điều kiện ledger
thay đổi sau mẫu high-water mà floor mới chưa giữ được.

Cần bảo toàn phần high-water chưa được ledger hiện tại bao phủ qua transition
estimated→final, hoặc có contract thực thi chặn đường này trước admission mới.
Không thể suy request b đã được hấp thụ chỉ từ aggregate. Không yêu cầu cấm
settlement thật giảm reserve; ca request mới b20→final5 đã kiểm đúng ở dưới.

Đây là kiểm interface ngân sách/ledger thật bằng SQLite tạm. Engine hiện đang
settle chi phí có usage bằng `estimated`; review **không** khẳng định có một
callback tự động đổi estimated→final trong run T5.40 hiện tại. Nếu lead giới
hạn acceptance chỉ ở runner không có transition này, phải ghi rõ giới hạn;
không gọi là ngân sách tổng quát đã hết đường nới quỹ. Không đo actual billing
và không khẳng định shop thực tế đã tính 80đ.

## Các ca đã khép

- Chạy đúng 6 probe gốc từ `3df3683`: 5 PASS, 1 FAIL dự kiến vì assertion cũ
  đòi **hành vi lỗi** `(50,30,true)`; giá trị thực là `(50,50,false)`.
  Bản kiểm lại giữ sáu kịch bản, đổi riêng assertion đó sang yêu cầu đúng:
  cả sáu PASS. Không biến một failure cũ thành lỗi mới của ứng viên.
- Chuỗi cp110/110/115/120/130/110 sau b20 giữ exposure50, c30 bị chặn.
- b reserve20→settle final5: exposure50→35, đúng chênh 15; các cp sau không
  hạ35, c26 bị chặn. Settlement riêng request mới không giải phóng excess20.
- Cap đã chạm vẫn đóng; unknown giữ nguyên tiền; mẫu dưới baseline được save
  trước BLOCKED; đối soát dùng mẫu cuối, không dùng max; 0/30/120 không đổi.

## Test/evidence

Chạy từ review worktree, Python `/home/duckcy/work/live-assistant/.venv/bin/python`:

- `server/brain/reviews/usage_correction_offline.py`: **174 PASS +209 subtest,
  26,65s**, exit0, audit `blocked_attempts=[]`.
- `server/voice/reviews/usage_settle_fix_review_probe.py > server/voice/reviews/usage_settle_fix_review_evidence.json`:
  **9 ca: 7 PASS / 2 FAIL, 0,370s**, exit1, audit `blocked_attempts=[]`.
  Hai FAIL là các assert yêu cầu đúng cho estimated→final trước/sau request
  mới. JSON ghi candidate, samples, exposure, admission và số test.
- SHA source/probe/evidence cùng kết quả chạy ở
  `usage_settle_fix_review_manifest.json`. Script nhập helper probe cũ để dùng
  cùng audit và năm ca đối chứng, chỉ override ca P2 cũ sang assertion đã sửa.

Audit chặn mở key thật, data/SQLite cây chính, connect/bind/DNS/sendto.
Không API/key/GPU/model/listener/owner audio/A06/APK; không chỉnh config,
không đọc kho run thật, không tự gộp/push hoặc dùng lại GO.

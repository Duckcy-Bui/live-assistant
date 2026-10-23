# Review ledger/TTS metadata và reader drain

Theo lead 22:17/22:29 ngày 23/10/2026. Producer ghim
`4fa46d0cd4b50dae5553300929acc0fb92e988e7`, từ main `9a96704`;
review ở checkout detached `.scratch/tts`, không merge code peer vào nhánh QA.

**ĐẠT phạm vi source/CPU của producer và bản sửa reader.** Không có blocker mới
tìm được. Chưa chứng minh vận hành app thật, không sửa dữ liệu G2 vừa chốt.

## Producer 4fa46d0

- TurnBudgetGate giữ `{sid}:{turn}:{utt}` ở primary/TTS/hedge sau promote và
  hedge từng hoãn. `bucket_cap=None` bỏ đúng kiểm trần nền, vẫn qua trần ngày,
  quota, duplicate và quy tắc request chưa gửi.
- Bảng phụ `unlimited_bucket_requests` được ghi cùng transaction với request
  sau promote; subtotal nền loại đúng các ID này, không cộng ngược khoản final
  chỉ vì nay có metadata bucket. Schema requests giữ sáu cột; row cũ không bị
  đoán SID hoặc đổi cách tính. Không khởi tạo ledger sản phẩm trong review.
- CostTracker xuất `tts_requests` ở last và từng rows: ID, engine, tiền và trạng
  thái không nullable. Chưa có voice.cost thì engine unknown; row từ chối reserve
  không được bịa ra. Event muộn/duplicate giữ ID/turn gốc, tiền/trạng thái lấy
  ledger. Ngoại lệ event legacy final 0đ không có reserve vẫn giữ như trước.
- Không cộng array thêm vào tổng. Event khai 999đ nhưng ledger unknown 10đ vẫn
  xuất 10đ; không đổi estimated/unknown thành final từ nội dung event.

QA chạy metadata/zero/deferred/cost/observe-budget/memory-budget:
**54 pass +7 subtest, 3,88s**. Đây là bộ QA đã chạy, không nhận số 76 test của
owner thành số mình kiểm. Không chạy lại toàn bộ server/app/voice.

## Bản sửa reader (c)

`bench/drain_check.py` bind `(request_id, session_id, 'tts')` từ
`cost.last.tts_requests`, tương tự nhánh `llm_attempts`. Reader kiểm array/dict,
ID hợp lệ, engine chuỗi không rỗng, VND số hữu hạn không âm và bốn trạng thái.
Không nullable; trường phụ được bỏ qua, không chép text vào kết quả.

Chỉ thêm bằng chứng danh tính/kind. Tổng tiền, pending/reserved/unknown vẫn từ
ledger. ID trùng SID/kind trái nhau, thiếu row ledger hoặc schema sai đều chặn;
không tự coi mọi row 0đ là TTS, không bỏ UNASSIGNED. Trường absent/array rỗng ở
log cũ không gán được kind nên dòng còn thiếu vẫn BLOCKED như trước.

Test viết trước reader: 14 test RED có 20 assertion/subcase fail trên bản cũ.
Khi kiểm GREEN phát hiện một fixture LLM của QA thiếu output_tokens; bổ sung
fixture đúng schema, không hạ yêu cầu trace. Thêm test nonnullable và fixture
producer thật, thành **16 test mới**. Bộ reader mới + drain cũ + hậu kiểm:
**93 test pass, 1,378s**.

Các ca gồm local final 0đ/NULL bucket, bucket có SID nhưng thiếu kind, TTS trả
tiền, unknown không bị xóa, reserved vẫn chặn, cost muộn/lặp dedup, LLM/TTS cùng
ID, SID xung đột, thiếu ledger, schema sai và không xuất text trường phụ.

## Ghép producer → reader bằng dữ liệu giả

Fixture [tts-producer-4fa46d0.json](../tests/fixtures/drain-check/tts-producer-4fa46d0.json)
do chính BudgetLedger/TurnBudgetGate/TrackedGate/CostTracker ở pin producer sinh:
SQLite/clock/voice.cost đều giả, không HTTP hay audio. Có hai ID local/shop,
snapshot reserved sớm và hai bản cost muộn trùng nhau. Reader cho hai request
kind=tts, ledger 10đ/unknown 10đ, không cộng đôi. Fixture ghim revision và SHA
ledger.py/cost_tracker.py; hoàn toàn không chứa hội thoại/log buổi thật.

Probe ghép class 4fa46d0 Ledger/TurnBudgetGate với ArmLedger 6558e86 (importlib,
không merge): draft estimated39 + hedge sau promote50 + draft nền1 = 90đ;
bucket cả ba được giữ, subtotal nền40, hedge ở bảng unlimited. Không đại diện
bản cây đã merge. Lần probe đầu đánh unknown vào draft làm harness chủ động
chặn tiếp như thiết kế; đã đổi fixture sang estimated để kiểm riêng metadata,
không coi lần assertion đó là lỗi sản phẩm.

## Giới hạn và bàn giao

Mọi kiểm bằng `CUDA_VISIBLE_DEVICES=`/OFFLINE_GUARD/audit chặn connect/bind/sendto/
subprocess. Chỉ SQLite/pipe/tệp giả trong vùng QA, không API/GET/key thật, GPU,
worker, app, cổng, Firefox hoặc adb. Không backfill, sửa cohort hoặc chạy reader
mới trên dữ liệu G2 cũ để đổi kết luận; buổi đó đã đối soát tay theo L-55.

Test WIP ban đầu là commit `d0c8930609f4d15a5dc517018a64b425a0619369`, cố ý RED.
Khi gộp cần lấy cùng commit sửa reader/fixture/báo cáo này, không gộp riêng WIP.
Lead gộp producer và reader rồi kiểm lại bản ghép; không pick các nhánh WIP khác.

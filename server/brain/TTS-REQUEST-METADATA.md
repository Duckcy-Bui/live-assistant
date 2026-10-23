# Bucket và request TTS — lead 23/10 22:17

Nhánh riêng từ main `9a96704`, không chứa runner T5.70. Không sửa ledger thật
hoặc artifact G2. `TurnBudgetGate` luôn ghi bucket `{sid}:{turn}:{utt}`, cả sau
promote, hedge hoãn và request 0đ. `bucket_cap=None` chỉ bỏ kiểm trần nền; trần
ngày, quota nhóm, duplicate và L-47 không đổi. Bảng phụ mới
`unlimited_bucket_requests(id)` đánh dấu những row chỉ mang metadata bucket;
không cộng chúng ngược vào subtotal nền. Tạo bảng bằng IF NOT EXISTS, schema
requests 6 cột không đổi; hàng cũ vẫn kiểm như trước. Không backfill SID đoán.

`cost.last.tts_requests` và `cost.rows[].tts_requests` là array snapshot, mỗi
phần tử đúng `{request_id, engine, vnd, cost_status}`. Không field nullable:
request_id string; engine string hoặc "unknown" khi chưa có voice.cost;
vnd number >=0 từ ledger; cost_status reserved|estimated|final|unknown.
Event 0đ final không reserve vẫn hiện như trước. ID reserve bị từ chối không
hiện. Event muộn/duplicate upsert ID cũ, không tăng tổng. Trường absent trong
log cũ là chưa có chứng cứ, không được suy không có TTS. Không cộng tiền array
lần nữa. Contract chi tiết ở brain.md mục 9; reader QA dùng để bind kind=tts.

CPU: **76 passed + 13 subtests, 5,87 s**:
`test_tts_request_metadata test_zero_budget test_deferred_hedge test_cost_tracker
 test_session test_observe_budget test_memory_budget` (server/brain, pytest,
CUDA_VISIBLE_DEVICES=, -p no:cacheprovider). Chỉ SQLite/voice/provider fixture.
Bốn test mới ghim admission/tiền tương đương trước-sau promote; metadata hedge
hoãn; hàng ledger cũ; TTS 0đ/unknown/event muộn/duplicate/refusal. Hai test cũ
chỉ đổi kỳ vọng bucket từ null thành tên lượt; admission giữ nguyên.

Lưu ý ghép T5.70: ArmLedger.reserve_hedge trong ứng viên có **kwargs nhưng
chưa forward bucket; cần cập nhật khi ghép để cùng giữ metadata. Chưa gộp main,
không API/GPU/key/cổng. Không coi CPU PASS là bằng chứng G2.

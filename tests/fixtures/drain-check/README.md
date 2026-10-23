# Fixture T5.89

Tất cả request/SID/clock/tiền tự tạo, không có dữ liệu người dùng, không DB nhị phân.
`ledger-rows.json` là seed cho SQLite tạm; `trace.jsonl` có header/pool/idle/drain, unknown thiếu usage,
late usage recovered-known, reserved cũ và phiên khác. `turns.jsonl` gán ID NULL LLM, `cohort.json`
gán TTS đã xác minh giả. Mốc usage-before100000ms; giờ kiểm250000ms, năm1970 chỉ phục vụ test.
SHA256SUMS ghim bốn nguồn; test tạo các biến thể âm trong RAM, không chmod/sửa file nguồn.

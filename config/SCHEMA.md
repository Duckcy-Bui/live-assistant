# Config chung v1 (L-24)

`server.brain.config.load_config(path) -> AppConfig`. Loader dùng tomllib, không đọc key, không gọi API, không nạp model. Lỗi ConfigError chỉ nêu trường, không echo giá trị. `cfg.as_dict()` trả dict cho `VoiceConfig.from_toml`; `cfg.policy` và `cfg.session_policy` là dataclass đã kiểm tra.

| Mục | Sở hữu | Quy tắc |
|---|---|---|
| version | brain | 1 |
| app | frontend | host đúng127.0.0.1, port1..65535, mặc định8770; các khoá transport khác do app kiểm tra |
| brain | brain | key_path đúng~/.config/shopaikey/key, profiles_dir tương đối repo; log_text/save_frames=false |
| brain.policy | brain | Policy + SessionPolicy; khoá lạ bị từ chối; timeout text≤8s, tổng≤12s, max_drafts≤4, settle_ms≥700, speculative_cap_vnd≤40 (L-27); voice_commands: boolean, mặc định false, chỉ bật sau nghiệm thu G2 |
| voice / voice.vad / voice.stt | voice | Giữ dict thô, VoiceConfig.from_toml kiểm tra/nạp mặc định; bản đầu chép config.example.toml b2ac9dd |
| tts / tts.chain | voice | key_path đúng đường dẫn được chỉ định, base_url đúngshop; adapter voice chọn chuỗi và nạp mặc định |
| cost | brain | daily_vnd≤20000, credit_to_vnd>0, /pricing cố định, ledger_path/trace_path trong cây chính, group và adjustment cấu hình được |

Trong worktree, đường dẫn profiles tương đối gốc worktree; ledger/trace tương đối cây chính để các phiên dùng cùng sổ tiền. Không có hai file policy: brain-policy.toml đã chuyển vào brain.policy. `brain.json` và haiku55-bench.json chỉ còn phục vụ spike lịch sử.

`await RuntimeFactory.load(config_path)` lấy giá nhóm mới, tạo ledger, profile và callable dùng làm brain_factory(ctx,voice). Nếu không có giá/model tương ứng thì không mở phiên trả tiền. Factory không tự chạy server/service. Lệnh app do frontend nối: `python -m server.app --config config/config.toml`, `--fake` mới dùng fake.

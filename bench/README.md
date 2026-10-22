# Test và số đo Live Assistant

Từ gốc worktree:

```bash
python3 -m venv .venv-qa
.venv-qa/bin/python -m pip install -r tests/requirements.txt
.venv-qa/bin/python -m pytest -c tests/pytest.ini
```

`.venv-qa/` là môi trường cục bộ, không đưa vào git. `tests/probes/` chứa probe
gọi shop có sẵn, không nằm trong tập pytest mặc định. Test `live_api` bị skip
trừ khi có `--allow-live-api`; cờ này không thay việc kiểm tra ngân sách team
20.000đ/ngày và quyền gửi dữ liệu. Khung T1.6 không cần key hay API thật.

## Cấu trúc

- `tests/test_*.py`: unit test offline; `integration` dùng fake provider.
- `tests/fixtures/`: nguồn ảnh/âm mẫu duy nhất; không dùng màn hình cá nhân.
- `tests/e2e/`: do la-verify sở hữu, chạy riêng sau khi thống nhất giao diện.
- `bench/metrics.py`: đổi ns sang ms và tổng hợp median/p95/max.
- `bench/results/`: báo cáo JSON/JSONL được kiểm tra trước khi commit;
  chỉ tạo khi có lần đo thực tế, không đưa key, prompt, audio hay khung hình vào log.

## Quy ước đo v1 (đề xuất QA để thiết kế GĐ1 chốt)

Mỗi dòng gồm `schema_version=1`, `run_id`, `timestamp` ISO 8601 có timezone,
`git_commit`, `mode` (`mock`/`local`/`live_api`), `scenario`, `model`,
`fixture`, `warmup`, `metric`, `value`, `unit`, `outcome` (`ok`/`error`/`unavailable`).
Không có số đo thì `value=null`, kèm `reason`; không dùng 0 thay cho lỗi.
Ghi rõ môi trường, GPU, trình duyệt, phiên bản thư viện, cấu hình và cỡ mẫu.

Độ trễ dùng `time.perf_counter_ns()` hoặc `time.monotonic_ns()` trong cùng
tiến trình. Trình duyệt dùng `performance.now()`; không trừ trực tiếp đồng hồ
trình duyệt với Python. Mốc ngày giờ chỉ phục vụ đối chiếu log.

| Metric | Mốc đầu → mốc cuối | Đơn vị |
|---|---|---|
| `stt` | Nhận đủ PCM câu nói → nhận bản chép cuối | ms |
| `brain_ttft` | Bắt đầu request → nhận text token đầu tiên | ms |
| `tts_first_audio` | Gửi câu đầu cho TTS → nhận chunk audio đầu | ms |
| `turn_to_audible` | Người dùng kết thúc nói → loa bắt đầu phát audio trả lời | ms |
| `barge_in_stop` | Phát hiện người dùng nói chen → loa im | ms |
| `frame_size` | JPEG được tạo trong bộ nhớ từ fixture | byte |
| `session_cost` | Tổng usage đã ghi nhận trong phiên | VND |

`tts_first_audio` không chứng minh âm thanh đã phát ra loa. Đo `turn_to_audible`
phải có mốc phía trình duyệt; phép cộng thời gian module chỉ là ước lượng.
Chi phí dùng usage thật + bảng giá/hệ số có nguồn và thời điểm; tách ước lượng
khỏi số đối soát shop. Usage thiếu giữ null. VND/giờ = chi phí / thời lượng đo
thực tế × 3600; không suy diễn từ một request. Báo số lượt lỗi/timeout riêng.

Tách warmup khỏi mẫu chính, báo mọi mẫu cùng n_total/n_ok/n_missing. p95 dùng
nearest-rank (`ceil(0.95*n)`), kèm median/max; nhóm theo kịch bản/model, không
trộn lượt nhẹ/nặng. Bộ đo không tự quyết định nghiệm thu: đối chiếu tiêu chí
được la-lead và chủ dự án duyệt. Số mock chỉ kiểm tra công cụ.

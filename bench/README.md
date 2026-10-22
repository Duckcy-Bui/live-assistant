# Test và số đo Live Assistant

Từ gốc worktree:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r tests/requirements.txt
.venv/bin/python -m pytest -c tests/pytest.ini
```

`.venv/` là môi trường cục bộ, không đưa vào git. `tests/probes/` chứa probe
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
| `turn_to_audible` | Chốt lượt turn_final_ms → playback, hiệu chỉnh roundtrip (L-21) | ms |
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

## Bộ đo T4.4 / L-21

```bash
.venv/bin/python -m bench.timing tests/fixtures/timing/trace-mock.jsonl --output bench/results/t4.4-timing-mock.json
node --test bench/calibration/dsp.test.mjs
```

Input là JSONL đã ghép theo lượt: mode (mock/local/live_api), device_id,
timing_clock=server, 5 mốc L-14 và clock_sync_uncertainty_ms; device_roundtrip_ms
hoặc cặp output_latency_ms/input_latency_ms. Có roundtrip phải kèm
device_calibration{id,device_id,conditions_match}. Mốc playback raw ở browser
phải quy bằng ping_calibration/playback_to_server trước; không tự coi raw t_ms
cùng clock. Trace voice chưa ghép không được đưa thẳng vào CLI rồi báo đã đủ.

Chỉ số chính=playback_start_ms-turn_final_ms+device_roundtrip_ms. Ghi thêm
latency_from_speech_end_ms. Thiếu roundtrip thì có đủ hai browser latency mới
báo estimated; thiếu input không thay0. Giữ output_latency_ms riêng, không cộng
thêm nó lần hai nếu đã cộng roundtrip. tts_first_byte_ms là byte server gửi
xuống; tts_api_first_byte_ms (soạn sẵn) là mốc khác. Chỉ measured đúng thiết bị,
cùng processing, đủ mốc và clock mới eligible; toàn báo cáo vẫn unassessed về
nghiệm thu. Không trộn mock/live, thiết bị hoặc estimated/measured.

Bộ click: bench/calibration/README.md. Lần này DSP đã được kiểm offline; chưa
đo trên loa/micro và Browser backend iab không khả dụng. Báo cáo mock chỉ kiểm
công cụ, không phải độ trễ thật của sản phẩm.

## Chạy kiểm tra trên bản gộp

```bash
.venv/bin/python -m pip install -r tests/requirements.txt -r server/app/requirements.txt
.venv/bin/python -m bench.run_g2_checks --root /home/duckcy/work/live-assistant --output bench/results/t4.4-main-baseline-20261022.json
```

Runner chỉ chọn QA offline, app WebSocket fake, brain runtime/session/config
với cổng giả và DSP click; component chưa có trong root giữ UNRUN. Test Python có audit hook
chặn connect/bind/sendto ngoài 127.0.0.1/::1, DNS ngoài loopback và đọc key thật.
Đây là bảo vệ trong process Python của các test đã chọn, không phải sandbox OS
cho lệnh tùy ý/subprocess. Không thêm probe/API thật vào danh sách này.

Cache/temp của runner nằm ở thư mục report .checks-work; không ghi raw log vào
report. Ghi HEAD và tree trước/sau, dirty flag, counts/status. Nếu source tree
đổi lúc test thì phải xem lại phạm vi bằng chứng. G2-01..05 vẫn UNRUN cho đến
khi có lượt thật/loa/phiên10phút và đối soát; PASS các lớp fake không nghiệm thu.
L-23 đã thỏa: T4.1 gồm6eaad44 đã gộp main296a8c6; L-26 ở main40efb13.
Khi bộ QA mới chưa gộp, dùng --qa-root để kiểm runtime main với test QA:

```bash
.venv/bin/python -m bench.run_g2_checks --root /home/duckcy/work/live-assistant --qa-root /home/duckcy/work/live-assistant/.worktrees/la-qa --output bench/results/t4.4-main-40efb13-final.json
```

Runner pin import server vào --root, dùng bench/test từ --qa-root, ghi riêng
qa_head/qa_dirty. Không gọi runtime từ nhánh khác rồi gắn nhãn main. Bộ app có
module voice/VAD thật tùy chọn: thiếu faster_whisper/onnxruntime thì ghi skip;
không tải model/cài GPU chỉ để xóa skip. Xem báo cáo kèm giới hạn và G2-TEST-PLAN
mục 9 trước khi dùng làm bằng chứng.

Bản chốt T4.4 dùng venv chung đã có đủ CPU VAD, không cài thêm:

```bash
/home/duckcy/work/live-assistant/.venv/bin/python -m bench.run_g2_checks --root /home/duckcy/work/live-assistant --qa-root /home/duckcy/work/live-assistant/.worktrees/la-qa --output bench/results/t4.4-main-e524d8f-final.json
```

Report này: 209 test Python + 6 DSP pass, không skip. Có kiểm voice/VAD CPU
trên fixture, STT scripted/TTS/provider/trang giả; chưa mở micro/loa. Báo cáo
ghi executable/version, tên ca lỗi (không payload), cây voice/config/profiles
cùng app/brain và cờ source_stable. TMPDIR của test nằm trong project.

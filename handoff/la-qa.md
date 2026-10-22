# Bàn giao la-qa

Cập nhật: 2026-10-22T18:57:22+07:00

- T1.6 review: commit `01dca56`, 7 test metric pass; quy ước trong bench/README.md.
- T0.2 đang hoàn thiện: ops/watchdog.sh + watchdog.py, quota-patterns, la-watchdog.service/timer. 30 test offline pass, bash -n và systemd-analyze --user verify pass.
- Chỉ đọc agent la-* bật trong sessions.json keyed agents, field pane. la-verify luôn chưa tham gia; tuyệt đối cấm w1:pN, pane riêng và w2. Không ghi raw output pane, không đọc key, không gọi API thật.
- Đã chạy observe thật: xem /home/duckcy/work/live-assistant/ops/watchdog.log; không gửi prompt ở mode observe, state riêng watchdog-observe-state.json. Timer chưa cài/chưa bật.
- Tiếp theo: rà quota/reset, giới hạn nhắc và false-positive; ghi README/test evidence, commit rồi gửi la-lead review.
- Lệnh test (worktree la-qa): `.venv/bin/python -m pytest -c tests/pytest.ini --basetemp=tests/.pytest-tmp`; `/bin/bash -n ops/watchdog.sh`; `systemd-analyze --user verify ops/la-watchdog.service ops/la-watchdog.timer`.
- Runtime observe: `/bin/bash ops/watchdog.sh` (HERDR_ENV=1, root mặc định cây chính); không thêm --notify trước review.

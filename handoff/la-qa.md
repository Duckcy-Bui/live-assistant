# Bàn giao la-qa

Cập nhật: 2026-10-22T19:04:55+07:00

## Chỉ đạo mới
- Lead đã review T1.6/T0.2, gộp c749ebe và bật timer. QA không thay runtime trực tiếp.
- Đang T0.2b: quota Claude/Asia/Saigon/giờ tương đối Codex; tiếp T2.5 test GĐ2.
- Các ghi chú timer chưa bật dưới đây là trạng thái bàn giao cũ trước khi lead bật.

## Đang làm / đã xong
- Đã hoàn tất T1.6 rồi T0.2, chuyển review trên TASKS.md. Nhánh la-qa, worktree sạch.
- `01dca56`: khung pytest offline, tests/requirements.txt + pytest.ini + conftest.py, bench/metrics.py và bench/README.md.
- `c749ebe`: watchdog/quota-patterns/unit timer, tài liệu ops/watchdog-README.md; bổ sung test watchdog và dùng venv .venv trong worktree.
- Tổng 36 test pass (7 metric + 29 watchdog); bash -n, systemd-analyze --user verify, git diff --check đều pass.
- Log thật: /home/duckcy/work/live-assistant/ops/watchdog.log, dòng observe 2026-10-22T19:01:12+07:00 có đủ 7 agent; 6 đang chạy, la-verify chưa tham gia. Có dòng lỗi smoke ban đầu 18:57:22 do Herdr không cho --lines 60 khi working; đã sửa bỏ --lines và các lần sau đọc thành công.

## Phạm vi / giới hạn
- Chỉ đọc agent TEAM la-* enabled trong sessions.json (agents object, field pane); thiếu enabled mặc định true trừ la-verify. Khớp name/pane live trước read.
- la-verify luôn chưa tham gia, cấm tuyệt đối w1:pN, pane riêng và w2. Không có prompt/read gửi vào pane held.
- Không đọc key, không gọi API thật, không khởi động server, không sửa file ngoài dự án; pytest cache tải vào ~/.cache/pip. API thêm: 0đ.
- Observe không gửi prompt; chỉ lưu hash/status/reset. Notify chỉ được test fake, chưa test gửi thật từ watchdog.
- Timer/service mới là file trong repo: CHƯA cài/bật, CHƯA chứng minh chu kỳ 10 phút hay reboot. Cần lead review trước.
- Treo là nghi vấn dựa vào hash output >20 phút sau bỏ một số dòng UI; không tự kill/restart. Reset mơ hồ giữ null, retry 30 phút; parse ISO hoặc giờ + timezone rõ; xác nhận resume bằng output mới sau prompt và Herdr working.
- File runtime main: ops/watchdog.log, watchdog-observe-state.json, watchdog.lock; ops/.gitignore sẽ ignore state sau gộp. Không commit chúng.

## Tiếp theo
- la-lead review/gộp hai commit; kiểm tra PATH/socket trong ops/la-watchdog.service trước khi cài và bật timer.
- la-brain giữ team-up/team.toml/sessions.json; watchdog dùng schema đã chốt.
- Sau T0.2, việc tiếp của QA theo TASKS.md là T2.5 kế hoạch test khi lead giao/chốt giao diện.

## Lệnh kiểm tra
Chạy trong /home/duckcy/work/live-assistant/.worktrees/la-qa:
```bash
.venv/bin/python -m pytest -c tests/pytest.ini
/bin/bash -n ops/watchdog.sh
systemd-analyze --user verify ops/la-watchdog.service ops/la-watchdog.timer
/bin/bash ops/watchdog.sh
```
Lệnh cuối chỉ observe, root mặc định cây chính. Không thêm --notify trước review.

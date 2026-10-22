# T0.3 — khôi phục team sau đăng nhập

Chủ sở hữu: la-brain. `watchdog*`, quota-patterns và `la-watchdog.*` do la-qa sở hữu.

`bash ops/team-up.sh` chỉ in kế hoạch từ `team.toml` + `sessions.json`, không gọi Herdr. `--apply` chỉ hoạt động khi đã tích hợp vào cây chính và có `HERDR_ENV=1`. Không cài/bật unit ở bước phát triển. Lệnh apply dành cho la-lead sau review:

```bash
ops/team-up.sh --apply --start-watchdog
```

Trước cài unit, lead chuẩn bị `ops/herdr.env` (không chứa key API) để systemd kết nối đúng server Herdr. File này chứa môi trường Herdr cần thiết của phiên đã review; không tự đoán socket/session hoặc tạo server mới. Service chưa có môi trường này thì không khởi động. Đường dẫn executable trong unit là cây chính. Sau gộp, chạy `systemd-analyze --user verify ops/la-team.service`.

## Schema dùng chung với watchdog

`ops/sessions.json`: `schema_version=1`, `updated_at` ISO từ date, `workspace` ID hiện tại; `agents` object keyed theo tên la-*. Record: `pane` (không phải pane_id), `kind`, `model`, `effort`, `session_id`, `cwd`, `launch_args` mảng argv, `enabled` boolean. `la-verify.enabled=false`, không đọc/đụng w1:pN. Các ID Codex đã lấy từ Herdr ngày 22/10; khi tạo phiên mới phải cập nhật record trước reboot. Không dùng `--last`, không tự tạo session mới. `resume_cmd` chuỗi không được thực thi.

`team.toml` giữ roster, workspace label, timeout; model/effort/flags chỉ có một nguồn trong sessions. Apply cập nhật pane mới và updated_at bằng replace file trong dự án, có flock để hai team-up không chạy đồng thời. Lead và watchdog không sửa sessions đồng thời với apply.

## Giới hạn tác động theo L-07

- Chỉ team la-* enabled; pane trong workspace có label live-assistant. Không điều khiển w2 hoặc các pane bảo vệ.
- Ngoại lệ duy nhất ngoài workspace: w1:pH đang giữ đúng session lead đã chốt. Session/kind/cwd/name sai => BLOCKED trước khi điều khiển pane.
- Agent đúng cờ được giữ nguyên, kể cả working. Agent thiếu cờ chỉ thoát khi idle/done, cùng session; không dừng working/blocked/unknown hay pane gọi script.
- Gửi tối đa hai Ctrl-C, kiểm tra shell foreground rồi mới `agent start ... -- <resume argv>`. Không kill PID, không xoá thread lock.
- Codex có khoảng chờ 60 s nhả lock trước resume, sau đó chờ ready tối đa 90 s. Hết hạn thì BLOCKED, không mở phiên thay thế. Đây là giới hạn chờ, chưa phải bằng chứng thời gian nhả lock thực tế.
- Hộp thoại Claude chỉ tự Down/Enter khi có đúng cwd và cụm trust folder + Yes, I trust. Dialog khác => BLOCKED. Không lưu nội dung pane ra log.
- Nếu thiếu lead, tạo tab/pane mới trong workspace live-assistant và resume đúng ID theo L-07. Không dùng pane saved có agent lạ.
- Cuối cùng bật watchdog chỉ nếu có `--start-watchdog`, rồi gửi lead đọc handoff/status. Gửi prompt là submitted, chưa chứng minh agent có output mới.

## Đã kiểm tra / còn chờ

`python3 -m unittest discover -s ops -p 'test_team_up.py' -v`; `bash -n ops/team-up.sh`; dry-run plan. Test giả không restart agent thật.

Chưa cài/bật service/timer; chưa rehearsal trust dialog trên pane thật; chưa reboot. `systemd-analyze --user verify` ở worktree báo executable cây chính chưa tồn tại, cần chạy lại sau tích hợp. La-lead thực hiện bài reboot ≤10 phút và kiểm tra output mới từng agent; hiện có 6 agent enabled, la-verify chỉ tham gia GĐ2. Không được báo đạt mốc 7 agent từ test giả.

Cú pháp Codex được kiểm tra bằng `codex resume --help` cài trên máy; tài liệu tham khảo: https://learn.chatgpt.com/docs/developer-commands?surface=cli. Cú pháp Herdr lấy trực tiếp từ các nhóm lệnh CLI. Không chạy lệnh resume/start nào trên phiên thật trong gói T0.3 này.

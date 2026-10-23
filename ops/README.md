# Vận hành team Live Assistant

## Sau reboot

1. Đăng nhập, kiểm tra máy đã có mạng, rồi mở terminal và chạy `herdr`. Bộ khôi phục chờ Herdr tối đa 20 phút; có thể hiện lời nhắc mở Herdr.
2. Chờ các agent trở lại. Bộ khôi phục thử lại lỗi mạng khởi động có giới hạn, trên cùng pane. Không cần tự mở thêm pane hoặc chạy thêm bản agent.
3. Xem nhật ký của lần khởi động máy hiện tại:

   ```sh
   journalctl --user -u la-team.service -b --no-pager -n 80
   ```

`WAIT` là đang chờ Herdr. `BOOTSTRAP_RETRY` là đang thử lại lỗi mạng. `FORK_WAIT` là đã gửi yêu cầu tách phiên Codex bị khóa; `FORK` là đã xác minh và lưu phiên mới. `SUBMITTED` là đã báo la-lead, **chưa có nghĩa mọi agent đã làm việc bình thường**; la-lead cần kiểm tra output mới.

**Nhờ la-lead xử lý tay** nếu có `BLOCKED`/`Failed`, hết thời hạn chờ, agent đứng ở hộp thoại, hoặc không thấy agent hoạt động trở lại. Gửi tên agent và các dòng nhật ký liên quan. Những trường hợp như phiên khác chiếm pane, thiếu cờ nhưng agent đang làm việc, không thoát về shell hoặc không xác minh được phiên fork đều được dừng an toàn để lead kiểm tra.

Không tự xóa khóa Codex, đóng pane lạ hay khởi động lại service liên tục. Nếu đã quá 20 phút mới mở Herdr, báo lead để kiểm tra và chạy lại bộ khôi phục.

Bản sửa T4.90b đã qua test giả; vẫn chờ một lần reboot thật để xác nhận. Hướng dẫn kỹ thuật cho lead: [TEAM-UP.md](TEAM-UP.md).

### Kiro sau reboot (T5.87)

`team_up.py` nhận `kind="kiro"` cho la-lead/la-voice/la-frontend. Lead sửa
`ops/sessions.json` ở cây chính; không chép phiên cũ từ fixture kiểm thử.
`launch_args` phải là `["chat", "--model", "claude-opus-5.5", "--effort", "max", "-a"]`
(giá trị model/effort khớp trường tương ứng). Cwd lead là cây chính,
voice/frontend là worktree được giao. Kiro lưu phiên theo cwd, nên sai cwd
sẽ bị chặn trước khi chạy.

Có UUID thì thêm `--resume-id <UUID>`; `session_id=null` hoặc thiếu thì thêm
`--resume`, lấy phiên gần nhất trong đúng cwd. Herdr hiện không báo `agent_session` cho Kiro, nên không dùng trường đó.
Phiên đang sống được xác minh bằng `<id>.lock` trong `~/.kiro/sessions/cli/`:
chỉ đọc PID, kiểm PID còn sống và là con cháu của foreground CLI trong pane,
đối chiếu `cwd` trong `<id>.json`. Kiểm lại starttime của PID chống tái sử dụng;
không đọc `.jsonl`, không theo symlink metadata. Không ID thì tìm lock trong
cây tiến trình của đúng pane; nhiều kết quả hoặc thiếu bằng chứng đều BLOCKED.

Sau lần vừa resume có ID, foreground argv phải có đúng `--resume-id <id>`,
đủ launch_args, Herdr báo kind/cwd đúng và idle/done, **và lock PID/cwd khớp**.
Argv chỉ là lệnh yêu cầu, không chứng minh phiên đã mở. Thiếu lock thì chờ
trong ready_timeout_s; hết hạn báo kiro_session_lock, không báo ready. Sau `--resume` không ID,
phải học đúng một UUID qua lock/cây tiến trình/cwd như trên và lưu được trước
khi báo ready. Không dùng tên agent hoặc trạng thái idle làm bằng chứng session.

Đường mở dùng `herdr pane run <pane> <lệnh đã quote từng đối số>` với
`kiro-cli chat ...`, rồi kiểm ready/ID/cwd/cờ và đặt tên. Không dùng
`herdr agent start --kind kiro` vì chưa xác nhận nó có tự thêm `chat` hay không.
Pane phải là shell đúng cwd; không chèn `cd`, không đọc/gửi phím vào pane bảo vệ.
CLI idle thiếu cờ được Ctrl-C, kiểm lại danh tính/trạng thái; chỉ gửi `/quit`
khi màn hình hiện tại có chỉ dẫn `/quit to exit`. Thiếu chỉ dẫn hoặc lệnh
không đưa CLI về shell thì BLOCKED, không resume chồng. Đây là cổng an toàn,
chưa thay cho thử thoát/resume Kiro thật. CLI đang working không bị dừng.
`pane run` lỗi JSON/timeout có thể đã mở CLI: kiểm cùng pane/lock/ready trong
deadline, không gửi lệnh mở lần hai. Codex/Claude vẫn giữ đường cũ.

Test chỉ Herdr giả, không reboot hoặc chạy Kiro thật:

```sh
CUDA_VISIBLE_DEVICES= .venv/bin/python -m pytest -q \
  ops/test_team_up.py ops/test_team_up_reboot.py ops/test_team_up_kiro.py
```

Fixture `ops/fixtures/team-up-legacy/` chụp cấu hình từ `326c0aa`, chỉ dùng để
kiểm hồi quy Codex/Claude độc lập với phiên đang vận hành. Không dùng fixture
để apply. Bản sửa chưa chứng minh khôi phục sau reboot thật; cần lead hẹn thử.

Kiro thật có nhiều tiến trình foreground: `kiro-cli chat` → `kiro-cli-chat
chat` → `bun tui.js`; ACP giữ lock là con cháu nhưng không nằm trong danh
sách foreground. Script chọn CLI trực tiếp dưới `shell_pid` của pane, không
đòi toàn foreground chỉ có một CLI. Nếu Herdr thiếu ppid thì đọc `/proc/<pid>/stat`;
không xác định được đúng một root dưới shell thì chặn.

Lead có thể kiểm **chỉ đọc** trước khi gộp hoặc reboot:

```sh
python3 /home/duckcy/work/live-assistant/.worktrees/la-brain/ops/team_up.py \
  --config /home/duckcy/work/live-assistant/ops/team.toml --check-live
```

Lệnh cần `HERDR_ENV=1`, kiểm ba Kiro đã cấu hình bằng Herdr metadata, process-info,
/proc và metadata lock/cwd; xuất JSON ok/session/pane/cwd/status hoặc lý do chặn.
Không đọc `.jsonl`, không xuất argv/prompt, không ghi sessions/log/lock, không
rename/start/stop/send-keys/prompt hay service. Không dùng chung --apply hoặc
--start-watchdog. Đây là kiểm danh tính đang sống, không chứng minh reboot.
La-brain mới kiểm chế độ này bằng Herdr/proc/lock giả; lead chạy lấy chứng cứ thật.

# T0.3 — khôi phục team sau đăng nhập

Chủ sở hữu: la-brain. `watchdog*`, quota-patterns và `la-watchdog.*` do la-qa sở hữu.
T4.90: la-lead giao la-qa sửa phục hồi sau reboot 23/10; bản sửa phải được review
trước khi áp dụng vào service.

`bash ops/team-up.sh` chỉ in kế hoạch từ `team.toml` + `sessions.json`, không gọi Herdr. `--apply` chỉ hoạt động khi đã tích hợp vào cây chính và có `HERDR_ENV=1`. Không cài/bật unit ở bước phát triển. Lệnh apply dành cho la-lead sau review:

```bash
ops/team-up.sh --apply --start-watchdog
```

Trước cài unit, lead chuẩn bị `ops/herdr.env` (không chứa key API) để systemd kết nối đúng server Herdr. File này chứa môi trường Herdr cần thiết của phiên đã review; không tự đoán socket/session hoặc tạo server mới. Service chưa có môi trường này thì không khởi động. Đường dẫn executable trong unit là cây chính. Sau gộp, chạy `systemd-analyze --user verify ops/la-team.service`.

## Schema dùng chung với watchdog

`ops/sessions.json`: `schema_version=1`, `updated_at` ISO từ date, `workspace` ID hiện tại; `agents` object keyed theo tên la-*. Record: `pane` (không phải pane_id), `kind`, `model`, `effort`, `session_id`, `cwd`, `launch_args` mảng argv, `enabled` boolean. `la-verify.enabled=false`, không đọc/đụng w1:pN. Không dùng `--last` hoặc mở hội thoại mới trống. T4.90 cho phép fork đúng hộp thoại khoá Codex; ID mới chỉ được ghi sau khi đối chiếu rollout của PID trong pane với metadata Herdr. `resume_cmd` chuỗi không được thực thi.

`team.toml` giữ roster, workspace label, timeout; model/effort/flags chỉ có một nguồn trong sessions. Apply cập nhật pane mới và updated_at bằng replace file trong dự án, có flock để hai team-up không chạy đồng thời. Lead và watchdog không sửa sessions đồng thời với apply.

## Giới hạn tác động theo L-07

- Chỉ team la-* enabled; pane trong workspace có label live-assistant. Không điều khiển w2 hoặc các pane bảo vệ.
- Ngoại lệ duy nhất ngoài workspace: w1:pH đang giữ đúng session lead đã chốt. Session/kind/cwd/name sai => BLOCKED cho agent đó trước khi điều khiển pane; tiếp tục các agent còn lại.
- Agent đúng cờ được giữ nguyên, kể cả working. Agent thiếu cờ chỉ thoát khi idle/done, cùng session, hoặc Codex đang ở đúng hộp thoại khoá đã nhận biết (chưa có lượt đang chạy). Không dừng working, hộp thoại khác, unknown thiếu cờ hay pane gọi script.
- Codex gửi tối đa hai Ctrl-C; Claude idle gửi Ctrl-C rồi `/exit` nếu chưa thoát sau 2 s. Trước lần gửi tiếp phải kiểm lại session/kind/cwd/name, trạng thái idle/done và foreground CLI. Chờ shell tối đa `exit_timeout_s=15`, rồi mới `agent start ... -- <resume argv>`. Không kill PID, không xoá thread lock.
- Codex vẫn chờ `lock_wait_s=60` trước resume. `ready_timeout_s=90` là hạn chung cho start, chờ ready, backoff và retry (không nhân theo số lần). Nếu màn hình hiện tại có đúng tiêu đề “This conversation is open in another app” và dòng lựa chọn fork riêng, xác minh PID foreground và cờ rồi bấm `f` đúng một lần. Áp dụng cả khi Herdr nhận nhầm modal là idle/done, nhưng không đọc/gửi phím vào agent working. Chỉ đọc metadata các rollout đang mở bởi PID đó bằng `lsof -nP -a -p PID -Fpn`, dưới `~/.codex/sessions`; chọn file mới nhất theo mtime, loại các ID đã mở trước fork và ID cũ. Không đọc nội dung hội thoại hay quét tất cả phiên.
- Chỉ lưu ID mới khi UUID từ tên rollout khớp session metadata Herdr; PID phải giữ nguyên, cờ đúng. `save()` dùng replace file và fsync hiện có, cập nhật updated_at. Log `FORK_WAIT`/`FORK` ghi agent, pane, PID và ID cũ→mới, không ghi transcript. Mtime hoà, PID đổi, metadata sai, lsof lỗi hoặc hết hạn => BLOCKED cho agent đó, không đoán ID hoặc fork lần hai. Câu trích thông báo trong transcript của agent ready không kích hoạt fork.
- Tuyệt đối không kill daemon `codex app-server`, không xoá thread lock hoặc ảnh hưởng w2/app desktop. Khi CLI chưa sẵn sàng sau `agent start`, kiểm lại pane đã tạo; không start trùng chỉ vì lệnh start timeout.
- Claude cũng dùng `--resume ID` và nguyên mảng `launch_args` đã kiểm, gồm model/effort/quyền/add-dir. Không bỏ cờ khi mở lại; không gửi shell snippet.
- Codex lỗi đúng `account/read failed during TUI bootstrap` + `workspace routing discovery timed out` và đã về shell thì thử lại trên **cùng pane**, tối đa `bootstrap_attempts=3` lần start, cách nhau `bootstrap_retry_s=10`. Không retry lỗi khác, timeout chung khi CLI còn sống, hoặc fork đã gửi mà chưa xác minh ID. Một CLI do Herdr tự mở trước team-up mà lỗi mạng cũng có thể chuyển sang quy trình này sau khi xác minh đã về shell. Không gọi HTTP hay đọc credential để dò mạng.
- Nếu saved pane còn là shell đúng cwd, workspace team, chưa đổi tên/chủ và không có foreground khác thì tái sử dụng. Chỉ tạo pane mới khi pane đó thực sự không còn. Hết retry giữ shell cùng pane và báo BLOCKED, không tạo thêm tab/shell lỗi. Không dọn pane mồ côi cũ ngoài bản ghi sessions.json. Shell w1:pH chỉ được dùng sau khi chính đợt này đã xác minh/thoát đúng session lead; không tái sử dụng shell lead không rõ nguồn.
- Đăng ký lại tên qua `agent rename` sau khi đối chiếu session/kind/cwd/workspace, rồi kiểm lại tên. Cả agent đang working đúng session hoặc working thiếu cờ đều được đặt lại tên mà không ngắt lượt; trường hợp thiếu cờ vẫn báo BLOCKED. Tên xung đột hoặc danh tính đổi thì không tiếp tục. la-verify disabled vẫn không được đọc/đặt tên.
- Hộp thoại Claude chỉ tự Down/Enter khi có đúng cwd và cụm trust folder + Yes, I trust. Dialog khác => BLOCKED. Không lưu nội dung pane ra log.
- Nếu thiếu lead, tạo tab/pane mới trong workspace live-assistant và resume đúng ID theo L-07. Không dùng pane saved có agent lạ.
- Cuối cùng bật watchdog chỉ nếu có `--start-watchdog`, rồi gửi lead đã xác minh đọc handoff/status và danh sách BLOCKED. Lead bị chặn thì không gửi vào pane đó. Gửi prompt là submitted, chưa chứng minh agent có output mới.
- Một agent bị chặn/lỗi thao tác không dừng cả đợt. Log `BLOCKED: la-…: lý do`, tiếp tục phần còn lại; sau hết đợt trả exit 1 nếu còn BLOCKED để không báo thành công giả. Schema/roster/workspace chung không hợp lệ vẫn chặn trước tác động vì chưa xác minh được phạm vi team.

## Đã kiểm tra / còn chờ

`python3 -m unittest discover -s ops -p 'test_team_up.py' -v`; `bash -n ops/team-up.sh`; dry-run plan. Test giả không restart agent thật.

Chưa cài/bật service/timer; chưa rehearsal trust dialog trên pane thật; chưa reboot. Sau khi T0.3 được gộp, `systemd-analyze --user verify ops/la-team.service` đã PASS (22/10). La-lead thực hiện bài reboot và kiểm tra output mới từng agent; hiện có 6 agent enabled, la-verify chỉ tham gia GĐ2. Không được báo đạt mốc 7 agent từ test giả.

Cú pháp Codex được kiểm tra bằng `codex resume --help` cài trên máy; tài liệu tham khảo: https://learn.chatgpt.com/docs/developer-commands?surface=cli. Cú pháp Herdr lấy trực tiếp từ các nhóm lệnh CLI. Không chạy lệnh resume/start nào trên phiên thật trong gói T0.3 này.

## T0.3b — chờ Herdr trước khi khôi phục

Sau đăng nhập, Herdr server có thể chưa chạy cho tới khi chủ dự án mở terminal Herdr. `--apply` chờ tối đa **1.200 giây**, poll mỗi 5 giây bằng `herdr status server`, rồi workspace list/agent list chỉ đọc. Không tự mở server hoặc gửi lệnh vào pane trong giai đoạn chờ. Khi chưa sẵn sàng, chỉ gọi notify-send một lần nhắc mở terminal và chạy herdr; không có notification daemon thì vẫn chờ và ghi rõ trong log.

Khi server tương thích: chờ ít nhất 20 giây cho Herdr khôi phục, đồng thời yêu cầu snapshot topology team ổn định ít nhất hai lần liên tiếp. Snapshot gồm ID pane/session/kind/name của agent enabled và số pane/tab của workspace live-assistant; thay đổi title/status làm việc không reset ổn định. Không lưu metadata của workspace khác. Server mất kết nối hoặc CLI lỗi thì reset quá trình ổn định, vẫn dùng deadline ban đầu. Timeout từng subprocess không vượt thời gian còn lại.

Mỗi trạng thái WAIT/NOTIFY/READY/BLOCKED được ghi giờ từ date vào `ops/team-up.log` và stdout/journal. Hết 20 phút ghi BLOCKED, thoát khác 0, không restart agent và không bật watchdog. Không tự restart service vô hạn. Lead kiểm tra nguyên nhân rồi chạy lại. Service TimeoutStartSec=1800 dành 20 phút chờ + tối đa 10 phút khôi phục; không thể tuyên bố đạt ≤10 phút tính từ reboot nếu chủ chưa mở Herdr.

19 test ops PASS, gồm đồng hồ giả chờ đúng 1.200 giây, notification một lần/thất bại, server lên trễ, topology đổi liên tục, giới hạn timeout subprocess và các guard của T0.3. Chưa chạy wait thật 20 phút, chưa gửi notification thật, chưa bật unit hoặc reboot. `ops/herdr.env` do la-lead tạo ở cây chính, không được commit.

## T4.90 — bằng chứng offline, chờ review

Test thêm các ca cô lập BLOCKED và vẫn mở agent sau; Claude đúng argv cho cả
la-voice/la-frontend/la-lead; fork một lần, ID/PID/rollout/mtime đúng và sai,
không đọc nội dung phiên, không dùng daemon làm PID, không kill hay start trùng.
Đã đối chiếu schema `process-info` và `lsof -Fpn` bằng thao tác chỉ đọc trên pane
la-qa; không start/fork/thoát agent thật trong lúc phát triển.

Ngày 23/10: **49 test PASS dưới OFFLINE_GUARD**, chặn đọc key thật và kết nối
ngoài loopback. `bash -n ops/team-up.sh` đạt; dry-run xuất 6 agent enabled,
la-verify không có trong kế hoạch. Đây là bằng chứng offline, không phải lần
reboot thành công. Lỗi lưu ID có log ID mới đã xác minh để lead khôi phục tay;
không log nội dung exception thô.

Chạy `python3 -m unittest discover -s ops -p 'test_team_up.py' -v` hoặc pytest
với file này. Dry-run `ops/team-up.sh` chỉ in kế hoạch. Chưa `--apply`, chưa đổi
unit, chưa cài hoặc bật lại systemd, chưa đo thành công lần reboot tiếp theo.

## T4.90b — sửa theo reboot 23/10 11:55:37

Xem [báo cáo nguyên nhân và phạm vi kiểm](T4.90b-NOTES.md). Chạy toàn bộ test phục hồi với chốt cấm Herdr/process/mạng thật:

```sh
CUDA_VISIBLE_DEVICES= python3 ops/check_team_up_offline.py
```

73 test offline đạt. Có đồng hồ giả cho retry/backoff/thoát và timeout fork; không đổi pane hay service thật trong lần sửa này. Log `READY_WAIT` và lỗi hết hạn phân biệt `agent_detection`, `ready_status`, `metadata`, `fork_rollout`, `fork_metadata`; không ghi màn hình hay transcript. Reboot 11:55 là lần thất bại đã biết, chưa có lần reboot xác minh bản sửa.

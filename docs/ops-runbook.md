# Sổ tay vận hành Live Assistant

T4.9, 22/10/2026, cho la-lead và chủ dự án. Nguồn: [TEAM-UP](../ops/TEAM-UP.md), [watchdog](../ops/watchdog-README.md), [quyết định](decisions.md), L-07/L-15/L-20/L-24. **Chỉ là hướng dẫn; la-po chưa chạy lệnh reboot/dừng team/service/micro.**

## 1. Trước khi thao tác

- Làm từ `/home/duckcy/work/live-assistant`. Đọc TASKS/status/handoff cây chính, lưu WIP trên nhánh từng agent trước khi dừng.
- Điều khiển trong Herdr (`HERDR_ENV=1`), bằng tên/pane/session khớp `ops/sessions.json`; không đoán hoặc dùng pane đang focus.
- Giữ nguyên w2 và pane riêng `w1:pF/pG/pK/p1G`. la-verify disabled thì bỏ `w1:pN`. Ngoại lệ `w1:pH` chỉ khi đúng phiên lead theo L-07.
- Config chỉ có đường dẫn tới `~/.config/shopaikey/key`; không in/log/chép key. Không sudo, kill hàng loạt hoặc xóa file/khóa phiên người khác.

## 2. Khởi động lại máy và khôi phục team

1. Chủ dự án chọn giờ reboot; la-lead cho team lưu WIP/handoff/status, ghi việc đang chạy và ngân sách. Unit test chưa chứng minh reboot thật đạt.
2. Chủ dự án reboot bằng menu nguồn, đăng nhập, mở terminal Herdr (`herdr`). `la-team.service` đã được cho enable theo L-15; chờ Herdr tối đa 20 phút và layout ổn định. Không tự tạo phiên thay thế.
3. Xem trạng thái và log:

```bash
systemctl --user status la-team.service la-watchdog.timer --no-pager
journalctl --user -u la-team.service -n 40 --no-pager
```

4. Team-up resume đúng session/model/effort/cờ đăng ký; không dùng “phiên cuối”. Cần output mới để xác nhận đã chạy. Chờ mở Herdr thì chưa thể hứa khôi phục ≤10 phút từ reboot.
5. BLOCKED: đọc `ops/team-up.log`, kiểm tra đúng `ops/herdr.env`/phiên, không đoán socket hoặc in file môi trường. Từ terminal Herdr cây chính, xem kế hoạch rồi apply sau khi lead xử lý nguyên nhân:

```bash
bash ops/team-up.sh
bash ops/team-up.sh --apply --start-watchdog
```

Apply chỉ ở cây chính/HERDR_ENV=1; không retry vô hạn khi blocked/unknown/lock chưa nhả. Ghi chú “chưa bật” trong README có trước L-15; trạng thái thật xem systemd/log. Không sửa sessions.json khi apply.

## 3. Hết quota hoặc nghi agent treo

Ghi agent, giờ phát hiện/reset/múi giờ vào `status/quota.md`; thiếu giờ thì ghi chưa rõ. Mẫu quota ở `ops/quota-patterns.txt`, không nhận nhầm lời hướng dẫn.

| Trường hợp | Cách xử lý |
|---|---|
| Một agent hết quota | Người dự phòng đọc handoff, tiếp tục nhánh của agent đó, ghi “làm thay cho la-xxx” trong commit; la-lead phân công |
| la-lead hết quota | la-po chỉ điều phối; không gộp main, không duyệt thiết kế thay lead |
| Cả cặp hết quota | Ghi chờ, chuyển việc khác cho agent còn quota; không tự mở phiên mới để lách giới hạn |
| Reset có giờ rõ | Chờ thêm 2 phút, nhắc agent; cần output mới để xác nhận đã hoạt động |
| Reset không rõ hoặc thử chưa thành công | Chờ 30 phút trước lần thử tiếp; không gửi lặp vì đọc lại pane lỗi |
| Nghi treo | >20 phút mọi dấu hiệu cùng đứng yên mới hỏi một lần; thêm 10 phút vẫn không tiến triển thì báo lead xử lý, không tự kill |

Blocked/unknown hoặc pane lệch đăng ký: báo điều phối; không chấp nhận hộp thoại lạ hoặc xóa lock.

## 4. Watchdog

Watchdog kiểm tra mỗi 10 phút. Lệnh quan sát một vòng dưới đây ghi log/state quan sát, **không gửi prompt**:

```bash
/bin/bash ops/watchdog.sh
systemctl --user status la-watchdog.timer la-watchdog.service --no-pager
journalctl --user -u la-watchdog.service -n 40 --no-pager
```

Đọc `ops/watchdog.log`, `status/lead-checks.md`, `status/quota.md`; không lưu raw pane. Service `--notify` có thể nhắc lead/PO và ghi quota. Không spam notify/tạo timer thứ hai. Timer đã được lead bật; watchdog không tự chuyển việc/gộp code.

## 5. Đổi model, giọng hoặc trả mức micro cũ

- App: `config/config.toml`, `[brain.policy]` đổi model, `[tts]` đổi giọng; các nhóm `[app]`, `[voice]`, `[brain]`, `[cost]` theo schema L-24. [Hướng dẫn](spec/user-guide.md#đổi-giọng-hoặc-model): dừng phiên, sao lưu trong dự án, sửa khóa đã có, khởi động lại; thử ít trong ngân sách. Không dùng file bench cũ.
- Model/effort/session/cờ của agent do lead giữ trong `ops/sessions.json`; `team.toml` giữ roster. Không tự restart agent working.
- App: `python -m server.app --config config/config.toml`, `--fake` để thử giả; service GĐ4 `live-assistant.service`, web `127.0.0.1:8770`. Launcher/schema/service cần kiểm chứng lúc bàn giao.

Mức hiện đã chốt là Capture 50% theo L-20. Khi chủ dự án muốn **trả đúng mức cũ**, lệnh được chỉ định là:

```bash
amixer -c 1 sset Capture 63
amixer -c 1 sget Capture
```

63 tương ứng 100%/+30 dB, Mic Boost giữ +10 dB; ảnh hưởng app khác. Không tự trả mỗi lần thoát app. Khi thực sự thay, ghi giờ/kết quả vào status.

## 6. Dừng toàn bộ team theo yêu cầu chủ dự án

**la-lead thực hiện đúng thứ tự:**

1. Tắt đúng lịch kiểm tra 10 phút trong phiên la-lead; không xóa crontab chung của người dùng. Ngừng và disable các phần có thể tự đánh thức team:

```bash
systemctl --user disable --now la-watchdog.timer la-team.service
systemctl --user stop la-watchdog.service
```

2. Kiểm tra không còn team-up apply đang khôi phục agent. Ngừng unit oneshot **không đồng nghĩa agent Herdr đã thoát**. Đọc roster `enabled` và xác minh tên/pane/session rồi mới điều khiển từng agent; bỏ qua agent disabled và pane được bảo vệ.
3. Yêu cầu từng agent dừng việc mới, kết thúc/hủy an toàn, lưu WIP/status/handoff và báo việc dở bằng `herdr agent prompt <tên-agent> "..."`. Đọc lại hàng đợi; cần output/bàn giao mới, không chỉ gửi thành công.
4. Đúng agent đã bàn giao và idle/done: thoát ở UI, có thể dùng `herdr agent send-keys <tên-agent> ctrl+c` tối đa hai lần theo team-up; kiểm tra shell foreground. Còn working/blocked/unknown hoặc chưa thấy shell: báo chưa đóng, không kill/đóng pane để ép.
5. Lead **sau cùng**: ghi agent đã dừng/chưa rõ và trạng thái unit rồi thoát. Giữ pane shell; không `herdr server stop`, đóng workspace hoặc đụng pane cá nhân/w2.
6. Kiểm chứng: timer/service tự đánh thức đã inactive/disabled, không còn tiến trình agent team enabled ở các pane đã xác minh, shell đã trở lại. Nếu thiếu bằng chứng, báo “chưa xác nhận dừng toàn bộ”, không tuyên bố đã đóng tất cả. Nếu cần tắt cả app, dừng phiên/app riêng theo user-guide.

Khi chủ dự án muốn chạy team lại: mở Herdr đúng phiên, kiểm tra roster/session, xem kế hoạch rồi apply theo mục 2. Sau khi xác nhận team có output mới, la-lead bật lại tự khôi phục cho lần đăng nhập sau và watchdog:

```bash
systemctl --user enable la-team.service
systemctl --user enable --now la-watchdog.timer
```

Không tự resume khi chủ dự án vẫn yêu cầu dừng.

## 7. Ghi nhận sau thao tác

Ghi giờ từ `date`, người/lệnh/unit/agent, kết quả và việc chờ vào status/handoff cây chính, không key/dữ liệu riêng. Reboot, quota-resume, shutdown và trả micro cần bằng chứng chạy thật; runbook chưa chứng minh đạt.

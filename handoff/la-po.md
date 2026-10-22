# Bàn giao la-po

Cập nhật: 2026-10-22 20:09:32 +0700.

## Đang làm và tiến độ

- T4.5 (`e4be928`) và T4.7 (`3a774a1`) đã được la-lead review đạt và gộp.
- T4.9 hoàn thành phần tài liệu, chuyển `review`: `7d0f792d25b04e2d9b74d734ae6c8ff597569d2c`.
- Nhánh `la-po`, worktree `/home/duckcy/work/live-assistant/.worktrees/la-po`; đã merge main fast-forward tới `c3aa3b0` trước khi làm. Worktree sạch sau commit; không gộp main, không push, không merge nhánh WIP.
- `docs/ops-runbook.md` nằm ngoài docs/spec nhưng được user/la-lead giao trực tiếp ở T4.9; chỉ tạo đúng tệp này, không sửa ops/ hoặc code của agent khác.

## Hai tệp bàn giao

1. `docs/spec/g4-trial-log.md` (88 dòng): mẫu ba ngày làm việc liền, ≥60 phút/≥30 lượt/ngày/có nhìn màn hình theo G4-01/G4-02 và L-18. Có metadata đợt thử, bảng3ngày, chi tiết từng ngày, bảng sự cố/can thiệp tay và tổng kết. Mọi kết quả để chưa ghi/chưa đánh giá, không số0 giả. Phân biệt thao tác dùng thường với thao tác cứu app, vẫn ghi mọi lần khởi động lại tay; tiền chưa biết không cộng như0. Giữ riêng độ trễ turn_final/roundtrip và số tham khảo speech_end.
2. `docs/ops-runbook.md` (103 dòng/1133 từ): nguồn ops/TEAM-UP.md, ops/watchdog-README.md, docs/decisions.md. Bảy mục: phạm vi, reboot/Herdr/team-up, quota, watchdog, model/giọng/micro, dừng/resume team, ghi nhận sau thao tác.

## Nội dung vận hành quan trọng

- Theo L-15: la-team.service đã được cho enable, không tự coi README cũ ghi chưa bật là trạng thái hiện tại; kiểm tra systemd/journal khi vận hành. Mở Herdr sau đăng nhập, team-up chờ tối đa20phút; resume đúng ID/model/effort/cờ, cần output mới. Không hứa ≤10phút từ reboot nếu Herdr chưa mở.
- Quota: ghi giờ/reset/timezone, rõ giờ thì reset+2phút, chưa rõ/thử chưa thành công chờ30phút; nghi treo20+10phút. PO thay lead chỉ điều phối, không gộp/duyệt thiết kế.
- Watchdog observe khác --notify; timer10phút, không spam prompt hoặc tạo timer thứ hai; đọc log/state tối thiểu, không raw pane.
- Model/giọng app theo L-24 ở config/config.toml; model/effort/session agent do lead giữ trong ops/sessions.json. Không đổi lẫn hai loại. Lệnh thật --config, --fake, live-assistant.service/127.0.0.1:8770 ghi đúng; chưa kiểm chứng runtime launcher/schema/service trong phần việc này.
- Micro: đúng lệnh `amixer -c 1 sset Capture 63`, kiểm bằng `amixer -c 1 sget Capture`; nêu100%/+30dB, ảnh hưởng app khác, không tự trả mỗi lần thoát. Hiện50% theo L-20; chỉ là hướng dẫn khi chủ dự án muốn trả mức cũ.
- Dừng team: tắt đúng lịch trong phiên lead; disable --now la-watchdog.timer/la-team.service rồi stop la-watchdog.service trước khi yêu cầu agent lưu WIP/handoff và thoát. Stop unit oneshot không chứng minh agent đã thoát. Xác minh enabled/name/pane/session, bảo vệ pane cá nhân/w2/la-verify disabled; Ctrl+C chỉ đúng agent đã bàn giao idle/done, tối đa2lần, cần shell thật, không kill/đóng workspace. Lead cuối, báo thiếu chứng cứ nếu chưa xác nhận toàn bộ.
- Resume sau yêu cầu chạy lại: Herdr đúng phiên, plan/apply, xác nhận output mới, enable la-team.service và enable --now la-watchdog.timer. Không tự resume khi chủ dự án vẫn yêu cầu dừng.

## Đã kiểm tra gì

- Đọc các nguồn được giao và unit/script shell hiện có; không thực thi chúng.
- Python kiểm UTF-8, khoảng trắng, bảng/code fence/link; ba dòng ngày1/2/3 đúng và đều chưa ghi/chưa đánh giá; không số0 giả trong dữ liệu.
- Kiểm đủ trường phút/lượt/sự cố/can thiệp/tiền/tổng kết, G4-01/G4-02 và mốc latency đúng.
- Kiểm tên unit/config/lệnh micro, reset+2/retry30; thứ tự stop monitor trước prompt agent, trước phím thoát, lead cuối; có lưu ý oneshot khác agent-exit và scope protected/disabled.
- Mọi lệnh trong khối bash không chứa sudo/rm/kill hàng loạt/reboot. Đây là rà nội dung, không chạy các lệnh trong runbook.
- `git diff --cached --check` trước commit và `git show --check` sau commit: đạt. Worktree sạch.
- Chưa có nhật ký ba ngày thật; chưa chạy reboot, quota-resume, watchdog notify, shutdown team, khôi phục micro hoặc launcher/service/config mới.
- Không đọc key, gọi API, cài gói, đổi micro/thiết bị/service hoặc dừng agent. API phần việc này0đ.

## Lệnh kiểm tra lại

```bash
git -C /home/duckcy/work/live-assistant/.worktrees/la-po show --check 7d0f792d25b04e2d9b74d734ae6c8ff597569d2c
git -C /home/duckcy/work/live-assistant/.worktrees/la-po show --stat 7d0f792d25b04e2d9b74d734ae6c8ff597569d2c
git -C /home/duckcy/work/live-assistant/.worktrees/la-po status --short --branch
```

## Bước tiếp theo

- Đã gửi la-lead commit T4.9 qua Herdr để review/gộp; đã đọc lại pane w1:pH, thấy nguyên thông điệp và ô nhập trống. Runbook cần người vận hành xác nhận khi thực sự chạy, không lấy kiểm tài liệu làm bằng chứng vận hành.
- Điền mẫu ngày dùng thử thật khi GĐ4 sẵn sàng; còn thiếu thì giữ chưa ghi, chưa kết luận đạt3ngày hoặc dừng toàn bộ team.
- Tôi tiếp tục nhiệm vụ được giao; không thực hiện các thao tác stop/reboot/micro chỉ vì có trong tài liệu.

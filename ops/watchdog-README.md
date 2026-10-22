# Watchdog Live Assistant — T0.2

Chạy một vòng **quan sát**, từ worktree la-qa hoặc cây chính sau khi gộp:

```bash
/bin/bash ops/watchdog.sh
```

Phải chạy trong phiên Herdr (`HERDR_ENV=1`). Script dùng đúng `herdr agent list`
và `herdr agent read <tên> --source recent-unwrapped`. Không yêu cầu `--lines`
lớn: Herdr trả `agent_not_idle` khi cần cuộn lịch sử agent đang chạy. Lần smoke
đầu đã gặp lỗi này; bản hiện tại dùng cửa sổ mặc định và smoke đã thành công.

Gốc dữ liệu mặc định là `/home/duckcy/work/live-assistant`, có thể chọn `--root`
để test trong fixture riêng. `ops/watchdog.log` là JSONL: giờ lấy từ `date -Is`,
mode, phân loại đủ 7 agent, sự kiện gửi/dự kiến gửi. Observe ghi state riêng
`ops/watchdog-observe-state.json`, không gửi prompt, không ghi `status/quota.md`.

## Phạm vi và an toàn

- Đọc `ops/sessions.json` schema v1: `agents` là object keyed tên `la-*`, field
  `pane`, `enabled` bool. Bản cũ thiếu `enabled` mặc định true.
- Chỉ xét 7 tên trong TEAM và kiểm tra pane trùng bản đăng ký trước khi đọc.
- `la-verify` luôn **chưa tham gia** ở GĐ0/1. Cấm đọc/gửi `w1:pN`, các pane riêng
  `w1:pF/pG/pK/p1G`, và toàn bộ w2, kể cả cấu hình vô tình bật. GĐ2 cần lead
  review lại chốt này khi đăng ký la-verify chính thức.
- Agent vắng hoặc pane không khớp: bị chặn, không tự mở pane hay đổi tên.
- Không đọc key, gọi API, khởi động server, checkout nhánh hoặc tự chuyển việc.
  Chỉ nhắc lead đọc handoff, xử lý cặp dự phòng và phân công theo TEAM-PLAN.
- Không lưu raw output/error của pane. State chỉ có hash, session ID, mốc giờ,
  nhãn trạng thái, thông tin reset đã parse. Không ghi khung hình/audio.
- Khóa flock tránh hai vòng chạy trùng. State ghi tạm rồi replace để tránh file
  JSON dở dang; file runtime được ignore. Không có lệnh cài/bật timer tự động.

## Phân loại và nhắc việc

`ops/quota-patterns.txt` chứa regex Python có neo đầu thông báo, dùng chung với
lead. Không dùng riêng từ `quota` vì dễ nhận nhầm code/hướng dẫn thành hết quota.
Các nhãn: đang chạy, rảnh, bị chặn, hết quota, treo, lỗi, chưa rõ, chưa tham gia.

Watchdog theo dõi đồng thời hash pane (đã bỏ một số dòng spinner/UI), mtime
status/handoff của đúng lane, HEAD refs/heads/la-<vai-trò> và agent_status Herdr.
Chỉ khi TẤT CẢ dấu hiệu không đổi >20 phút và Herdr còn working mới **nghi treo**:
hỏi một lần; 10 phút sau vẫn không có dấu hiệu mới thì báo lead xử lý. Metadata
chỉ đọc sau khi tên/pane được cho phép, không đọc nội dung status/handoff.
Quota reset vẫn cần output mới sau prompt; status/handoff/commit không đủ để
xác nhận resumed. State cũ chưa có activity snapshot được baseline lại một lần.
Đây là dấu hiệu cần kiểm tra, không khẳng định tiến trình đã chết. Thay đổi
layout, UI chưa nhận diện, output nằm ngoài cửa sổ đọc có thể làm sai dấu hiệu;
không kill/restart tự động. Phiên mới có session ID khác không kế thừa quota cũ.

Lead chưa ghi `status/lead-checks.md` >20 phút → nhắc lead; dùng timestamp ISO
trong nội dung, không lấy mtime do checkout. Lead hết quota → nhắc la-po, kèm
giới hạn chỉ điều phối, không gộp main/duyệt thiết kế. Cả hai hết quota → chỉ ghi
log chờ. Nhắc điều phối tối đa một lần/10 phút. Agent bị blocked không nhận prompt.

Quota ghi vào `status/quota.md` trong mode notify. Chỉ parse reset ISO có timezone
hoặc giờ trong ngày kèm Asia/Bangkok/Asia/Saigon/Asia/Ho_Chi_Minh/+07:00/UTC+7 khi
máy cùng offset +07:00. Theo T0.2b, giờ không ghi timezone dùng offset của máy
lúc quan sát; 3am đã qua thì lấy lần 3am kế tiếp. Thông báo có ngày chưa hiểu
(ví dụ tên tháng trong weekly limit) giữ “chưa rõ”, không tự bỏ ngày rồi đoán.
Codex `try again in 1 hour 2 minutes` nhận đơn vị day/hour/minute/second, cộng
vào lúc thấy thông báo đầu tiên; không dời reset khi đọc lại cùng thông báo.
Thông báo reset có thể ở dòng kế sau quota. Dạng không hiểu giữ “chưa rõ”; thử sau 30 phút. Reset rõ: chờ thêm 2 phút. Sau
một lần thử, chờ 30 phút trước khi thử lại, kể cả CLI lỗi. Không lặp gửi vì
readback thất bại. Chỉ xác nhận resumed ở vòng sau khi có output khác baseline
sau gửi và Herdr working, không còn tín hiệu quota; thay đổi spinner không tính.

## Kiểm tra và review

```bash
.venv/bin/python -m pytest -c tests/pytest.ini
/bin/bash -n ops/watchdog.sh
systemd-analyze --user verify ops/la-watchdog.service ops/la-watchdog.timer
```

Test offline fake Herdr: quota đúng/sai, giờ reset mơ hồ, reset +2 phút, retry
30 phút, output mới, treo 20+10 phút, không lưu dữ liệu pane, cặp lead/PO cùng
hết quota, disabled/mismatch/protected, observe không gửi prompt.
Log thật nằm ở cây chính `ops/watchdog.log`, mode observe; không giả lập quota
trên pane team và chưa thử notify thật. Việc prompt/watchdog trong systemd,
resume sau reboot và chu kỳ 10 phút chưa được chứng minh bởi unit test.

Hai file `ops/la-watchdog.service`, `ops/la-watchdog.timer` là **bản chờ review**.
Service gọi cây chính sau gộp, dùng Python hệ thống và socket Herdr hiện tại;
không cần pytest hay venv lúc chạy. Timer mỗi 10 phút, lượt đầu sau 10 phút;
không chạy bù ngay sau reboot. Sau review, lead kiểm tra PATH/socket trong unit
đúng môi trường, rồi tự link/cài các unit và bật timer. Agent la-qa chưa cài file
nào ra ngoài dự án và chưa thực hiện systemctl enable/start.

## Bổ sung T0.2b

Nhận mẫu Claude usage, 5-hour, weekly, opus và session limit; kiểm tra âm tính
với câu hướng dẫn và chuỗi code. 76 test offline pass sau bổ sung. Theo thông
báo la-lead, T0.2 đã được gộp và timer đã bật; T0.2b phải được lead review/gộp
vào cây chính thì timer mới dùng parser mới. QA không đổi unit/runtime cây chính.

## Giảm báo treo nhầm (sau L-23)

Bổ sung 7 ca: status/handoff/commit đổi khi footer đứng yên; agent_status đổi;
21 phút mọi dấu hiệu đứng yên mới hung; metadata mới không xác nhận quota resume;
không thu metadata của lane bị cấm/disabled; không đọc nội dung status/handoff.
Tổng suite QA tại lần kiểm: 106 pass. Không đổi unit/timer hoặc bật lại dịch vụ.

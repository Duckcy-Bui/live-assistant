#!/bin/bash
# Nhắc la-lead kiểm team (Q1/Q2). Thay cron trong phiên Claude cũ, vì kiro-cli không có lịch trong phiên.
# Watchdog (la-watchdog.timer) vẫn là lớp chính; script này chỉ nhắc khi status/lead-checks.md quá 12 phút chưa ghi.
# Bật (timer tạm, mất khi reboot):
#   systemd-run --user --unit=la-lead-nhac --on-calendar='*:04/10' \
#     -E HERDR_ENV=1 -E HERDR_SOCKET_PATH=$HOME/.config/herdr/herdr.sock -E PATH=$HOME/.local/bin:/usr/bin:/bin \
#     /bin/bash /home/duckcy/work/live-assistant/ops/lead-remind.sh
# Xem: systemctl --user list-timers la-lead-nhac.timer   Dừng: systemctl --user stop la-lead-nhac.timer
set -u
f=/home/duckcy/work/live-assistant/status/lead-checks.md
age=$(( $(date +%s) - $(stat -c %Y "$f") ))
[ "$age" -lt 720 ] && exit 0
exec herdr agent prompt la-lead "[nhắc $(date +%H:%M)] lead-checks.md đã $((age / 60)) phút chưa ghi: kiểm team (herdr agent list/read), giao việc/gỡ chặn, ghi 1 dòng lead-checks và commit."

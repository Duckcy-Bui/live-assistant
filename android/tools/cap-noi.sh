#!/bin/bash
# L-61 (la-voice, docs/spike/android-stt-usb.md mục 6): nối chế độ nhận dạng qua cáp.
#   1. adb reverse tcp:8771 tcp:8771 — CHỈ cổng /stt 8771, cố định; KHÔNG bao giờ reverse 8770 (/ws, /control, trang web).
#   2. Chép token /stt vào thư mục riêng của app bằng run-as, đưa qua STDIN (không nằm trong đối số dòng lệnh).
#      run-as chỉ chạy với bản debug.
# Không in token. Cần: đúng 1 máy 'device', app vn.live.assistant đã cài, máy chủ PC đang mở /stt
# ([app.usb_stt] enabled = true).
# Cách dùng: android/tools/cap-noi.sh        (nối)
#            android/tools/cap-noi.sh go     (gỡ: bỏ reverse tcp:8771 và xoá token trên điện thoại)
# Cổng không đổi được (QA review 31ed61d): đặt LA_STT_PORT khác 8771 thì thoát lỗi, không gọi adb.
set -eu
PORT=8771
if [ -n "${LA_STT_PORT:-}" ] && [ "$LA_STT_PORT" != "$PORT" ]; then
  echo "Từ chối: chế độ cáp chỉ dùng cổng $PORT (LA_STT_PORT=$LA_STT_PORT)." >&2
  exit 3
fi
ADB="${ANDROID_HOME:-$HOME/Android/Sdk}/platform-tools/adb"
TOK="${LA_STT_TOKEN:-$HOME/.config/live-assistant/stt-usb.token}"
PKG=vn.live.assistant
[ -x "$ADB" ] || { echo "Không thấy adb ở $ADB"; exit 2; }
n=$("$ADB" devices | awk 'NR>1 && $2=="device"' | wc -l)
[ "$n" -eq 1 ] || { echo "Cần đúng 1 máy ở trạng thái 'device' (đang có $n)."; exit 1; }
if [ "${1:-}" = "go" ]; then
  "$ADB" reverse --remove "tcp:8771" 2>/dev/null || true
  "$ADB" shell "run-as $PKG rm -f files/stt-usb.token" || true
  echo "Đã gỡ nối cáp (tcp:8771)."
  exit 0
fi
[ -z "${1:-}" ] || { echo "Tham số lạ: $1 (chỉ nhận 'go')."; exit 2; }
[ -f "$TOK" ] && [ ! -L "$TOK" ] || { echo "Chưa có file token $TOK: bật [app.usb_stt] trên máy chủ rồi chạy lại."; exit 1; }
[ "$(stat -c %a "$TOK")" = "600" ] || { echo "File token phải có quyền 600: $TOK"; exit 1; }
# Có trả lời HTTP (mã khác 000) tức là /stt đang nghe ở 127.0.0.1:8771; từ chối kết nối thì curl in 000.
ma=$(curl -s -m 2 -o /dev/null -w '%{http_code}' "http://127.0.0.1:8771/stt" 2>/dev/null || true)
[ -n "$ma" ] && [ "$ma" != "000" ] || { echo "Máy chủ chưa mở /stt ở 127.0.0.1:8771."; exit 1; }
"$ADB" reverse "tcp:8771" "tcp:8771" >/dev/null
"$ADB" shell "run-as $PKG sh -c 'umask 077; mkdir -p files; cat > files/stt-usb.token'" < "$TOK"
echo "Đã nối cáp: điện thoại 127.0.0.1:8771 → máy tính 127.0.0.1:8771. Gỡ: android/tools/cap-noi.sh go"

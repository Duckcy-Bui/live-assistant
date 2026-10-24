#!/bin/bash
# L-61 (la-voice, docs/spike/android-stt-usb.md mục 6): nối chế độ nhận dạng qua cáp.
#   1. adb reverse tcp:8771 tcp:8771 — chỉ cổng /stt; KHÔNG reverse 8770 (/ws, /control, trang web).
#   2. Chép token /stt vào thư mục riêng của app bằng run-as, đưa qua STDIN (không nằm trong đối số dòng lệnh).
#      run-as chỉ chạy với bản debug.
# Không in token. Cần: đúng 1 máy 'device', app vn.live.assistant đã cài, máy chủ PC đang mở /stt ([usb_stt] enabled).
# Cách dùng: android/tools/cap-noi.sh        (nối)
#            android/tools/cap-noi.sh go     (gỡ reverse và xoá token trên điện thoại)
set -eu
ADB="${ANDROID_HOME:-$HOME/Android/Sdk}/platform-tools/adb"
PORT="${LA_STT_PORT:-8771}"
TOK="${LA_STT_TOKEN:-$HOME/.config/live-assistant/stt-usb.token}"
PKG=vn.live.assistant
[ -x "$ADB" ] || { echo "Không thấy adb ở $ADB"; exit 2; }
n=$("$ADB" devices | awk 'NR>1 && $2=="device"' | wc -l)
[ "$n" -eq 1 ] || { echo "Cần đúng 1 máy ở trạng thái 'device' (đang có $n)."; exit 1; }
if [ "${1:-}" = "go" ]; then
  "$ADB" reverse --remove "tcp:$PORT" 2>/dev/null || true
  "$ADB" shell "run-as $PKG rm -f files/stt-usb.token" || true
  echo "Đã gỡ nối cáp (tcp:$PORT)."
  exit 0
fi
[ -f "$TOK" ] && [ ! -L "$TOK" ] || { echo "Chưa có file token $TOK: bật [usb_stt] trên máy chủ rồi chạy lại."; exit 1; }
[ "$(stat -c %a "$TOK")" = "600" ] || { echo "File token phải có quyền 600: $TOK"; exit 1; }
(exec 3<>"/dev/tcp/127.0.0.1/$PORT") 2>/dev/null || { echo "Máy chủ chưa mở /stt ở 127.0.0.1:$PORT."; exit 1; }
"$ADB" reverse "tcp:$PORT" "tcp:$PORT" >/dev/null
"$ADB" shell "run-as $PKG sh -c 'umask 077; mkdir -p files; cat > files/stt-usb.token'" < "$TOK"
echo "Đã nối cáp: điện thoại 127.0.0.1:$PORT → máy tính 127.0.0.1:$PORT. Gỡ: android/tools/cap-noi.sh go"

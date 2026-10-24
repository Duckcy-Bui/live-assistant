#!/bin/bash
# A2 (L-58, la-voice): đổi bộ câu TỔNG HỢP tests/fixtures/tts (manifest.json có câu gốc) sang PCM 16 kHz mono s16le
# rồi đẩy vào thư mục riêng của app trên điện thoại: Android/data/vn.live.assistant/files/a2/in/.
# KHÔNG dùng data/wer (giọng chủ dự án). Cần: ffmpeg, adb, đúng 1 máy, app đã cài và MỞ màn "A2 giọng" một lần
# (app tự tạo a2/in; thư mục do adb shell tạo thì app không ghi/đọc được — lần chạy 22:41).
# Cách dùng: android/tools/a2-day.sh [số câu tối đa, mặc định tất cả]
set -eu
GOC="$(cd "$(dirname "$(readlink -f "$0")")/../.." && pwd)"
ADB="${ANDROID_HOME:-$HOME/Android/Sdk}/platform-tools/adb"
FIX="$GOC/tests/fixtures/tts"
DICH=/sdcard/Android/data/vn.live.assistant/files/a2/in
TOI_DA="${1:-0}"
[ -x "$ADB" ] || { echo "Không thấy adb ở $ADB"; exit 2; }
n=$("$ADB" devices | awk 'NR>1 && $2=="device"' | wc -l)
[ "$n" -eq 1 ] || { echo "Cần đúng 1 máy ở trạng thái 'device' (đang có $n)."; exit 1; }
if ! "$ADB" shell "[ -d $DICH ]"; then
  echo "Chưa có $DICH: mở app 'A2 giọng' một lần (adb shell am start -n vn.live.assistant/.a2.A2Activity) rồi chạy lại."
  exit 1
fi
TAM="$(mktemp -d)"; trap 'rm -rf "$TAM"' EXIT
python3 - "$FIX/manifest.json" "$TOI_DA" > "$TAM/ds.txt" <<'PY'
import json, sys
ds = [x['file'] for x in json.load(open(sys.argv[1])) if x.get('file', '').endswith('.mp3') and x.get('text')]
n = int(sys.argv[2])
print('\n'.join(ds[:n] if n > 0 else ds))
PY
dem=0
while read -r f; do
  [ -n "$f" ] || continue
  ffmpeg -nostdin -v error -y -i "$FIX/$f" -f s16le -ac 1 -ar 16000 "$TAM/${f%.mp3}.pcm"
  dem=$((dem+1))
done < "$TAM/ds.txt"
"$ADB" shell rm -f "$DICH/*.pcm"
"$ADB" push "$TAM"/*.pcm "$DICH/" >/dev/null
echo "Đã đẩy $dem câu (.pcm 16 kHz mono) vào $DICH. Mở app 'A2 giọng', bấm nút 2."

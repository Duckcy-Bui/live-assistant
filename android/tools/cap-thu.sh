#!/bin/bash
# L-61 bài thử đường cáp trên A06 (docs/spike/android-stt-usb-thu.md). Không in token, không in chữ nhận được.
#   android/tools/cap-thu.sh day   đẩy bộ WER 30 câu (docs/spec/g2-wer-script.tsv, chỉ chữ mẫu) vào a2/in/wer-30.tsv
#   android/tools/cap-thu.sh keo   kéo a2/out/cap-30-*.jsonl mới nhất về android/a2-ket-qua/ (700) và chấm
# Nối/gỡ cáp: android/tools/cap-noi.sh / android/tools/cap-noi.sh go
set -eu
GOC="$(cd "$(dirname "$(readlink -f "$0")")/../.." && pwd)"
ADB="${ANDROID_HOME:-$HOME/Android/Sdk}/platform-tools/adb"
APP=/sdcard/Android/data/vn.live.assistant/files/a2
RA="$GOC/android/a2-ket-qua"
[ -x "$ADB" ] || { echo "Không thấy adb ở $ADB"; exit 2; }
n=$("$ADB" devices | awk 'NR>1 && $2=="device"' | wc -l)
[ "$n" -eq 1 ] || { echo "Cần đúng 1 máy ở trạng thái 'device' (đang có $n)."; exit 1; }
case "${1:-}" in
  day)
    "$ADB" shell "[ -d $APP/in ]" || { echo "Chưa có $APP/in: mở màn 'A2 giọng' một lần rồi chạy lại."; exit 1; }
    "$ADB" push "$GOC/docs/spec/g2-wer-script.tsv" "$APP/in/wer-30.tsv" >/dev/null
    echo "Đã đẩy $(($(wc -l < "$GOC/docs/spec/g2-wer-script.tsv") - 1)) câu vào $APP/in/wer-30.tsv."
    ;;
  keo)
    mkdir -p "$RA"; chmod 700 "$RA"
    moi=$("$ADB" shell "ls -t $APP/out/ 2>/dev/null" | tr -d '\r' | grep '^cap-30-.*\.jsonl$' | head -1 || true)
    [ -n "$moi" ] || { echo "Chưa có a2/out/cap-30-*.jsonl trên máy."; exit 1; }
    "$ADB" pull "$APP/out/$moi" "$RA/$moi" >/dev/null
    chmod 600 "$RA/$moi"
    cd "$GOC" && python3 android/tools/cap_wer.py "$RA/$moi"
    ;;
  *) echo "Dùng: android/tools/cap-thu.sh day | keo"; exit 2;;
esac

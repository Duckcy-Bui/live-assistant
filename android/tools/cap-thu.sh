#!/bin/bash
# L-61 bài thử đường cáp trên A06 (docs/spike/android-stt-usb-thu.md). Không in token, không in chữ nhận được.
#   android/tools/cap-thu.sh day   đẩy bộ WER 30 câu (docs/spec/g2-wer-script.tsv, chỉ chữ mẫu) vào files/a2/in/wer-30.tsv
#   android/tools/cap-thu.sh keo   kéo files/a2/out/cap-30-*.jsonl mới nhất về android/a2-ket-qua/ (700/600) và chấm
# Câu mẫu và kết quả nằm trong thư mục RIÊNG của app (bộ nhớ trong), đọc/ghi bằng run-as qua stdin/stdout, không qua
# /sdcard (QA review bbfc8dd). run-as chỉ chạy với bản debug. Nối/gỡ cáp: android/tools/cap-noi.sh / cap-noi.sh go
set -eu
GOC="$(cd "$(dirname "$(readlink -f "$0")")/../.." && pwd)"
ADB="${ANDROID_HOME:-$HOME/Android/Sdk}/platform-tools/adb"
PKG=vn.live.assistant
RA="$GOC/android/a2-ket-qua"
[ -x "$ADB" ] || { echo "Không thấy adb ở $ADB"; exit 2; }
n=$("$ADB" devices | awk 'NR>1 && $2=="device"' | wc -l)
[ "$n" -eq 1 ] || { echo "Cần đúng 1 máy ở trạng thái 'device' (đang có $n)."; exit 1; }
case "${1:-}" in
  day)
    "$ADB" shell "run-as $PKG sh -c 'umask 077; mkdir -p files/a2/in; cat > files/a2/in/wer-30.tsv'" \
      < "$GOC/docs/spec/g2-wer-script.tsv"
    echo "Đã đẩy $(($(wc -l < "$GOC/docs/spec/g2-wer-script.tsv") - 1)) câu vào files/a2/in/wer-30.tsv của app."
    ;;
  keo)
    umask 077
    mkdir -p "$RA"; chmod 700 "$RA"
    moi=$("$ADB" shell "run-as $PKG ls -t files/a2/out" 2>/dev/null | tr -d '\r' | grep -E '^cap-30-[0-9]{8}-[0-9]{6}\.jsonl$' | head -1 || true)
    [ -n "$moi" ] || { echo "Chưa có files/a2/out/cap-30-*.jsonl trong app."; exit 1; }
    dich="$RA/$moi"
    [ ! -e "$dich" ] && [ ! -L "$dich" ] || { echo "Đã có $dich: không ghi đè (xoá/chuyển đi nếu muốn kéo lại)."; exit 1; }
    set -o noclobber                 # tạo mới (umask 077 → 600); có sẵn thì lỗi
    "$ADB" exec-out run-as "$PKG" cat "files/a2/out/$moi" > "$dich"
    cd "$GOC" && python3 android/tools/cap_wer.py "$dich"
    ;;
  *) echo "Dùng: android/tools/cap-thu.sh day | keo"; exit 2;;
esac

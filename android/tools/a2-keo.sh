#!/bin/bash
# A2 (L-58, la-voice): kéo kết quả từ điện thoại về android/a2-ket-qua/ (không commit) và chấm WER bộ câu bằng đúng
# server/voice/wer.py của bản máy tính. Chỉ in số + tên file, không in chữ nhận được.
# Cách dùng: android/tools/a2-keo.sh
set -eu
GOC="$(cd "$(dirname "$(readlink -f "$0")")/../.." && pwd)"
ADB="${ANDROID_HOME:-$HOME/Android/Sdk}/platform-tools/adb"
NGUON=/sdcard/Android/data/vn.live.assistant/files/a2/out
RA="$GOC/android/a2-ket-qua"
[ -x "$ADB" ] || { echo "Không thấy adb ở $ADB"; exit 2; }
n=$("$ADB" devices | awk 'NR>1 && $2=="device"' | wc -l)
[ "$n" -eq 1 ] || { echo "Cần đúng 1 máy ở trạng thái 'device' (đang có $n)."; exit 1; }
mkdir -p "$RA"; chmod 700 "$RA"
"$ADB" pull "$NGUON/." "$RA/" >/dev/null
echo "Đã kéo về $RA:"; ls -1 "$RA"
cd "$GOC"
# bo-cau-2… (thường), bo-cau-phan-doan-…, bo-cau-bias-…, truc-tiep-… : chấm bản mới nhất của từng loại
for loai in bo-cau-2 bo-cau-phan-doan- bo-cau-bias- truc-tiep-; do
  moi=$(ls -1t "$RA"/${loai}*.jsonl 2>/dev/null | head -1 || true)
  [ -n "$moi" ] || { echo "Chưa có $loai-*.jsonl."; continue; }
  echo "== $(basename "$moi")"
  python3 android/tools/a2_wer.py "$moi" tests/fixtures/tts/manifest.json
done

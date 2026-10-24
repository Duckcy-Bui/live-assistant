#!/bin/bash
# A3 (L-58/L-59, la-frontend, lead 23:55): lấy mẫu pin/nhiệt của ĐIỆN THOẠI trong lúc chạy phiên A3. CHỈ ĐỌC qua adb:
# dumpsys battery (mức pin, nhiệt pin, đang sạc hay không), dumpsys thermalservice (mức nhiệt hệ thống 0–6) và bộ nhớ
# của riêng app vn.live.assistant (dumpsys meminfo vn.live.assistant). Không đọc app khác, không in serial/IMEI, không
# đổi cài đặt máy (không dùng "dumpsys battery unplug").
# Lưu ý: cắm USB thì máy đang sạc nên mức pin không đo được hao pin; cột sac cho biết. Muốn đo hao pin: chạy với PHUT=0
# (một mẫu), rút cáp 30 phút, cắm lại rồi chạy PHUT=0 lần nữa; nhiệt và bộ nhớ vẫn lấy mẫu được khi cắm.
# Cách dùng: android/tools/pin-30p.sh [PHUT=30] [GIAY=60]   → CSV ở android/a3-ket-qua/pin-<giờ>.csv (không commit)
set -u
PHUT="${1:-30}"
GIAY="${2:-60}"
GOC="$(cd "$(dirname "$(readlink -f "$0")")/../.." && pwd)"
ADB="${ANDROID_HOME:-$HOME/Android/Sdk}/platform-tools/adb"
APP=vn.live.assistant
RA="$GOC/android/a3-ket-qua"
[ -x "$ADB" ] || { echo "Không thấy adb ở $ADB"; exit 2; }
n=$("$ADB" devices | awk 'NR>1 && $2=="device"' | wc -l)
[ "$n" -eq 1 ] || { echo "Cần đúng 1 máy ở trạng thái 'device' (đang có $n)."; exit 1; }
mkdir -p "$RA"; chmod 700 "$RA"
CSV="$RA/pin-$(date '+%Y%m%d-%H%M%S').csv"
echo "gio,giay,pin_phan_tram,nhiet_pin_c,sac,muc_nhiet_he_thong,app_pss_kb" > "$CSV"

mau() {
  local giay="$1" bat sac nhiet pss
  bat=$("$ADB" shell dumpsys battery | tr -d '\r')
  # status 2 = đang sạc, 5 = đầy; hoặc có nguồn AC/USB/không dây
  sac=$(echo "$bat" | awk -F': ' '/^ *status:/ {s=$2} /powered: true/ {p=1} END {print ((s==2||s==5||p) ? "co" : "khong")}')
  nhiet=$("$ADB" shell dumpsys thermalservice | tr -d '\r' | awk -F': ' '/^Thermal Status:/ {print $2; exit}')
  pss=$("$ADB" shell dumpsys meminfo "$APP" | tr -d '\r' | awk '/TOTAL PSS:/ {print $3; f=1; exit} /^ *TOTAL / && !f {print $2; exit}')
  echo "$bat" | awk -F': ' -v g="$(date '+%H:%M:%S')" -v s="$giay" -v c="$sac" -v th="${nhiet:--}" -v p="${pss:--}" \
    '/^ *level:/ {l=$2} /^ *temperature:/ {t=$2/10} END {printf "%s,%s,%s,%.1f,%s,%s,%s\n", g, s, l, t, c, th, p}' | tee -a "$CSV"
}

tom_tat() {
  echo "== $CSV"
  awk -F, 'NR==2 {l0=$3} NR>1 {l1=$3; if ($4>tmax) tmax=$4; if ($5=="co") sac=1; if ($6>thmax) thmax=$6; if ($7+0>pmax) pmax=$7; n++}
    END {if (n==0) exit; printf "mẫu=%d · pin %s%% → %s%% (%+d) · nhiệt pin max %.1f °C · mức nhiệt hệ thống max %s · PSS app max %s kB\n", n, l0, l1, l1-l0, tmax, thmax, pmax;
         if (sac) print "Có lúc đang sạc: không dùng chênh lệch pin làm số hao pin."}' "$CSV"
}
trap 'tom_tat; exit 0' INT TERM

if [ "$PHUT" -eq 0 ]; then mau 0; tom_tat; exit 0; fi
t0=$(date +%s)
het=$((t0 + PHUT * 60))
while :; do
  mau $(( $(date +%s) - t0 ))
  [ "$(date +%s)" -ge "$het" ] && break
  sleep "$GIAY"
done
tom_tat

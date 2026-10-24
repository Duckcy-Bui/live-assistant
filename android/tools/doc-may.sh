#!/bin/bash
# A1 (L-58): đọc thông số điện thoại qua adb khi chủ dự án cắm máy (đã bật USB debugging và bấm "Cho phép").
# Chỉ đọc, không cài gì, không đổi cài đặt máy. Không in số IMEI/serial. Cách dùng: android/tools/doc-may.sh
set -u
ADB="${ANDROID_HOME:-$HOME/Android/Sdk}/platform-tools/adb"
[ -x "$ADB" ] || { echo "Không thấy adb ở $ADB"; exit 2; }
n=$("$ADB" devices | awk 'NR>1 && $2=="device"' | wc -l)
if [ "$n" -ne 1 ]; then
  echo "Cần đúng 1 máy ở trạng thái 'device' (đang có $n). Danh sách:"; "$ADB" devices | sed 's/^[^ \t]*/<máy>/'
  echo "Nếu thấy 'unauthorized': mở khoá điện thoại và bấm Cho phép gỡ lỗi USB."
  exit 1
fi
p() { "$ADB" shell getprop "$1" | tr -d '\r'; }
echo "Hãng:            $(p ro.product.manufacturer)"
echo "Model:           $(p ro.product.model) ($(p ro.product.device))"
echo "Android:         $(p ro.build.version.release) (API $(p ro.build.version.sdk)), bản vá $(p ro.build.version.security_patch)"
echo "One UI:          $(p ro.build.version.oneui)"
echo "ABI:             $(p ro.product.cpu.abilist)"
echo "Chip:            $(p ro.soc.manufacturer) $(p ro.soc.model) / $(p ro.board.platform)"
echo "RAM:             $("$ADB" shell cat /proc/meminfo | tr -d '\r' | awk '/MemTotal/ {printf "%.1f GB (MemTotal %s kB)", $2/1048576, $2}')"
echo "Màn hình:        $("$ADB" shell wm size | tr -d '\r' | sed 's/Physical size: //') · $("$ADB" shell wm density | tr -d '\r' | sed 's/Physical density: //') dpi"
echo "Bộ nhớ trống:    $("$ADB" shell df -h /data | tr -d '\r' | awk 'NR==2 {print $4 " trống / " $2}')"
echo "Pin:             $("$ADB" shell dumpsys battery | tr -d '\r' | awk -F': ' '/level/ {l=$2} /temperature/ {t=$2/10} END {print l "%, " t " °C"}')"
echo "TTS mặc định:    $("$ADB" shell settings get secure tts_default_synth | tr -d '\r')"
echo "Nhận dạng mặc định: $("$ADB" shell settings get secure voice_recognition_service | tr -d '\r')"

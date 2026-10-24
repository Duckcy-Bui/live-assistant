#!/bin/bash
# A4: mặc định chỉ đọc log đã có. --collect mới gọi adb, phải có slot lead và --serial.
set -eu
GOC="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
exec python3 "$GOC/android/tools/a4_xuat_log.py" "$@"

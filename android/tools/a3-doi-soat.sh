#!/usr/bin/env bash
# Offline mặc định; chỉ --apply ở go/collect mới dùng adb. Không gọi shop_usage/API/key.
set -euo pipefail
HERE="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
exec "${PYTHON:-python3}" "$HERE/a3_doi_soat.py" "$@"

#!/bin/bash
# Kiểm kê đường mạng của bản RELEASE sau R8 (lead 11:21). Dựng worktree tách ở thư mục tạm tại <commit>, CHỈ trong bản
# tách bật isMinifyEnabled cho release (R8 shrink: bỏ mã không ai gọi; -dontoptimize -dontobfuscate để không gộp/inline
# hay đổi tên lớp, nên mỗi lời gọi quy được về đúng lớp/hàm gốc; tối ưu không thêm lời gọi mạng mới), build --offline
# assembleRelease (chưa ký, không cài), rồi chạy r8_kiem_ke.py. Không sửa nhánh, không adb, không mạng.
# Cách dùng: android/tools/r8-kiem-ke.sh <commit> <thư_mục_kết_quả>
set -euo pipefail
COMMIT="${1:?commit}"; RA="${2:?thư mục kết quả}"
GOC="$(cd "$(dirname "$(readlink -f "$0")")/../.." && pwd)"
export ANDROID_HOME="${ANDROID_HOME:-$HOME/Android/Sdk}" JAVA_HOME="${JAVA_HOME:-$HOME/Android/jdk-21}"
# Thư mục tạm trong android/build/ của repo (đã gitignore), không rải ra ngoài
mkdir -p "$GOC/android/build"
TAM="$(mktemp -d "$GOC/android/build/r8-kiem-ke.XXXXXX")"; WT="$TAM/wt"
# Dọn: trả build.gradle.kts về như commit, bỏ tệp quy tắc tạm, rồi git worktree remove (không --force)
don() {
  if [ -d "$WT" ]; then
    git -C "$WT" checkout -q -- . 2>/dev/null || true
    rm -f "$WT/android/app/r8-kiem-ke.pro"
    # Gỡ không được thì GIỮ thư mục (không rm -rf để khỏi để lại worktree mồ côi trong .git/worktrees)
    if ! git -C "$GOC" worktree remove "$WT" 2>/dev/null; then
      echo "Cảnh báo: chưa gỡ được worktree tạm $WT; giữ nguyên, gỡ tay bằng git worktree remove" >&2
      return
    fi
  fi
  rm -rf "$TAM"
}
trap don EXIT
git -C "$GOC" worktree add --detach -q "$WT" "$COMMIT"
FULL="$(git -C "$WT" rev-parse HEAD)"
python3 - "$WT/android/app/build.gradle.kts" <<'PY'
import sys
p = sys.argv[1]; s = open(p).read()
a = "        release {\n            isMinifyEnabled = false\n        }"
assert s.count(a) == 1, "khong_thay_khoi_release"
s = s.replace(a, '        release {\n            isMinifyEnabled = true\n'
              '            proguardFiles(getDefaultProguardFile("proguard-android-optimize.txt"), "r8-kiem-ke.pro")\n        }')
open(p, "w").write(s)
PY
printf -- '-dontobfuscate\n-dontoptimize\n' > "$WT/android/app/r8-kiem-ke.pro"
(cd "$WT/android" && ./gradlew --no-daemon --offline -q assembleRelease -x lintVitalAnalyzeRelease 2>&1 | grep -v 'SDK XML' || true)
APK="$WT/android/app/build/outputs/apk/release/app-release-unsigned.apk"
[ -f "$APK" ] || { echo "Không build được bản release"; exit 2; }
mkdir -p "$RA"
python3 -I "$GOC/android/tools/r8_kiem_ke.py" "$APK" "$ANDROID_HOME/build-tools/35.0.0/dexdump" "$RA/r8-kiem-ke-${FULL:0:7}.json" \
  && kq=0 || kq=$?
echo "commit $FULL; apk $(stat -c %s "$APK") byte, sha256 $(sha256sum "$APK" | cut -c1-64)"
exit $kq

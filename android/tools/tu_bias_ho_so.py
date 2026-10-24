"""A2 (la-voice): in danh sách từ biasing cho nút 2c từ profiles/manifest.toml (initial_prompt của hồ sơ Code + Chung),
để kiểm TU_BIAS trong NhanDang.kt còn khớp hồ sơ. Không lấy từ bộ câu đo.

    python3 android/tools/tu_bias_ho_so.py [--kiem]
"""
import re
import sys
from pathlib import Path

try:
    import tomllib
except ImportError:  # Python < 3.11
    import tomli as tomllib

GOC = Path(__file__).resolve().parents[2]


def tu_ho_so(ho_so=('code', 'chung')) -> list[str]:
    m = tomllib.loads((GOC / 'profiles/manifest.toml').read_text(encoding='utf-8'))
    out = []
    for k in ho_so:
        for t in m['profiles'][k]['initial_prompt'].rstrip('.').split(','):
            t = t.strip()
            if t and t not in out:
                out.append(t)
    return out


if __name__ == '__main__':
    tu = tu_ho_so()
    if '--kiem' in sys.argv:
        kt = (GOC / 'android/app/src/main/java/vn/live/assistant/a2/NhanDang.kt').read_text(encoding='utf-8')
        trong_app = re.findall(r'"([^"]+)",', kt.split('val TU_BIAS = listOf(')[1].split(')')[0])
        print('KHỚP' if trong_app == tu else f'LỆCH\n app: {trong_app}\n hồ sơ: {tu}')
        sys.exit(0 if trong_app == tu else 1)
    print('\n'.join(tu))

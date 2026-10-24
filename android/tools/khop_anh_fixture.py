#!/usr/bin/env python3
"""A4 khop_anh trên 14 ảnh mẫu (assets/a4, = tests/fixtures/g2 @3c35b5a): cùng phép đo với SoAnh.kt.

Xám Rec.601 ở 320×180, khop = 1 − tỉ lệ điểm |a − b| > 0,25. In:
- cùng ảnh qua khung mô phỏng máy (FIT_CENTER 1024×576 trong 1280×576 nền đen, JPEG 90, cắt lại vùng ảnh);
- mọi cặp ảnh khác nhau, xếp theo khop giảm dần (cặp gần nhất trước).
Chỉ số, không ghi ảnh. Dùng cho QA đề xuất ngưỡng; script không chốt ngưỡng.
Chạy từ android/: <python có Pillow + numpy, vd. .venv của cây chính> tools/khop_anh_fixture.py
"""
import io
import itertools
import pathlib

import numpy as np
from PIL import Image

THU_MUC = pathlib.Path(__file__).resolve().parent.parent / "app/src/main/assets/a4"
RONG, CAO, NGUONG = 320, 180, 0.25


def xam(im):
    a = np.asarray(im.convert("RGB").resize((RONG, CAO), Image.BILINEAR), dtype=np.float32) / 255
    return 0.299 * a[..., 0] + 0.587 * a[..., 1] + 0.114 * a[..., 2]


def khop(a, b):
    return 1.0 - float(np.mean(np.abs(a - b) > NGUONG))


def qua_khung(im, rong_khung=1280, cao_khung=576):
    ty = min(rong_khung / im.width, cao_khung / im.height)
    w, h = round(im.width * ty), round(im.height * ty)
    l, t = (rong_khung - w) // 2, (cao_khung - h) // 2
    k = Image.new("RGB", (rong_khung, cao_khung))
    k.paste(im.convert("RGB").resize((w, h), Image.BILINEAR), (l, t))
    buf = io.BytesIO()
    k.save(buf, "JPEG", quality=90)
    return Image.open(io.BytesIO(buf.getvalue())).crop((l, t, l + w, t + h))


def main():
    anh = {p.stem: Image.open(p) for p in sorted(THU_MUC.glob("*.png"))}
    v = {ten: xam(im) for ten, im in anh.items()}
    print(f"{len(anh)} ảnh, {RONG}x{CAO}, nguong_lech={NGUONG}")
    print("cung_anh_qua_khung (thấp nhất trước):")
    for ten, k in sorted(((t, khop(xam(qua_khung(im)), v[t])) for t, im in anh.items()), key=lambda x: x[1]):
        print(f"  {k:.5f} {ten}")
    print("cap_khac (cao nhất trước):")
    for a, b, k in sorted(((a, b, khop(v[a], v[b])) for a, b in itertools.combinations(v, 2)), key=lambda x: -x[2]):
        print(f"  {k:.5f} {a} {b}")


if __name__ == "__main__":
    main()

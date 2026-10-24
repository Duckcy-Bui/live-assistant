#!/usr/bin/env python3
"""A3 nối (la-frontend): sinh app/src/main/assets/profiles/catalog.json từ profiles/ của repo (cùng nguồn với máy tính).

Giống cách la-brain dựng test/resources/brain/profiles-v1.json: đọc profiles/manifest.toml bằng tomllib, giữ nguyên
Markdown UTF-8, ghi sha256 từng tệp nguồn để kiểm lại. Không đọc key, không gọi mạng.
Cách dùng: python3 -I android/tools/sinh_ho_so.py [thư_mục_profiles] [tệp_ra]
"""
import hashlib
import json
import pathlib
import sys
import tomllib

goc = pathlib.Path(__file__).resolve().parents[2]
nguon = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else goc / "profiles"
ra = pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 else goc / "android/app/src/main/assets/profiles/catalog.json"

man = tomllib.loads((nguon / "manifest.toml").read_text("utf-8"))
shared_file = man["shared_system_prompt"]
specs = [{"id": k, "name": p["name"], "system_prompt": p["system_prompt"], "initial_prompt": p["initial_prompt"]}
         for k, p in man["profiles"].items()]
tep = sorted({shared_file, *(s["system_prompt"] for s in specs)})
out = {
    "default_profile": man["default_profile"],
    "shared": (nguon / shared_file).read_text("utf-8"),
    "specs": specs,
    "files": {f: (nguon / f).read_text("utf-8") for f in tep if f != shared_file},
    "sha256": {f: hashlib.sha256((nguon / f).read_bytes()).hexdigest() for f in ["manifest.toml", *tep]},
}
ra.parent.mkdir(parents=True, exist_ok=True)
ra.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", "utf-8")
print(f"{ra}: {len(specs)} hồ sơ, mặc định {out['default_profile']}")

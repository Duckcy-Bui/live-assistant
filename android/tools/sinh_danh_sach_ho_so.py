#!/usr/bin/env python3
"""A5: chỉ sinh tên/ID từ manifest cho UI; không chép system/initial prompt."""
import hashlib
import json
from pathlib import Path
import sys
import tomllib


def catalog(raw):
    manifest = tomllib.loads(raw.decode("utf-8"))
    profiles = manifest["profiles"]
    default = manifest["default_profile"]
    if type(manifest.get("version")) is not int or manifest["version"] != 1 or default not in profiles:
        raise ValueError("invalid_manifest")
    items = []
    for key, value in profiles.items():
        name = value["name"]
        if not key or not isinstance(name, str) or not name.strip():
            raise ValueError("invalid_profile")
        items.append({"id": key, "name": name})
    items.sort(key=lambda item: item["id"] != default)  # Mặc định trước, còn lại giữ thứ tự manifest.
    return dict(schema_version=1, default_profile=default,
                manifest_sha256=hashlib.sha256(raw).hexdigest(), items=items)


def main():
    source, output = map(Path, sys.argv[1:])
    result = catalog(source.read_bytes())
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()

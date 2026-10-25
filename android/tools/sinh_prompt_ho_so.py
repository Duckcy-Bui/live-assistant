#!/usr/bin/env python3
"""T6.5b: recipe PC từ byte UTF-8; không chuẩn hóa newline/Unicode, không xuất STT."""
import hashlib
import json
from pathlib import Path
import sys
import tomllib

IDS = {"code", "nestwidget", "viet-tai-lieu", "chung"}


def catalog(directory, legacy):
    root = Path(directory).resolve(strict=True)
    sources = {}

    def read(name, limit):
        if not isinstance(name, str) or not name or Path(name).is_absolute() or ".." in Path(name).parts:
            raise ValueError("invalid_profile_path")
        path = (root/name).resolve(strict=True)
        if not path.is_relative_to(root) or not path.is_file():
            raise ValueError("outside_profiles")
        with path.open("rb") as f:
            raw = f.read(limit + 1)
        if len(raw) > limit:
            raise ValueError("profile_too_large")
        sources[name] = hashlib.sha256(raw).hexdigest()
        return raw.decode("utf-8")

    manifest = tomllib.loads(read("manifest.toml", 16384))
    if type(manifest.get("version")) is not int or manifest["version"] != 1 or set(manifest["profiles"]) != IDS or manifest["default_profile"] != "chung":
        raise ValueError("invalid_manifest")
    shared = read(manifest["shared_system_prompt"], 2400).strip()
    if not shared:
        raise ValueError("empty_shared")
    items = []
    for key, spec in manifest["profiles"].items():
        name, initial = spec["name"], spec["initial_prompt"]
        if not isinstance(name, str) or not name.strip() or not isinstance(initial, str) or not initial.strip() or len(initial.encode("utf-8")) > 300:
            raise ValueError("invalid_profile")
        private = read(spec["system_prompt"], 2400).strip()
        prompt = shared + "\n\n" + private
        raw = prompt.encode("utf-8")
        if not private or len(raw) > 2400:
            raise ValueError("merged_too_large")
        items.append(dict(id=key, name=name, system_prompt=prompt, system_bytes=len(raw), system_sha256=hashlib.sha256(raw).hexdigest()))
    # Chung không được trôi khỏi prompt Android cũ. JVM kiểm thêm byte từ parser Android thật.
    old = json.loads(Path(legacy).read_bytes().decode("utf-8"))
    spec = next(s for s in old["specs"] if s["id"] == "chung")
    previous = old["shared"].strip() + "\n\n" + old["files"][spec["system_prompt"]].strip()
    if next(p["system_prompt"] for p in items if p["id"] == "chung") != previous:
        raise ValueError("legacy_chung_changed")
    return dict(schema_version=1, default_profile="chung", manifest_sha256=sources["manifest.toml"],
                sources_sha256=sources, items=items)


def main():
    source, legacy, output = map(Path, sys.argv[1:])
    result = catalog(source, legacy)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes((json.dumps(result, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))


if __name__ == "__main__":
    main()

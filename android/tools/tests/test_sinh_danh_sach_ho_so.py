"""A5 catalog UI: manifest thật là nguồn, output chỉ tên/ID; không prompt/API."""
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tomllib
import pytest

ROOT = Path(__file__).resolve().parents[3]
SPEC = importlib.util.spec_from_file_location("profile_ui_generator", ROOT/"android/tools/sinh_danh_sach_ho_so.py")
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def test_real_manifest_names_and_default_only_metadata(tmp_path):
    manifest = ROOT/"profiles/manifest.toml"
    raw = manifest.read_bytes(); source = tomllib.loads(raw.decode())
    out = tmp_path/"settings/profiles.json"
    subprocess.run([sys.executable, "-I", str(ROOT/"android/tools/sinh_danh_sach_ho_so.py"), str(manifest), str(out)], check=True)
    result = json.loads(out.read_text())
    assert result["default_profile"] == source["default_profile"]
    assert {r["id"]: r["name"] for r in result["items"]} == {k: v["name"] for k, v in source["profiles"].items()}
    assert set(result) == {"schema_version", "default_profile", "manifest_sha256", "items"}
    assert all(set(r) == {"id", "name"} for r in result["items"])
    assert "initial_prompt" not in out.read_text() and "system_prompt" not in out.read_text()


def test_changed_manifest_is_used_not_hardcoded_catalog():
    raw = b'version=1\ndefault_profile="new"\n[profiles.code]\nname="Different"\n[profiles.new]\nname="New profile"\n'
    result = MODULE.catalog(raw)
    assert result["default_profile"] == "new"
    assert result["items"] == [{"id":"new", "name":"New profile"}, {"id":"code", "name":"Different"}]


@pytest.mark.parametrize("raw", [b'version=1\ndefault_profile="missing"\n[profiles.x]\nname="X"',
    b'version=true\ndefault_profile="x"\n[profiles.x]\nname="X"',
    b'version=1\ndefault_profile="x"\n[profiles.x]\nname=" "'])
def test_invalid_manifest_does_not_create_success(raw):
    with pytest.raises(ValueError): MODULE.catalog(raw)

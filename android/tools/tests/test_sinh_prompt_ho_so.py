"""Oracle PC hiện tại, không vector lịch sử hoặc import runtime/network/key."""
import base64
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tomllib
import pytest

ROOT = Path(__file__).resolve().parents[3]


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    sys.modules[name] = m
    spec.loader.exec_module(m)
    return m


GEN = module("a5_prompt_generator", ROOT/"android/tools/sinh_prompt_ho_so.py")
PC = module("a5_prompt_pc", ROOT/"server/brain/profiles.py")
LEGACY = ROOT/"android/app/src/main/assets/profiles/catalog.json"


def test_four_real_profiles_equal_current_pc_and_pinned_bytes(tmp_path):
    out = tmp_path/"asset.json"
    subprocess.run([sys.executable, "-I", str(ROOT/"android/tools/sinh_prompt_ho_so.py"), str(ROOT/"profiles"), str(LEGACY), str(out)], check=True)
    result = json.loads(out.read_bytes())
    vectors = json.loads((ROOT/"android/app/src/test/resources/caidat/prompt-pc-24739b6c.json").read_bytes())
    assert vectors["loader_sha256"] == hashlib.sha256((ROOT/"server/brain/profiles.py").read_bytes()).hexdigest()
    assert vectors["sources_sha256"] == result["sources_sha256"]
    pc = PC.load_profiles(ROOT/"profiles")
    assert {r["id"] for r in result["items"]} == set(GEN.IDS)
    for row in result["items"]:
        expected = pc.get(row["id"]).system_prompt.encode("utf-8")
        vector = next(v for v in vectors["cases"] if v["id"] == row["id"])
        assert row["system_prompt"].encode("utf-8") == expected == base64.b64decode(vector["base64"])
        assert row["system_bytes"] == vector["bytes"] == len(expected) <= 2400
        assert row["system_sha256"] == vector["sha256"] == hashlib.sha256(expected).hexdigest()
    assert "initial_prompt" not in out.read_text() and "STT_ONLY" not in out.read_text()


def fixture(tmp_path):
    target = tmp_path/"profiles"; shutil.copytree(ROOT/"profiles", target)
    return target


@pytest.mark.parametrize("private", ["\u00a0\u0085\u001c  A\r\n e\u0301  \r\nB \u001f\u0085\u00a0", "\ufeffA\r\nB\ufeff\u00a0"])
def test_python_unicode_strip_keeps_inner_crlf_bom_and_nfd(tmp_path, private):
    target = fixture(tmp_path); (target/"code.md").write_bytes(private.encode("utf-8"))
    got = next(r["system_prompt"] for r in GEN.catalog(target, LEGACY)["items"] if r["id"] == "code")
    assert got.encode("utf-8") == PC.load_profiles(target).get("code").system_prompt.encode("utf-8")
    assert "\r\n" in got and private.strip() in got


@pytest.mark.parametrize("raw", [b" "*2400+b"X", "ấ".encode()*801, b"x"*2400, b" \r\n ", b"\xff"])
def test_raw_merged_utf8_size_empty_invalid_are_rejected(tmp_path, raw):
    target = fixture(tmp_path); (target/"code.md").write_bytes(raw)
    with pytest.raises((ValueError, UnicodeError)): GEN.catalog(target, LEGACY)
    with pytest.raises(PC.ProfileError): PC.load_profiles(target)


def test_chung_drift_blocks_build(tmp_path):
    target = fixture(tmp_path); (target/"chung.md").write_bytes(b"changed")
    with pytest.raises(ValueError, match="legacy_chung_changed"): GEN.catalog(target, LEGACY)


def test_paths_cannot_escape_profiles(tmp_path):
    target = fixture(tmp_path)
    text = (target/"manifest.toml").read_text().replace('system_prompt = "code.md"', 'system_prompt = "../fixture.md"')
    (target/"manifest.toml").write_text(text)
    with pytest.raises(ValueError): GEN.catalog(target, LEGACY)

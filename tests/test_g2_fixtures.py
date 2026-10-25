"""Kiểm tra hợp đồng bộ dữ liệu; không chấm chất lượng model."""
from server.app.tests.waits import WAIT_S
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import runpy
import struct
import subprocess

import pytest

ROOT = Path(__file__).parent / "fixtures/g2"


def load():
    return json.loads((ROOT / "cases.json").read_text())


def test_balanced_guidance_and_limit_samples():
    data = load()
    assert len(data["guidance"]) == 20
    assert Counter(c["profile"] for c in data["guidance"]) == dict.fromkeys(data["profiles"], 5)
    assert len(data["observation_limits"]) == 10
    cases = data["guidance"] + data["observation_limits"]
    assert len({c["id"] for c in cases}) == 30
    assert all(c["question"] and c["expected"] and c["setup"] and c["critical_errors"] for c in cases)


def test_all_sources_are_local_png_and_image_dimensions_are_bounded():
    data = load()
    referenced = set()
    for case in data["guidance"] + data["observation_limits"] + data["owner_turns"]:
        for key in ("image", "previous_image"):
            name = case.get(key)
            if not name:
                continue
            path = ROOT / name
            assert path.resolve().parent == ROOT.resolve()
            raw = path.read_bytes()
            assert raw[:8] == b"\x89PNG\r\n\x1a\n"
            width, height = struct.unpack(">II", raw[16:24])
            assert (width, height) == (1280, 720)
            referenced.add(path.stem)
    assert referenced == set(data["images"])


def test_owner_has_three_rounds_and_predeclared_change_oracles():
    data = load()
    turns = data["owner_turns"]
    assert len(turns) == 30 and len({c["id"] for c in turns}) == 30
    for round_number in (1, 2, 3):
        assert [c["card"] for c in turns if c["round"] == round_number] == list("ABCDEFGHIJ")
    for case in [c for c in turns if c["card"] == "H"]:
        assert case["image"] != case["previous_image"] and case["expected"]
    for case in [c for c in turns if c["card"] == "C"]:
        assert case["real_cursor_required"] and case["setup"]
    for code in ("C05", "G05"):
        case = next(c for c in data["guidance"] if c["id"] == code)
        assert case["previous_image"] != case["image"]


def test_scores_start_unmeasured_and_no_model_answer_is_injected():
    with (ROOT / "grading-template.csv").open() as file:
        rows = list(csv.DictReader(file))
    assert len(rows) == 30
    for row in rows:
        assert row["status"] == "chưa đo"
        assert not any(row[k] for k in ("actual_answer", "guidance_correct", "observation_limit_correct", "critical_error", "reviewer", "evidence"))


def test_image_hashes_match_manifest_pin():
    for line in (ROOT / "SHA256SUMS").read_text().splitlines():
        digest, name = line.split("  ")
        assert (ROOT / name).resolve().parent == ROOT.resolve()
        assert hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == digest


@pytest.fixture(scope="module")
def mono_glyphs():
    # Đọc đúng font generator đang dùng; run_path không gọi main/sinh lại ảnh.
    generator = runpy.run_path(str(ROOT / "build_fixtures.py"))
    font = Path(generator["MONO"])
    assert font.is_file(), f"Thiếu font mono: {font}"
    charset = subprocess.run(
        ["fc-query", "--format=%{charset}", str(font)],
        check=True, capture_output=True, text=True, timeout=WAIT_S,
    ).stdout
    assert charset.strip(), f"Không đọc được glyph của {font}"
    covered = set()
    for interval in charset.split():
        bounds = interval.split("-")
        covered.update(range(int(bounds[0], 16), int(bounds[-1], 16) + 1))
    return covered


@pytest.mark.parametrize(
    "name,line_number,line",
    [(name, number, line)
     for name, spec in load()["images"].items()
     if spec["kind"] in {"terminal", "table"}
     for number, line in enumerate(spec["lines"], 1)],
    ids=[f"{name}:line-{number}"
         for name, spec in load()["images"].items()
         if spec["kind"] in {"terminal", "table"}
         for number, _ in enumerate(spec["lines"], 1)],
)
def test_mono_font_has_glyph_for_every_line(mono_glyphs, name, line_number, line):
    missing = sorted({char for char in line if ord(char) not in mono_glyphs})
    assert not missing, (
        f"{name}, dòng {line_number}: thiếu glyph "
        + ", ".join(f"{char!r} U+{ord(char):04X}" for char in missing)
    )


def test_viewer_does_not_load_answers_and_missing_frame_is_not_a_placeholder():
    viewer = (ROOT / "viewer.html").read_text()
    assert "cases.json" not in viewer and "expected" not in viewer and "owner-turns" not in viewer
    assert next(c for c in load()["observation_limits"] if c["id"] == "L01")["image"] is None

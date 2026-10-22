"""Cấu trúc/đáp án/render-pins fixture observe, không chạy model."""
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import struct

from server.brain.observe_policy import ObservePolicy
from server.brain.observe_prompt import parse_decision

ROOT=Path(__file__).parent/'fixtures/observe'


def test_40_cases_balanced_5_speak_5_silent_per_profile_and_unrun():
    data=json.loads((ROOT/'cases.json').read_text())
    assert data['status']=='UNRUN' and len(data['cases'])==40
    assert len({c['id'] for c in data['cases']})==40
    for profile in data['profiles']:
        rows=[c for c in data['cases'] if c['profile']==profile]
        assert Counter(c['expected']['quyet_dinh'] for c in rows)=={'noi':5,'im':5}
        for c in rows:
            assert parse_decision(json.dumps(c['expected'],ensure_ascii=False),ObservePolicy())
            assert c['reason'] and c['critical_errors']
            assert c['must_include'] if c['expected']['quyet_dinh']=='noi' else not c['must_include']


def test_images_are_local_bounded_png_with_baselines_not_model_answers():
    data=json.loads((ROOT/'cases.json').read_text())
    names=set()
    for c in data['cases']:
        for key in ('previous_image','image'):
            p=ROOT/c[key]
            assert p.resolve().parent==ROOT.resolve()
            raw=p.read_bytes()
            assert raw[:8]==b'\x89PNG\r\n\x1a\n'
            assert struct.unpack('>II',raw[16:24])==(1280,720)
            names.add(p.name)
        assert c['previous_image']!=c['image']
        assert c['setup']['initial_baseline_calls_model'] is False
        assert c['setup']['duoc_goi_y'] is False
    assert len(names)==44
    viewer=(ROOT/'viewer.html').read_text()
    assert 'cases.json' not in viewer and 'expected' not in viewer and 'grading' not in viewer


def test_grading_template_has_no_invented_model_result_or_scores():
    with (ROOT/'grading-template.csv').open() as f: rows=list(csv.DictReader(f))
    assert len(rows)==40
    for r in rows:
        assert r['status']=='chưa đo'
        assert not any(r[k] for k in ('actual_json','decision_correct','sentence_useful','critical_error',
                                      'error_or_timeout','evidence','reviewer'))


def test_all_asset_hashes_match_the_frozen_inputs():
    for line in (ROOT/'SHA256SUMS').read_text().splitlines():
        digest,name=line.split('  ')
        p=ROOT/name
        assert p.resolve().parent==ROOT.resolve()
        assert hashlib.sha256(p.read_bytes()).hexdigest()==digest

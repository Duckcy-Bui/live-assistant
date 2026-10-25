"""Probe reviewer: chỉ fixture PC/source đã ghim, không adb/API/ghi input."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
from unittest.mock import patch

import pytest

SCRIPT=Path(__file__).resolve().parents[1]/'pin_nhiet_report.py'
spec=importlib.util.spec_from_file_location('frontend_pin_pc_review',SCRIPT)
P=importlib.util.module_from_spec(spec); spec.loader.exec_module(P)


def sample(at,level=80,**other):
    return dict(schema_version=2,elapsed_ms=at,wall_ms=1_800_000_000_000+at,
        level=level,temperature=312,plugged=0,thermal_status=0,**other)


def encoded(rows):
    return ('\n'.join(json.dumps(r) for r in rows)+'\n').encode()


def test_real_kotlin_serializer_fixture_consumes_without_transform():
    source=Path(__file__).with_name('pin-time-11820f87')/'kotlin-schema2.jsonl'
    raw=source.read_bytes(); report=P.analyze_file(source)
    assert report['sha256']==hashlib.sha256(raw).hexdigest()
    assert report['observed_duration_s']==120
    assert report['battery']['drop_pp_per_hour']==60
    assert report['temperature_c']['p90']==32.4
    assert report['wall_clock_backwards']==[dict(line=3,delta_ms=-60_001)]


def test_reader_does_not_use_stat_mtime_or_write_input(tmp_path):
    data=encoded([sample(0),sample(60_000,79)])
    path=tmp_path/'pin-1-fake99hours.jsonl'; path.write_bytes(data)
    real_open=os.open; calls=[]
    def readonly(path,flags,*args,**kwargs):
        assert not flags & (os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND)
        calls.append(flags); return real_open(path,flags,*args,**kwargs)
    def no_metadata(*args,**kwargs):
        raise AssertionError('filename metadata must not supply time')
    with patch.object(P.os,'open',side_effect=readonly), patch.object(P.os,'stat',side_effect=no_metadata):
        first=P.analyze_file(path)
    os.utime(path,(1,2)); renamed=path.with_name('pin-999999999999-1min.jsonl'); path.rename(renamed)
    assert P.analyze_file(renamed)==first
    assert renamed.read_bytes()==data and calls


@pytest.mark.parametrize('bad',[None,True,-1,1.5,2**63])
def test_invalid_elapsed_never_becomes_duration_or_rate(bad):
    middle=sample(60_000,79); middle['elapsed_ms']=bad
    report=P.summarize(*P.parse_rows(encoded([sample(0),middle,sample(120_000,78)])))
    assert report['observed_duration_s'] is None
    assert report['battery']['drop_pp_per_hour'] is None
    assert report['gaps'] and report['issues']


def test_gap_cutoff_boundary_and_wall_independence():
    a=P.summarize(*P.parse_rows(encoded([sample(0),sample(90_000,79)])))
    b=P.summarize(*P.parse_rows(encoded([sample(0),sample(90_001,79)])))
    assert a['observed_duration_s']==90 and a['battery']['drop_pp_per_hour']==40
    assert b['observed_duration_s'] is None and b['battery']['drop_pp_per_hour'] is None


def test_invalid_wall_remains_flagged_while_elapsed_metric_stays_independent(tmp_path):
    # PC contract phục hồi field thành null+issue; không gọi file này là hợp lệ hoàn toàn.
    row=sample(60_000,79);row['wall_ms']=None
    path=tmp_path/'partial.jsonl'; path.write_bytes(encoded([sample(0),row]))
    report=P.report_files([path]); assert report['has_issues']
    result=report['files'][0]
    assert result['wall_ms_last'] is None and result['issues']==[dict(line=2,code='invalid_field',field='wall_ms')]
    assert result['observed_duration_s']==60 and result['battery']['drop_pp_per_hour']==60

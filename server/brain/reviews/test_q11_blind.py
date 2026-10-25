import gzip,json,stat
from pathlib import Path
import pytest
from server.brain.reviews import export_q11_blind as M

HERE=Path(__file__).parent;ROOT=HERE.parents[2]
RAW=gzip.decompress((HERE/'q11-run5-20261025/result.json.gz').read_bytes());R=json.loads(RAW)


def test_packet_is_blind_and_original_answers_segments_history(tmp_path):
    private=tmp_path/'private.json';out=tmp_path/'packet'
    packet=M.export(RAW,ROOT,out,private);mapping=json.loads(private.read_bytes())
    forbidden={'arm','order','pair','timing','stream_id','system_sha256','prompt_sha256',
        'max_tokens','cache_prefix_sha256','cost','vnd','at_ms','t_ms','t_mono_ns','stop_reason',
        'output_tokens','started_at','finished_at','B2','BCH'}
    def walk(v):
        if isinstance(v,dict):
            assert not forbidden.intersection(v)
            for x in v.values():walk(x)
        elif isinstance(v,list):
            for x in v:walk(x)
        elif isinstance(v,str):assert v not in ('B2','BCH')
    walk(packet)
    assert len(packet['cases'])==21 and sum(c['cohort']=='common_20' for c in packet['cases'])==20
    assert [c['case_id'] for c in packet['cases'] if c['cohort']=='C04_separate']==['C04']
    rows={(r['case_id'],r['arm']):r for r in R['results']}
    mappings={p['case_id']:p for p in mapping['pairs'].values()}
    for c in packet['cases']:
        for label in M.LABELS:
            original=rows[(c['case_id'],mappings[c['case_id']][label])]
            assert c[label]['answer']==original['answer']
            assert c[label]['stt']==original['stt']
            assert c[label]['actual_setup']==original['actual_setup']
            assert all(v is None for v in c[label]['grades'].values())
            events=[e for batch in R['telemetry'] for e in batch['events'] if e.get('session_id')==original['session_id'] and e.get('turn_id')==original['turn']]
            first=next(e for e in events if e['ev']=='segment' and not e.get('skipped_empty') and e['t_ms']==original['timing']['first_sentence_ready_ms'])
            assert c[label]['first_segment']['say']==first['say']
            assert [h['answer'] for h in c[label]['history_context']]==[p.get('answer') for p in R['prelude_results'] if p['session_id']==original['session_id']]
    assert stat.S_IMODE(private.stat().st_mode)==0o600
    assert M.sha(private.read_bytes())==packet['mapping_commitment_sha256']
    for name,v in packet['fixture_png_sources'].items():
        assert (out/v['path']).read_bytes()==(ROOT/'tests/fixtures/g2'/name).read_bytes()
    before={str(p.relative_to(out)):p.read_bytes() for p in out.rglob('*') if p.is_file()}
    M.export(RAW,ROOT,out,private)
    assert before=={str(p.relative_to(out)):p.read_bytes() for p in out.rglob('*') if p.is_file()}


def test_mapping_never_public_and_source_cannot_be_changed(tmp_path):
    out=tmp_path/'packet';private=tmp_path/'map.json'
    with pytest.raises(ValueError,match='outside_packet'):M.export(RAW,ROOT,out,out/'mapping.json')
    M.export(RAW,ROOT,out,private)
    m=json.loads(private.read_bytes());m['report_sha256']='0'*64;private.write_bytes(M.encoded(m))
    with pytest.raises(ValueError,match='mapping_source_mismatch'):M.export(RAW,ROOT,out,private)


def test_packet_not_missing_pair_or_duplicate(tmp_path):
    r=json.loads(RAW);r['results'].pop()
    with pytest.raises(ValueError,match='cohort_not_21_pairs'):M.export(M.encoded(r),ROOT,tmp_path/'p',tmp_path/'m')
    r=json.loads(RAW);r['results'].append(r['results'][0])
    with pytest.raises(ValueError,match='cohort_not_21_pairs'):M.export(M.encoded(r),ROOT,tmp_path/'p',tmp_path/'m')


def test_bad_mapping_permissions_rejected(tmp_path):
    private=tmp_path/'map';out=tmp_path/'packet';M.export(RAW,ROOT,out,private)
    private.chmod(0o644)
    with pytest.raises(ValueError,match='mapping_file_invalid'):M.export(RAW,ROOT,out,private)

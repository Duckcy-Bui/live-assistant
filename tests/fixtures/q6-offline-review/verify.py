"""Đối chiếu Q6 chỉ đọc; không mở WAV, model, key hay socket.

Raw có chữ chỉ dùng trong RAM để kiểm phép chấm; stdout/JSON chỉ số và hash.
"""
import collections
import hashlib
import json
import math
import os
from pathlib import Path
import stat
import sys
import tomllib

ROOT = Path(sys.argv[1]).resolve()
assert ROOT.name == 'laqa-q6-2e1b970'
sys.path.insert(0, str(ROOT))
sys.dont_write_bytecode = True
BLOCKED = []


def audit(event, args):
    if event.startswith('socket.') or event == 'subprocess.Popen':
        BLOCKED.append(event)
        raise RuntimeError('offline_only')
    if event == 'open' and isinstance(args[0], (str, bytes, os.PathLike)):
        p = os.fsdecode(args[0])
        if p.endswith(('.wav', '.key')) or '/shopaikey/' in p or p.endswith('stt-usb.token'):
            BLOCKED.append('private_audio_or_secret')
            raise RuntimeError('no_audio_or_secret')


sys.addaudithook(audit)
from server.voice.wer import load_tsv, load_profiles, score, normalize, tech_terms, misheard_terms


def sha(data):
    return hashlib.sha256(data).hexdigest()


def private_bytes(path):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        s = os.fstat(fd)
        assert stat.S_ISREG(s.st_mode) and s.st_nlink == 1
        assert s.st_uid == os.getuid() and stat.S_IMODE(s.st_mode) == 0o600
        with os.fdopen(fd, 'rb', closefd=False) as f:
            return f.read()
    finally:
        os.close(fd)


P = ROOT / 'docs/spike/q6-offline-20261025'
qbytes = (P / 'q6-4arm.json').read_bytes()
q = json.loads(qbytes)
diag = json.loads((P / 'diagnostic-derived.json').read_bytes())
post = json.loads((P / 'post-clean.json').read_bytes())
assert sha(qbytes) == post['report_sha256'] == 'df1d736b774ddeed3938157af2910abc08383bf933f5cc9e00fbe0b7c2334c4b'
assert sha((ROOT / 'server/voice/spike/q6_multi_replay.py').read_bytes()) == 'aa022d0982c0474cad33fc490d67f7c0d2aac782bdc3fd5cf0a2ddee00e27640'
items = load_tsv(ROOT / 'docs/spec/g2-wer-script.tsv')
profiles = load_profiles(ROOT / 'profiles/manifest.toml')
by_id = {it.id: it for it in items}
ids = [f'W{i:02d}' for i in range(1, 31)]
assert list(by_id) == ids and sum(len(normalize(it.reference)) for it in items) == 379
terms = sorted({t for p in profiles.values() for t in p.terms})
assert profiles['nestwidget'].terms == ['NestWidget', 'Brand Context', 'Outfy', 'Shot']
assert q['complete'] is True and q['api_vnd'] == 0
assert q['arms'] == ['current', 'hotwords', 'short', 'no_prompt']
assert q['deleted_cases'] == ids and len(q['rows']) == 120


def aggregate(rows):
    out = {k: sum(r[k] for r in rows) for k in ('n', 's', 'd', 'i', 'errors')}
    assert out['errors'] == out['s'] + out['d'] + out['i']
    out.update(samples=len(rows), wer=out['errors'] / out['n'],
               rejected=dict(collections.Counter(r['rejected'] for r in rows if r['rejected'])))
    out['terms'] = {t: dict(n=sum(t in r['terms'] for r in rows),
                           missed=sum(t in r['missed'] for r in rows),
                           ids=[r['id'] for r in rows if t in r['missed']])
                    for t in sorted({t for r in rows for t in r['terms']})}
    return out


base_fields = {'alignment_error_positions', 'arm', 'd', 'errors', 'i', 'id', 'missed',
               'n', 'profile', 'rejected', 's', 'terms'}
extra_fields = {'audio_ms', 'avg_logprob', 'compression_ratio', 'no_speech_prob', 'rule', 'stt_ms'}
for r in q['baseline_rows'] + q['rows']:
    assert set(r) == base_fields | (extra_fields if r['arm'] != 'original_wire' else set())
    it = by_id[r['id']]
    assert r['profile'] == it.profile and r['n'] == len(normalize(it.reference))
    assert all(type(r[k]) is int and r[k] >= 0 for k in ('n', 's', 'd', 'i', 'errors'))
    assert r['errors'] == r['s'] + r['d'] + r['i']
    assert r['terms'] == tech_terms(it.reference, terms) and set(r['missed']) <= set(r['terms'])
    assert all(type(i) is int and i >= 0 for i in r['alignment_error_positions'])
    if r['rejected']:
        assert r['s'] == r['i'] == 0 and r['d'] == r['n']

profile_cells = {}
for arm, expected_errors in zip(q['arms'], (38, 38, 49, 77)):
    rows = [r for r in q['rows'] if r['arm'] == arm]
    assert len(rows) == 30 and {r['id'] for r in rows} == set(ids)
    assert aggregate(rows) == q['summary'][arm]['overall']
    assert aggregate(rows)['errors'] == expected_errors
    profile_cells[arm] = {}
    for profile in profiles:
        subset = [r for r in rows if r['profile'] == profile]
        assert aggregate(subset) == q['summary'][arm]['by_profile'][profile]
        profile_cells[arm][profile] = {k: aggregate(subset)[k] for k in ('n', 's', 'd', 'i', 'errors')}
assert aggregate(q['baseline_rows']) == q['baseline_summary']
assert q['baseline_summary']['errors'] == 40
for index, case in enumerate(ids):
    arms = q['arms'][index % 4:] + q['arms'][:index % 4]
    assert [(r['id'], r['arm']) for r in q['rows'][index*4:index*4+4]] == [(case,a) for a in arms]
assert [r['id'] for r in q['rows'] if r['rejected']] == ['W15', 'W28']
assert all(r['n'] == 13 for r in q['rows'] if r['rejected'])

base = Path('/home/duckcy/.local/share/live-assistant/cap-30-20261025-utgv2oyp')
raw_path = Path('/home/duckcy/work/live-assistant/android/a2-ket-qua/cap-30-20261025-085711.jsonl')
inputs = {'raw': private_bytes(raw_path), 'audio_manifest': private_bytes(base/'audio-manifest.json'),
          'config': private_bytes(base/'config.toml'),
          'reference': (ROOT/'docs/spec/g2-wer-script.tsv').read_bytes(),
          'manifest': (ROOT/'profiles/manifest.toml').read_bytes()}
assert {k: sha(v) for k,v in inputs.items()} == q['input_sha256']
raw = [json.loads(line) for line in inputs['raw'].splitlines()]
assert len(raw) == 30 and {r['id'] for r in raw} == set(ids)
raw = {r['id']: r for r in raw}
for it, r in zip(items, q['baseline_rows']):
    wire = raw[it.id]
    assert wire['loai'] == 'final' and wire['profile'] == it.profile
    assert wire['record_test_requested'] is wire['record_test_armed'] is True
    sc = score(it.reference, wire['text'])
    assert {k: getattr(sc,k) for k in ('n','s','d','i','errors')} == {k:r[k] for k in ('n','s','d','i','errors')}
    assert r['alignment_error_positions'] == [i for i, op in enumerate(sc.ops) if op[0] != 'ok']
    assert r['missed'] == misheard_terms(it.reference, wire['text'], terms)

glossary = sorted({t for r in diag['code_nest_rows'] for t in r['public_glossary']})
assert len(glossary) == 16 and diag['full_glossary_is_UNRUN'] is True
diag_fields = {'id','profile','n','s','d','i','public_glossary','missed_public_glossary',
               'error_ops','reference_tech_sub_del','by','co_tieng_ms','gui_ngay_ms'}
for r in diag['code_nest_rows']:
    assert set(r) == diag_fields
    it = by_id[r['id']]; wire = raw[it.id]
    sc = score(it.reference, wire['text'])
    assert r['public_glossary'] == tech_terms(it.reference, glossary) or set(r['public_glossary']) == set(tech_terms(it.reference, glossary))
    assert set(r['missed_public_glossary']) == set(misheard_terms(it.reference, wire['text'], glossary))
    ref = normalize(it.reference); covered = set()
    for term in r['public_glossary']:
        ts = normalize(term)
        for i in range(len(ref)-len(ts)+1):
            if ref[i:i+len(ts)] == ts: covered.update(range(i, i+len(ts)))
    pos = 0; ops = []; tech_errors = 0
    for op, a, b in sc.ops:
        if op != 'ok': ops.append({'op':op,'reference_index':pos if a is not None else None})
        if op in ('sub','del') and pos in covered: tech_errors += 1
        if a is not None: pos += 1
    assert ops == r['error_ops'] and tech_errors == r['reference_tech_sub_del']
nest = [r for r in diag['code_nest_rows'] if r['profile']=='nestwidget']
assert sum(r['reference_tech_sub_del'] for r in nest)==11
assert sum(r['i'] for r in nest)==4 and sum(r['s']+r['d'] for r in nest)-11==5
assert all(r['original_stt_source']=='early' and r['duration_ms']>r['original_stt_audio_ms'] and r['clip_fraction']==0 for r in q['audio_metrics'])
assert all(len([r for r in q['audio_metrics'] if r['id']==case])==1 for case in ids)
changed = [case for case in ids if next(r for r in q['rows'] if r['id']==case and r['arm']=='current')['errors'] != next(r for r in q['baseline_rows'] if r['id']==case)['errors']]
assert changed == ['W09','W20']

# Chỉ list tên thư mục, không khởi tạo AudioStore (records() tự cleanup).
cfg = tomllib.loads(inputs['config'].decode())
audio_path = Path(cfg['voice']['cable_recording']['directory'])
fd = os.open(audio_path, os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
try:
    assert stat.S_IMODE(os.fstat(fd).st_mode)==0o700
    names = os.listdir(fd)
finally: os.close(fd)
manifest = json.loads(inputs['audio_manifest'])
assert len(manifest['records'])==30
owned_names = {r[k] for r in manifest['records'] for k in ('wav_file','metadata_file')}
assert not owned_names.intersection(names) and not any(n.endswith(('.wav','.json')) for n in names)
assert post['remaining_audio_files']==0 and post['wav_deleted']==post['metadata_deleted']==30
assert post['scored_decodes']==120 and post['warmup_decodes']==0
result = dict(status='PASS', peer_report='2e1b97087d92538072301ce875a9fc8763a18099',
              source='3710188fd602ec641918b2bd88cd9af3e464e500', report_sha256=sha(qbytes),
              input_pins=q['input_sha256'], baseline=dict(s=25,d=10,i=5,n=379,errors=40),
              arm_errors={a:q['summary'][a]['overall']['errors'] for a in q['arms']},
              profile_cells=profile_cells, rows_checked=120, baseline_rows_checked=30,
              glossary_terms=16, glossary_runtime_test='UNRUN', tech_errors=11,
              actual_directory_entries=len(names), manifest_files_absent=len(owned_names),
              audio_read=False, no_asr_replay=True, blocked_attempts=BLOCKED)
assert not BLOCKED
print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))

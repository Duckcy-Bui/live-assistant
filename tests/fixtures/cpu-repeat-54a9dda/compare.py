"""So node/outcome và thời gian; subtest không cộng trùng thời gian parent."""
import codecs, gzip, hashlib, json
from collections import Counter, defaultdict
from pathlib import Path

OWN = Path(__file__).resolve().parents[3]
RAW = OWN / '.scratch/cpu-repeat-54a9dda'
OUT = OWN / 'bench/results/cpu-repeat-54a9dda'
OUT.mkdir(parents=True, exist_ok=True)
summary = json.loads((RAW/'summary.json').read_text())
nodes = {}
dynamic_ids = {}
def identity(node):
    prefix='server/app/tests/test_protocol.py::test_goi_sai_bi_tu_choi['
    if not node.startswith(prefix): return node
    packet, code=node[len(prefix):-1].rsplit('-',1)
    packet=codecs.escape_decode(packet.encode('ascii'))[0]
    # Chỉ test này: 6/8 packet được tạo lúc collect bằng now_ms().
    # Xoá đúng 8 byte timestamp header, giữ mọi byte khác và mã mong đợi.
    stable=packet if len(packet)<16 else packet[:8]+bytes(8)+packet[16:]
    result=prefix+'packet_sha256='+hashlib.sha256(stable).hexdigest()+','+code+']'
    dynamic_ids[node]=result
    return result
for rec in summary:
    stem = f'r{rec["round"]}-{rec["suite"]}'
    cases = defaultdict(lambda: {'phases': [], 'subtests': []})
    for line in (RAW/(stem+'.jsonl')).read_text().splitlines():
        event = json.loads(line)
        row = cases[identity(event['nodeid'])]
        if event['report_type'] == 'SubTestReport':
            row['subtests'].append([event['subtest'], event['outcome']])
        else:
            row['phases'].append({k: event[k] for k in ('when', 'outcome', 'seconds')})
    for row in cases.values():
        outcomes = [p['outcome'] for p in row['phases']]
        suboutcomes = [s[1] for s in row['subtests']]
        row['outcome'] = ('failed' if 'failed' in outcomes+suboutcomes else
                          'skipped' if 'skipped' in outcomes else 'passed')
        row['seconds'] = sum(p['seconds'] for p in row['phases'])
        row['call_seconds'] = sum(p['seconds'] for p in row['phases'] if p['when']=='call')
    nodes[(rec['round'], rec['suite'])] = cases
slow, changed, subchanged = [], [], []
for suite in sorted({x['suite'] for x in summary}):
    a, b = nodes[(1, suite)], nodes[(2, suite)]
    for node in sorted(a.keys() | b.keys()):
        rows = [a.get(node), b.get(node)]
        entry = {'suite': suite, 'nodeid': node,
                 'outcomes': [r['outcome'] if r else 'MISSING' for r in rows],
                 'seconds': [round(r['seconds'], 6) if r else None for r in rows],
                 'call_seconds': [round(r['call_seconds'], 6) if r else None for r in rows]}
        if any(r and r['seconds'] > 10 for r in rows): slow.append(entry)
        if entry['outcomes'][0] != entry['outcomes'][1]: changed.append(entry)
        if all(rows):
            subcounts=[dict(Counter(s[1] for s in r['subtests'])) for r in rows]
            if subcounts[0] != subcounts[1]:
                subchanged.append(entry | {'outcome_counts': subcounts})
result = {'revision': '54a9dda3070b8e7e30738b7ee75e4461a23e262f',
          'threshold_seconds': 10, 'threshold_basis': 'setup+call+teardown; excludes nested subtest time',
          'suites': summary, 'node_counts': {f'r{k[0]}-{k[1]}': len(v) for k,v in nodes.items()},
          'dynamic_id_policy': 'Only test_protocol malformed-packet timestamp bytes [8:16]; all other bytes+expected error retained as SHA256',
          'dynamic_raw_ids': len(dynamic_ids), 'dynamic_stable_ids': len(set(dynamic_ids.values())),
          'slow_tests': sorted(slow, key=lambda r:max(x or 0 for x in r['seconds']), reverse=True),
          'changed_results': changed, 'changed_subtests': subchanged}
(OUT/'comparison.json').write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n')
manifest = {}
for path in sorted(RAW.iterdir()):
    if path.suffix not in ('.json', '.jsonl', '.txt', '.xml'): continue
    raw = path.read_bytes()
    dest = OUT/(path.name+'.gz')
    dest.write_bytes(gzip.compress(raw, mtime=0))
    manifest[dest.name] = {'sha256': hashlib.sha256(dest.read_bytes()).hexdigest(),
                           'raw_sha256': hashlib.sha256(raw).hexdigest(), 'raw_bytes': len(raw)}
(OUT/'SHA256.json').write_text(json.dumps(manifest, indent=2)+'\n')
print(json.dumps({k:v for k,v in result.items() if k not in ('suites',)}, ensure_ascii=False, indent=2))

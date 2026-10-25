"""Offline Q8 evidence and independently randomized P/Q/R packet. No runtime imports."""
import argparse
import csv
from decimal import Decimal
import gzip
import json
import os
from pathlib import Path
import secrets
from .analyze_t570_run3 import join, blind_row, dist, sha, encoded, write

ARMS = ('B', 'BC', 'BCH')


def analyze(report):
    rows = {(r['pair'], r['arm']): r for r in report['results']}
    if len(rows) != len(report['results']):
        raise ValueError('duplicate_pair_arm')
    pairs, joins = [], {}
    for p in report['plan']['pairs']:
        pair = {k: p[k] for k in ('pair', 'case_id', 'suite', 'mode')}
        selected = {a: rows[(p['pair'], a)] for a in ARMS}
        pair.update(statuses={a: r['status'] for a, r in selected.items()}, metrics={}, confounds=[])
        for a, row in selected.items():
            j = join(row, report)
            joins[(p['pair'], a)] = j
            if j is None:
                continue
            t = row['timing']
            pair['metrics'][a] = {**j['metrics'],
                'header_ms': j['end']['header_ms'],
                'final_to_stt_ms': t['stt_done_ms'] - t['turn_final_ms'],
                'stt_wait_ms': t.get('stt_wait_ms'),
                'segment_to_tts_ms': t['tts_first_byte_ms'] - t['first_sentence_ready_ms']}
        pair['excluded'] = None if len(pair['metrics']) == 3 else 'FAILED_or_UNRUN'
        if not pair['excluded']:
            for k in ('stt', 'actual_setup'):
                if any(selected[a].get(k) != selected['B'].get(k) for a in ARMS):
                    pair['confounds'].append(k + '_mismatch')
            for k in ('model', 'image_sha256', 'history_sha256', 'prompt_sha256', 'system_sha256'):
                if len({joins[(p['pair'], a)]['payload'][k] for a in ARMS}) != 1:
                    pair['confounds'].append(k + '_mismatch')
        pairs.append(pair)
    groups = {}
    for cohort in ('all_DONE', 'matched_provenance'):
        groups[cohort] = {}
        for suite in ('all', 'guidance', 'limits'):
            planned = [p for p in pairs if suite == 'all' or p['suite'] == suite]
            used = [p for p in planned if not p['excluded'] and (cohort == 'all_DONE' or not p['confounds'])]
            g = {'planned': len(planned), 'n': len(used),
                 'excluded_case_ids': [p['case_id'] for p in planned if p not in used]}
            metrics = list(used[0]['metrics']['B']) if used else []
            for a in ARMS:
                g[a] = {m: dist([p['metrics'][a][m] for p in used if p['metrics'][a][m] is not None]) for m in metrics}
                g[a]['tts_proxy_le_3500'] = {'passed': sum(p['metrics'][a]['final_to_tts_ms'] <= 3500 for p in used), 'n': len(used)}
            for later, earlier in (('BC','B'), ('BCH','BC'), ('BCH','B')):
                g[later+'_minus_'+earlier] = {m: dist([p['metrics'][later][m] - p['metrics'][earlier][m]
                    for p in used if p['metrics'][later][m] is not None and p['metrics'][earlier][m] is not None]) for m in metrics}
            groups[cohort][suite] = g
    ends = [e for e in report['attempt_trace'] if e['type'] == 'attempt_end']
    if len({e['attempt_id'] for e in ends}) != len(ends):
        raise ValueError('duplicate_attempt_end')
    scored_ids = {j['end']['attempt_id'] for j in joins.values() if j}
    cache = {}
    for a in ARMS:
        cache[a] = {}
        for cohort in ('all_payloads', 'scored'):
            es = [e for e in ends if e['arm'] == a and (cohort == 'all_payloads' or e['attempt_id'] in scored_ids)]
            if any(not isinstance(e.get('usage'), dict) or any(type(e['usage'].get(k)) is not int for k in
                ('input_tokens','output_tokens','cache_read_tokens','cache_write_tokens')) for e in es):
                raise ValueError('usage_missing')
            cache[a][cohort] = {'requests': len(es), 'read_requests': sum(e['usage']['cache_read_tokens'] > 0 for e in es),
                'write_requests': sum(e['usage']['cache_write_tokens'] > 0 for e in es),
                **{k: sum(e['usage'][k] for e in es) for k in ('input_tokens','output_tokens','cache_read_tokens','cache_write_tokens')}}
    costs = {a: str(sum((Decimal(report['ledger_requests'][rid]['vnd']) for rid, arm in report['budget_state']['owners'].items() if arm == a), Decimal(0))) for a in ARMS}
    if sum(map(Decimal,costs.values())) != sum((Decimal(r['vnd']) for r in report['ledger_requests'].values()),Decimal(0)):
        raise ValueError('unowned_ledger_cost')
    hints = {a: {'scored': sum(r['arm']==a for r in rows.values()),
        'used_true': sum(r['arm']==a and r['timing'].get('stt_hint_used') is True for r in rows.values()),
        'source_counts': {s: sum(r['arm']==a and r['timing'].get('stt_source')==s for r in rows.values())
            for s in sorted({r['timing'].get('stt_source') for r in rows.values() if r['timing'].get('stt_source') is not None})}} for a in ARMS}
    return {'pairs':pairs,'groups':groups,'cache':cache,'cost_vnd':costs,'hint':hints,
        'quality':'UNASSESSED','device_roundtrip_ms':None,'playback_simulated':True,
        'method':'p50 median; p90 nearest-rank; paired signed differences; all scored key'}, joins


def private_mapping(path, report_sha, pairs):
    if not path.exists():
        value = {'schema':1,'report_sha256':report_sha,'nonce':secrets.token_hex(32),'pairs':{}}
        rng = secrets.SystemRandom()
        for p in pairs:
            order=list(ARMS);rng.shuffle(order)
            value['pairs'][str(p['pair'])]={'case_id':p['case_id'],**dict(zip(('P','Q','R'),order))}
        fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
        with os.fdopen(fd,'wb') as f:
            f.write(encoded(value));f.flush();os.fsync(f.fileno())
    raw=path.read_bytes();value=json.loads(raw)
    if value['report_sha256']!=report_sha or set(value['pairs'])!={str(p['pair']) for p in pairs}:
        raise ValueError('mapping_source_mismatch')
    for p in pairs:
        v=value['pairs'][str(p['pair'])]
        if v['case_id']!=p['case_id'] or {v[k] for k in ('P','Q','R')}!=set(ARMS):
            raise ValueError('invalid_mapping')
    return value,sha(raw)


def export(raw, root, out, private):
    report=json.loads(raw);analysis,joins=analyze(report);out.mkdir(exist_ok=True)
    write(out/'latency-cache-cost.json',analysis)
    rows={(r['pair'],r['arm']):r for r in report['results']}
    with (out/'latency.csv').open('w',newline='') as f:
        fields=['pair','case_id','suite','arm','status','excluded','confounds',*next(iter(analysis['pairs']))['metrics']['B']]
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader()
        for p in analysis['pairs']:
            for a in ARMS:
                w.writerow({**{k:p[k] for k in ('pair','case_id','suite')},'arm':a,'status':p['statuses'][a],
                    'excluded':p['excluded'],'confounds':';'.join(p['confounds']),**p['metrics'].get(a,{})})
    mp,commitment=private_mapping(private,sha(raw),report['plan']['pairs'])
    cases_raw=(root/'tests/fixtures/g2/cases.json').read_bytes();cases=json.loads(cases_raw)
    cases={c['id']:c for c in cases['guidance']+cases['observation_limits']}
    rubric=root/'docs/spec/t5.70-quality-rubric.md'
    packet={'schema':1,'task':'Q8 blinded quality','report_sha256':sha(raw),'plan_sha256':report['plan']['sha256'],
        'mapping_commitment_sha256':commitment,'rubric_commit':'d69eefc3192556b0ecae5920a5a497afa5107cc1',
        'rubric_sha256':sha(rubric.read_bytes()),'cases_sha256':sha(cases_raw),
        'scores_locked':False,'quality':'UNASSESSED','cases':[]}
    for p in sorted(report['plan']['pairs'],key=lambda p:p['case_id']):
        c=cases[p['case_id']];item={k:p[k] for k in ('case_id','suite','mode','profile','question','setup')}
        for k in ('expected','must_include','critical_errors'):item[k]=c.get(k,[])
        for label in ('P','Q','R'):
            a=mp['pairs'][str(p['pair'])][label]
            item[label]=blind_row(rows[(p['pair'],a)],joins[(p['pair'],a)],report)
        packet['cases'].append(item)
    blind=out/'blind';blind.mkdir(exist_ok=True);images=blind/'images';images.mkdir(exist_ok=True)
    names=set()
    for c in packet['cases']:
        for label in ('P','Q','R'):
            r=c[label];names.add(r.get('image'))
            names.update(h.get('image') for h in r['history_context'])
            names.update((r.get('actual_setup') or {}).get(k) for k in ('last_frame_image','local_image'))
    packet['fixture_png_sources']={}
    for name in sorted(names-{None}):
        if Path(name).name!=name:raise ValueError('fixture_image_name_invalid')
        b=(root/'tests/fixtures/g2'/name).read_bytes();(images/name).write_bytes(b)
        packet['fixture_png_sources'][name]={'path':'images/'+name,'sha256':sha(b)}
    (blind/'rubric.md').write_bytes(rubric.read_bytes());write(blind/'packet.json',packet)
    md=['# Q8 — chấm mù P/Q/R','',
        '20 bộ ba: 10 guidance + 10 limits, đều phím. Chấm từng ý theo rubric ghim d69eefc; không suy đạt bộ guidance20 từ mẫu guidance10.',
        'P/Q/R đảo độc lập mỗi ca; không có ý nghĩa xuyên ca. Không mở raw/latency/map trước khi khóa điểm SHA.',
        'Chấm ý/critical/case_pass, hữu ích đoạn đầu, nhãn-số-đơn vị bị cắt, câu cụt và D05 hẹp/chặt. Ngữ điệu chưa nghe = null.',
        'Đây là chữ/ảnh fixture; giữ nguyên STT và lịch sử từng đáp án. Các ô grades=null chưa được chấm.',
        f'Mapping SHA256: `{commitment}`','']
    for c in packet['cases']:
        md += [f"## {c['case_id']} — {c['profile']}",f"Câu hỏi: {c['question']}",f"Ý chuẩn: {c['expected']}",f"Setup: {c['setup']}",'']
        for label in ('P','Q','R'):
            md += ['### '+label,'```json',json.dumps(c[label],ensure_ascii=False,indent=2),'```','']
    (blind/'packet.md').write_text('\n'.join(md)+'\n')
    write(blind/'commitment.json',{'mapping_sha256':commitment,'packet_sha256':sha((blind/'packet.json').read_bytes()),
        'report_sha256':sha(raw),'release_only_after_PO_score_SHA':True})
    return analysis,packet

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--report-gz',type=Path,required=True);p.add_argument('--root',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True);p.add_argument('--private-map',type=Path,required=True);a=p.parse_args()
    export(gzip.decompress(a.report_gz.read_bytes()),a.root,a.output,a.private_map)

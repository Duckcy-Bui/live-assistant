"""Tính lại metadata/tiền từ raw ghim; không đọc hội thoại để ghi lại, không HTTP/provider."""
from pathlib import Path
from decimal import Decimal
from statistics import median,quantiles
import json,hashlib,gzip,subprocess,sqlite3,tomllib
from contextlib import closing

MAIN=Path('/home/duckcy/work/live-assistant')
OWN=MAIN/'.worktrees/la-qa'
PIN='65854e5131086b3b1326459fc664d181978def70'
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
    doc=json.loads(subprocess.check_output(['git','show',PIN+':server/brain/reviews/Q11-NO-HEADER-EVIDENCE.json'],cwd=OWN))
    files=doc['artifacts']
    assert len(files)==12 and all(sha((MAIN/p).read_bytes())==h for p,h in files.items())
    body_keys=[(r['run'],r['arm'],r['case_id']) for r in doc['selected']]
    assert len(body_keys)==len(set(body_keys))==13
    runs={}
    for label in ('Q8','Q11-2','Q11-3','Q11-4'):
        paths=[p for p in files if '/result' in p and (('q8-' in p) if label=='Q8' else 'q11-run'+label[-1]+'-' in p)]
        assert len(paths)==1,(label,paths)
        result=json.loads((MAIN/paths[0]).read_bytes())
        ends={e['attempt_id']:e for e in result['attempt_trace'] if e['type']=='attempt_end'}
        selected=[r for r in doc['selected'] if r['run']==label]
        for r in selected:
            e=ends[r['attempt_id']]
            for key in ('outcome','elapsed_ms','header_ms','ttft_ms','usage','output_bytes','effective_header_timeout_s'):
                assert e[key]==r[key],(label,r['attempt_id'],key)
            if e['outcome']=='header_timeout':
                assert e['discard_reason']=='first_text_timeout' and e['collect_header'] is True
                assert e['effective_header_timeout_s']==30 and 30000<e['elapsed_ms']<30100
                assert all(e[k] is None for k in ('header_ms','ttft_ms','usage','stop_reason','finish_reason'))
                assert r['tcp_connected'] is r['tls_complete'] is r['body_sent'] is r['http_status'] is None
        headers=[e['header_ms'] for e in ends.values() if e['header_ms'] is not None]
        percentiles=None if not headers else dict(p50=median(headers),p90=quantiles(headers,n=10,method='inclusive')[8])
        if percentiles:
            assert all(abs(v-doc['runs'][label]['headers_ms'][k])<1e-9 for k,v in percentiles.items())
        f=result['financial_finalization']
        runs[label]=dict(attempts=len(ends),headers_ms=percentiles,unknown_count=f['unknown_count'],unknown_vnd=f['unknown_vnd'],ledger_vnd=f['ledger_vnd'],shop_vnd=f['shop_delta_vnd'],no_header_attempts=[rid for rid,e in ends.items() if e['outcome']=='header_timeout'])
    assert runs['Q8']['attempts']==72 and runs['Q8']['unknown_count']==0
    q11=[runs[k] for k in ('Q11-2','Q11-3','Q11-4')]
    unknown=sum((Decimal(r['unknown_vnd']) for r in q11),Decimal(0))
    ledger=sum((Decimal(r['ledger_vnd']) for r in q11),Decimal(0))
    shop=sum((Decimal(r['shop_vnd']) for r in q11),Decimal(0))
    assert unknown==Decimal('71.88593750') and ledger==Decimal('120.89106250')
    assert ledger-unknown==Decimal('49.00512500')
    assert abs(shop-Decimal('61.3015'))<Decimal('0.000000001')
    d02=[r for r in doc['selected'] if r['arm']=='BCH' and r['case_id']=='D02']
    assert len(d02)==4 and len({r['body_sha256_derived'] for r in d02})==1
    assert {r['body_bytes_derived'] for r in d02}=={80581}
    assert [(r['run'],r['outcome']) for r in d02]==[('Q8','complete'),('Q11-2','complete'),('Q11-3','header_timeout'),('Q11-4','header_timeout')]
    # Ledger read-only: verify the three unknown reservations were not silently reduced.
    cfg=tomllib.loads((MAIN/'config/config.toml').read_text())
    ledger_path=Path(cfg['cost']['ledger_path']).expanduser()
    if not ledger_path.is_absolute():ledger_path=MAIN/ledger_path
    wanted={rid:Decimal(r['unknown_vnd']) for r in q11 for rid in r['no_header_attempts']}
    with closing(sqlite3.connect(ledger_path.resolve().as_uri()+'?mode=ro',uri=True)) as conn:
        conn.execute('PRAGMA query_only=ON')
        observed={}
        for rid,amount in wanted.items():
            row=conn.execute('SELECT status,amount,reserved FROM requests WHERE id=?',(rid,)).fetchone()
            assert row is not None and row[0]=='unknown' and Decimal(row[1])==Decimal(row[2])==amount
            observed[rid]=dict(status=row[0],amount_vnd=row[1],reserved_vnd=row[2])
    return dict(verdict='PASS_OFFLINE_AUDIT',pin=PIN,artifact_sha256=files,unique_selected_bodies=13,runs=runs,
        d02_bch_derived_body_sha256=d02[0]['body_sha256_derived'],d02_bch_body_bytes=80581,
        q11_totals_vnd=dict(shop=str(shop),ledger=str(ledger),unknown_retained=str(unknown),known=str(ledger-unknown)),
        readonly_ledger_confirmed_unknown=observed,tcp_tls_body_sent_per_attempt='UNMEASURED',
        attribution_to_shop='UNPROVEN',qa_GET_POST_key_GPU_ADB=False)
if __name__=='__main__':print(json.dumps(main(),ensure_ascii=False,indent=2))

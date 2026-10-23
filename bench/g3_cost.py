"""T5.41: ước tính H/I, chuẩn bị phiên >=30 phút, chốt tiền offline sau shutdown."""
import argparse
import asyncio
import hashlib
import json
import math
from pathlib import Path
import time
import tomllib

ROOT = Path(__file__).resolve().parents[1]


def finite(value):
    return type(value) in (int, float) and math.isfinite(value)


def session_plan():
    cases = json.loads((ROOT / 'tests/fixtures/g2/cases.json').read_text())['guidance']
    return dict(mode='PREPARED_NOT_RUN', duration_s=1800, interval_s=15,
                target_asked_per_hour=240, target_vnd_per_hour=7000, max_run_vnd=3500,
                audio_source='coral', jpeg_quality=90, sessions=1,
                cycle=[c['id'] for c in cases], max_target_turns=120,
                observe=False, memory=False, requires='GO API+GPU riêng; một key/một lần chạy')


def historical_projection(root=ROOT, turns_per_hour=240):
    if not finite(turns_per_hour) or turns_per_hour <= 0:
        raise ValueError('Nhịp hỏi phải dương hữu hạn')
    sources = {}
    def load(relative):
        raw = (root / relative).read_bytes()
        sources[relative] = hashlib.sha256(raw).hexdigest()
        return json.loads(raw)
    recost = load('server/brain/t4.96-recost-h-20261023.json')
    groups = []
    for name, prefix in (('H', 't4.94-H'), ('I', 't4.99-I')):
        asked = 0
        elapsed = shop = ledger = unknown = 0.0
        for suite in ('guidance', 'limits'):
            run = load(f'bench/results/{prefix}-{suite}-20261023.json')
            final = load(f'bench/results/{prefix}-{suite}-20261023-usage-final-diff.json')
            rows = run['results'] + run['prelude_results']
            keys = {(r['session_id'], r['turn']) for r in rows
                    if r.get('case_started_ms') is not None and not r.get('no_target_turn')}
            if len(keys) != len(rows):
                raise ValueError('Bộ H/I cần đủ lượt/prelude, không bỏ mẫu lỗi khỏi mẫu số')
            asked += len(keys)
            elapsed += run['session_elapsed_s']
            shop += final['shop_delta_vnd']
            ledger += (float(recost['runs'][suite]['projected_ledger_vnd']) if name == 'H'
                       else final['ledger_delta_vnd'])
            unknown += final['ledger_unknown_delta_vnd']
        groups.append(dict(source=name, asked_including_preludes=asked, source_active_s=elapsed,
                           shop_vnd=shop, ledger_all_in_vnd=ledger, unknown_vnd=unknown,
                           vnd_per_asked=shop/asked, projected_shop_vnd_h=shop/asked*turns_per_hour,
                           projected_ledger_all_in_vnd_h=ledger/asked*turns_per_hour,
                           observed_wall_shop_vnd_h=shop/elapsed*3600,
                           projected_shop_30min_vnd=shop/asked*turns_per_hour/2,
                           with_auxiliary_caps_shop_vnd_h=shop/asked*turns_per_hour+600))
    config_raw = (root / 'config/config.toml').read_bytes()
    sources['config/config.toml'] = hashlib.sha256(config_raw).hexdigest()
    policy = tomllib.loads(config_raw.decode())['brain']['policy']
    return dict(schema_version=1, mode='OFFLINE_ESTIMATE', acceptance='UNASSESSED',
                turns_per_hour=turns_per_hour, sources_sha256=sources, groups=groups,
                historical_max_output_tokens=160, current_max_output_tokens=policy['max_output_tokens'],
                limitations=['H/I dùng nhiều phiên và lịch sử ngắn, không phải phiên30phút.',
                             'Giữ tiền hedge, bản bỏ, fallback TTS, reserve/unknown; H đổi giá riêng theo T4.96.',
                             'Không nhân tổng tiền theo tỉ lệ token cap; cần đo lại config đã pin.',
                             '600đ/h là trần observe400+memory200 khi bật, nằm trong7000, không phải số đã đo.'])


def assess_session(run, before, after, drain, cleanup):
    """Không GET, không mở ledger; after phải được chụp sau cleanup của server."""
    from datetime import datetime
    def stamp(snapshot):
        return datetime.fromisoformat(snapshot['at']).timestamp()*1000
    start, end = run['active_started_ms'], run['active_stopped_ms']
    if not all(finite(v) for v in (start, end)) or end <= start:
        raise ValueError('Cửa sổ active không hợp lệ')
    duration = (end-start)/1000
    rows = run['results'] + run['prelude_results']
    asked = sum(r.get('case_started_ms') is not None and not r.get('no_target_turn') for r in rows)
    if not all(finite(s.get('vnd')) for s in (before, after)) or after['vnd'] < before['vnd']:
        raise ValueError('Counter shop không hợp lệ')
    delta = after['vnd']-before['vnd']
    if not all(finite(s['ledger'].get(k)) for s in (before,after) for k in ('total_vnd','unknown_vnd')):
        raise ValueError('Ledger thiếu số hợp lệ')
    ledger = after['ledger']['total_vnd']-before['ledger']['total_vnd']
    unknown = after['ledger']['unknown_vnd']-before['ledger']['unknown_vnd']
    if not finite(ledger) or not finite(unknown) or ledger < 0:
        raise ValueError('Delta ledger không hợp lệ')
    keys = [(r.get('session_id'),r.get('turn')) for r in rows]
    gates = dict(duration_30min=duration >= 1800,
                 one_session=len(run['session_ids']) == 1,
                 row_sessions_match={s for s,t in keys} == set(run['session_ids']),
                 one_connection=len(run.get('connections', [])) == 1,
                 unique_asked=len(set(keys)) == len(keys) and all(s and type(t) is int for s,t in keys),
                 density_240ph=asked*3600/duration >= 240,
                 no_runner_error=not any(run.get(k) for k in ('error','cleanup_error','connection_closed_early','stopped',
                                                             'ack_callback_errors','health_not_ready')),
                 all_answers_acked=bool(rows) and all(not r.get('error') and bool(r.get('answer')) and
                     type(r.get('sentences_total')) is int and r['sentences_total']>0 and
                     r.get('seg_status') == ['played']*r['sentences_total'] for r in rows),
                 snapshots_cover_active=stamp(before) <= start < end <= stamp(cleanup) <= stamp(after),
                 same_day=before['ledger']['day'] == after['ledger']['day'],
                 drained=drain.get('pending_attempts') == [] and
                     isinstance(drain.get('ledger_statuses'),list) and bool(drain['ledger_statuses']) and
                     not any(r[0]=='reserved' and r[1] for r in drain.get('ledger_statuses', [])),
                 server_clean=cleanup.get('all_clear') is True,
                 exclusive_key=run.get('exclusive_paid_grant') is True)
    return dict(mode='POST_SHUTDOWN_REVIEW', acceptance='UNASSESSED', active_s=duration,
                asked=asked, asked_per_hour=asked*3600/duration, shop_delta_vnd=delta,
                ledger_all_in_delta_vnd=ledger, unknown_delta_vnd=unknown,
                shop_vnd_h=delta*3600/duration, ledger_all_in_vnd_h=ledger*3600/duration,
                within_7000_shop=delta*3600/duration <= 7000,
                within_7000_ledger_all_in=ledger*3600/duration <= 7000,
                accounting_within_10pct=(abs(ledger-delta) <= delta*.1) if delta>0 else ledger==0,
                gates=gates, eligible_continuous=all(gates.values()),
                note='Không nới mẫu số bằng startup/drain/shutdown; không bỏ unknown để ép đạt.')


async def run_session(out, *, before, revision, max_run_vnd, duration_s=1800,
                      interval_s=15, clock=time.monotonic, sleeper=asyncio.sleep, shop_snapshotter=None, grant=None):
    """Chỉ CLI --execute sau GO; trong test inject clock, socket, shop snapshot."""
    if not all(finite(v) for v in (duration_s,interval_s,max_run_vnd)) or duration_s < 1800 or not 0 < interval_s <= 15 or not 0 < max_run_vnd <= 3500:
        raise ValueError('Cần >=1800s, interval<=15s, cap<=3500đ')
    from bench import live_selftest as live
    if shop_snapshotter is None:
        from server.voice.spike.shop_usage import snapshot
        shop_snapshotter = snapshot
    out = Path(out).resolve()
    if not out.is_relative_to(ROOT) or out.exists():
        raise ValueError('Output phải mới trong project')
    plan = session_plan()
    cycle = [(cid, 'key') for cid in plan['cycle']]
    cache = live.preload_audio(cycle, 'coral')
    balance = live.spent()
    if balance['total_vnd'] >= 20000:
        raise ValueError('Đã chạm trần ngày')
    guard = live.ShopGuard(before, max_run_vnd, shop_snapshotter)
    report = dict(schema_version=1, mode='controlled_live_fixture', acceptance='UNASSESSED',
        server_revision_declared=revision, exclusive_paid_grant=bool(grant), grant=grant, plan=plan,
        results=[],prelude_results=[],session_ids=[],connections=[],cost_events=[],
        health_not_ready=[],connection_closed_early=False,microphone_packets_sent=0,ack_callback_errors=[],
        ledger_before=balance,shop_usage_before=before,active_started_ms=None,active_stopped_ms=None)
    out.parent.mkdir(parents=True,exist_ok=True)
    with out.open('x') as file: file.write('{}\n')
    def save():
        live.apply_cost_evidence(report)
        report.update(ledger_after=live.spent(),shop_usage_after=guard.current,
                      shop_delta_run_vnd=guard.delta_vnd,shop_gets_after_cases=guard.calls,
                      financial_finalization='PENDING_POST_SHUTDOWN_SNAPSHOT_AND_DIFF')
        out.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    def admitted():
        now = live.spent()
        return (now['day']==balance['day'] and now['total_vnd']<20000 and
                now['total_vnd']-balance['total_vnd']<max_run_vnd and guard.delta_vnd<max_run_vnd)
    async def after_case(row):
        ok = await guard.after_case(row)
        # Cấm ghép hai ngày, kể cả counter shop là cộng dồn và chưa bị lùi.
        if ok and (guard.current.get('ledger') or {}).get('day') != balance['day']:
            row['error']='shop_day_changed';ok=False
        save()
        return ok
    try:
        async with live.page_connection(report) as connection:
            started = clock()
            report['active_started_ms']=live.P.now_ms()
            try:
                index=0
                while clock()-started < duration_s:
                    if not admitted():
                        report['stopped']='budget_or_day_changed';break
                    cid,_=cycle[index%len(cycle)];index+=1
                    case_start=clock()
                    try:
                        row=await live.run_guidance_case(connection,live.CASES[cid],'key',report,
                            audio_source='coral',audio_cache=cache,admitted=admitted,
                            after_prelude=after_case,jpeg_quality=90)
                    except (TimeoutError,ConnectionError) as error:
                        row=dict(id=cid,mode='key',error=type(error).__name__,case_started_ms=live.P.now_ms())
                    report['results'].append(row)
                    ok=await after_case(row) if not row.get('no_target_turn') else False
                    if row.get('error') or not ok:
                        report['stopped']=row.get('error') or 'shop_guard';break
                    await sleeper(min(max(0,interval_s-(clock()-case_start)),
                                      max(0,duration_s-(clock()-started))))
            finally:
                report['active_stopped_ms']=live.P.now_ms()
                report['active_s']=clock()-started
    except (TimeoutError,ConnectionError) as error:
        report['error']=type(error).__name__
    finally:
        save()
    return report


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode',choices=('plan','project','execute','assess'))
    parser.add_argument('--out',type=Path)
    parser.add_argument('--before',type=Path);parser.add_argument('--after',type=Path)
    parser.add_argument('--run',type=Path);parser.add_argument('--drain',type=Path)
    parser.add_argument('--cleanup',type=Path);parser.add_argument('--server-revision')
    parser.add_argument('--go-api-gpu');parser.add_argument('--max-run-vnd',type=float,default=3500)
    args=parser.parse_args()
    def read(path):
        if path is None: parser.error('Thiếu file đầu vào')
        return json.loads(path.read_text())
    if args.mode=='execute':
        if not(args.go_api_gpu and args.out and args.server_revision and args.before):
            parser.error('Execute cần GO API+GPU mới, output, revision và usage before')
        asyncio.run(run_session(args.out,before=read(args.before),revision=args.server_revision,
                                max_run_vnd=args.max_run_vnd,grant=args.go_api_gpu));return
    result=(session_plan() if args.mode=='plan' else historical_projection() if args.mode=='project' else
            assess_session(read(args.run),read(args.before),read(args.after),read(args.drain),read(args.cleanup)))
    text=json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+'\n'
    if args.out:
        with args.out.open('x') as file:file.write(text)
    else:print(text,end='')


if __name__=='__main__':main()

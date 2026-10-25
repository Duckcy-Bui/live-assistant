"""T5.70: điều phối qua cổng inject, chuẩn bị offline; import không gọi API."""
import argparse
import asyncio
import json
from pathlib import Path

from .t570_provider_policy import POLICY as PROVIDER_ERROR_POLICY
from .bench_t478 import exclusive_json, Journal, now
from .t570_plan import build_plan, canonical, digest, verify_pins
from .t570_study import validate_study, conditions, warmups


def drain_clean(snapshot):
    return (snapshot.get('pending_ids') == [] and snapshot.get('reserved_count') == 0
            and snapshot.get('reserved_vnd') == 0 and not snapshot.get('engine_pending')
            and not snapshot.get('speech_pending') and not snapshot.get('draft_pending')
            and not snapshot.get('voice_pending'))


def delivery_failure(row):
    if row.get('error') or row.get('interrupted') or row.get('dropped') or not row.get('answer'):
        return 'delivery_error'
    if row.get('received_audio_samples', 0) <= 0:
        return 'no_audio'
    statuses = row.get('seg_status')
    if not statuses or any(status != 'played' for status in statuses):
        return 'speech_not_confirmed'
    timing = row.get('timing') or {}
    if any(timing.get(k) is None for k in ('turn_final_ms', 'llm_first_text_ms',
                                          'first_sentence_ready_ms', 'tts_first_byte_ms')):
        return 'missing_timing'
    return None


class FixtureTelemetry:
    """Thu theo stream: chỉ chữ fixture, không ghi vào log sản phẩm."""
    def __init__(self, arm, case, stop):
        self.arm, self.case, self.stop = arm, case, stop
        self.rows, self.streams = [], {}

    def __call__(self, event):
        kind = event.get('ev')
        if kind not in {'stream_start', 'delta', 'cut', 'segment', 'end', 'cancel', 'promote', 'flush'}:
            self.stop('telemetry_event_missing')
            return
        if any(event.get(k) is None for k in ('stream_id', 'turn_id', 't_ms', 't_mono_ns')):
            self.stop('telemetry_identity_missing')
            return
        sid = event['stream_id']
        stream = self.streams.setdefault(sid, {'text': '', 'seq': 0})
        safe = {k: event[k] for k in ('ev', 'stream_id', 'turn_id', 't_ms', 't_mono_ns',
            'seg', 'reason', 'raw', 'say', 'raw_len', 'skipped_empty', 'buf_len',
            'first_sentence_ready_ms', 'prefetch', 'promoted', 'info', 'piece', 'cut_index',
            'emitted_index', 'session_id', 'revision', 'winner_attempt_id') if k in event}
        safe.update(arm=self.arm, case_id=self.case)
        if kind == 'delta':
            text = event.get('text')
            if not isinstance(text, str):
                self.stop('telemetry_delta_text_missing')
                return
            if event.get('offset') != len(stream['text']) or event.get('len') != len(text):
                self.stop('telemetry_delta_offset_mismatch')
                return
            start = len(stream['text']); stream['text'] += text; stream['seq'] += 1
            safe.update(seq=stream['seq'], text=text, offset=start, len=len(text),
                        unicode_chars=len(text), utf8_bytes=len(text.encode()),
                        start=start, end=len(stream['text']))
        if kind == 'segment':
            if not isinstance(event.get('raw'), str) or not isinstance(event.get('say'), str):
                self.stop('telemetry_segment_missing')
                return
            safe.update(chars_before_for_tts=len(event['raw']), chars_after_for_tts=len(event['say']),
                        last_char_before_for_tts=event['raw'][-1:] or None,
                        last_char_after_for_tts=event['say'][-1:] or None)
        self.rows.append(safe)

    def artifact(self):
        return {'events': self.rows, 'raw_answers': {sid: {'text': s['text'], 'sha256': digest(s['text'].encode())}
                                                   for sid, s in self.streams.items()}}


class QACaseDriver:
    """Dùng lại setup QA. binding là cổng của harness.

    binding.select(pair, arm, catalog, ledger, collector): chọn factory
    trước kết nối mới, không nhận system prompt từ trang.
    binding.drain(): chờ LLM+TTS của mọi phiên trong arm.
    binding.validate_fixture(row): kiểm nguồn/setup/telemetry.
    Lỗi tiền hoặc phát tiếng phải gọi budget.stop ngay khi phát hiện.
    """
    def __init__(self, api, limits, binding, audio_cache):
        self.api, self.limits, self.binding, self.audio_cache = api, limits, binding, audio_cache
        self.offline_fixture = False

    async def select(self, pair, arm, catalog, ledger, collector):
        await self.binding.select(pair, arm, catalog, ledger, collector)

    async def drain(self):
        return await self.binding.drain()

    def validate_fixture(self, row):
        return self.binding.validate_fixture(row)

    async def run(self, pair, report, after_prelude, admitted):
        case = self.api.CASES[pair['case_id']]
        kw = dict(audio_source='coral', audio_cache=self.audio_cache, jpeg_quality=90,
                  after_prelude=after_prelude, admitted=admitted)
        if pair['suite'] == 'limits':
            return await self.limits.run_limit_case(self.api, case, pair['mode'], report, **kw)
        async with self.api.page_connection(report) as conn:
            return await self.api.run_guidance_case(conn, case, pair['mode'], report, **kw)


async def execute(plan, catalogs, budget, driver, usage, *, output, fence, expected_plan, go_ref):
    """Cổng inject: không tự dựng client HTTP, máy chủ hoặc model.

    Binding thật phải được review/ghim riêng trước GO. CLI bên dưới
    chỉ lập kế hoạch, chưa mở đường chạy trả tiền khi binding này còn thiếu.
    """
    unsigned = {k: v for k, v in plan.items() if k != 'sha256'}
    if not go_ref.strip() or digest(canonical(unsigned)) != expected_plan or plan.get('sha256') != expected_plan:
        raise ValueError('GO_or_plan_mismatch')
    study=validate_study(plan)
    if set(catalogs)!=set(conditions(plan)) or tuple(budget.arms)!=tuple(conditions(plan)):
        raise ValueError('condition_binding_changed')
    if canonical(plan.get('provider_error_policy')) != canonical(PROVIDER_ERROR_POLICY):
        raise ValueError('provider_error_policy_not_pinned')
    if budget.run_cap > plan['max_run_vnd'] or budget.arm_cap > plan['max_arm_vnd']:
        raise ValueError('cap_mismatch')
    if not getattr(driver, 'offline_fixture', False):
        if not plan.get('live_binding_reviewed') and not getattr(driver,'approval_verified',False):
            raise ValueError('live_binding_not_reviewed')
        verify_pins(driver.binding.config.root, plan)
    exclusive_json(Path(fence), {'task': 'T5.70', 'go_ref': go_ref, 'plan_sha256': expected_plan, 'at': now()})
    report = {'task': 'T5.70', 'plan': plan, 'go_ref': go_ref, 'state': 'preflight',
              'results': [], 'prelude_results': [], 'warmup_results':[], 'health_not_ready': [], 'telemetry': [],
              'session_ids': [], 'microphone_packets_sent': 0, 'ack_callback_errors': [],
              'cost_events': [], 'connection_closed_early': False,
              'financial_finalization': 'PENDING_POST_SHUTDOWN_SNAPSHOT_AND_DIFF',
              'schedule': [{'pair': p['pair'], 'case_id': p['case_id'], 'arm': arm, 'status': 'UNRUN'}
                           for p in plan['pairs'] for arm in p['order']]}
    journal = Journal(Path(output), report)

    provider_failures = getattr(getattr(driver, 'binding', None), 'provider_failures', None)
    prelude_provider_failed = False

    def provider_failure(row):
        return provider_failures.annotate(row) if provider_failures is not None else None

    def sync_tts_guard():
        guard = getattr(getattr(driver, 'binding', None), 'tts_guard', None)
        if guard is not None:
            guard.update_report(report)
        if provider_failures is not None:
            provider_failures.update_report(report)

    sync_tts_guard()

    def admitted():
        # Cổng chung cho mồi, prelude và đích; report có thể đổi trong await.
        if (report['health_not_ready'] or report['ack_callback_errors'] or
                report['connection_closed_early'] or report.get('cleanup_error')):
            budget.stop('transport_or_health_error')
        return budget.reason is None

    async def checkpoint():
        clean = await driver.drain()
        sync_tts_guard()
        if not drain_clean(clean):
            budget.stop('drain_not_clean')
            raise ValueError('drain_not_clean')
        sample = await usage()
        report.setdefault('shop_snapshots', []).append(sample)
        budget.checkpoint(sample)
        admitted()
        journal.save()

    async def after_prelude(row):
        nonlocal prelude_provider_failed
        prelude_provider_failed = provider_failure(row) is not None
        failure = delivery_failure(row)
        if failure and not prelude_provider_failed:
            budget.stop('prelude_' + failure)
            row.setdefault('error', failure)  # Adapter limits dùng error khi callback từ chối.
        try:
            await checkpoint()
        except Exception:
            budget.stop('prelude_checkpoint')
            row.setdefault('error', 'prelude_checkpoint')
        if not admitted():
            row.setdefault('error',budget.reason)
            row['status']='FAILED'
        return not prelude_provider_failed and admitted()

    try:
        await checkpoint()  # Chưa có baseline/ngày/cổng sạch thì không gửi request.
        for warmup in warmups(plan):
            if not admitted():break
            arm=warmup['arm']
            telemetry=FixtureTelemetry(arm,warmup['case_id'],budget.stop)
            await driver.select(warmup,arm,catalogs[arm],budget.arm(arm),telemetry)
            if not admitted():
                raise ValueError('admission_stopped')
            result=await driver.run(warmup,report,after_prelude,admitted)
            result.update(arm=arm,pair=warmup['pair'],case_id=warmup['case_id'],scored=False)
            report['warmup_results'].append(result)
            if study is None:report['warmup_telemetry']=telemetry.artifact()
            else:report.setdefault('warmup_telemetries',[]).append(dict(arm=arm,pair=warmup['pair'],**telemetry.artifact()))
            failed_provider=provider_failure(result) is not None
            failure=delivery_failure(result) or driver.validate_fixture(result)
            result['status']='FAILED' if failure or failed_provider or budget.reason else 'DONE'
            if failure and not failed_provider:budget.stop('warmup_'+failure)
            await checkpoint()
            if budget.reason:result['status']='FAILED'
        for pair in plan['pairs']:
            for arm in pair['order']:
                if not admitted():
                    break
                row = next(r for r in report['schedule'] if r['pair'] == pair['pair'] and r['arm'] == arm)
                telemetry = FixtureTelemetry(arm, pair['case_id'], budget.stop)
                await driver.select(pair, arm, catalogs[arm], budget.arm(arm), telemetry)
                if not admitted():
                    break
                prelude_provider_failed = False
                row['status'] = 'RUNNING'; journal.save()
                result = None
                try:
                    result = await driver.run(pair, report, after_prelude, admitted)
                    result.update(arm=arm, pair=pair['pair'], case_id=pair['case_id'])
                    report['results'].append(result)
                    failed_provider = provider_failure(result) is not None
                    skipped_for_provider = bool(result.get('no_target_turn') and prelude_provider_failed)
                    failure = delivery_failure(result) or driver.validate_fixture(result)
                    if failure and not failed_provider and not skipped_for_provider:
                        budget.stop(failure)
                    await checkpoint()
                    row['status'] = ('UNRUN' if result.get('no_target_turn') else
                                     'FAILED' if budget.reason or failed_provider else 'DONE')
                    result['status'] = row['status']
                    if result.get('no_target_turn'):
                        result.update(status='UNRUN', scored=False)
                        if skipped_for_provider:
                            row['reason']='prelude_provider_error'
                            result['unrun_reason']='prelude_provider_error'
                        else:
                            budget.stop('target_not_started')
                    if not admitted():
                        if row['status'] == 'DONE': row['status'] = 'FAILED'
                        result['status'] = row['status']
                except Exception as exc:
                    budget.stop('case_exception')
                    row.update(status='FAILED', error_type=type(exc).__name__)
                    if result is not None:
                        result.update(status='FAILED', error_type=type(exc).__name__)
                finally:
                    report['telemetry'].append(telemetry.artifact())
                    journal.save()
            if budget.reason:
                break
        report['state'] = 'stopped' if budget.reason else 'complete'
    except Exception as exc:
        budget.stop('preflight_or_usage_error')
        report.update(state='stopped', error_type=type(exc).__name__)
    finally:
        # Không cancel HTTP/TTS đã gửi. Lỗi snapshot vẫn phải để binding thu nốt.
        try:
            report['final_drain'] = await driver.drain()
            if not drain_clean(report['final_drain']):
                budget.stop('final_drain_not_clean')
        except Exception as exc:
            report['final_drain_error'] = type(exc).__name__
            budget.stop('final_drain_error')
        report['stop_reason'] = budget.reason
        report['ledger_requests'] = budget.ledger.cost_snapshot(budget.owners)['requests']
        binding = getattr(driver, 'binding', None)
        measurements = getattr(binding, 'stt_measurements', None)
        if measurements is not None: measurements.update_report(report)
        else: report['stt_measurements'] = []
        report['attempt_trace'] = getattr(binding, 'events', [])
        report['request_payloads'] = getattr(binding, 'payloads', [])
        report['readiness_checks'] = getattr(binding, 'readiness_checks', [])
        report['gaps'] = getattr(binding, 'gaps', [])
        report['environment_checks'] = getattr(getattr(binding, 'environment', None), 'checks', [])
        report['budget_state'] = {'day':budget.day,'owners':dict(budget.owners),
            'shop_baseline':None if budget.shop_baseline is None else str(budget.shop_baseline),
            'shop_delta':str(budget.shop_delta),'reason':budget.reason}
        sync_tts_guard()
        from .t570_analysis import summarize
        report['paired_latency'] = summarize(report)
        if budget.reason:
            report['state'] = 'stopped'
        report['finished_at'] = now()
        journal.save()
    return report


def replay_stream(events, *, first_min=25, first_max=60, max_chars=200):
    """Phát lại đúng delta; kết quả là giờ đầu vào đủ chữ, không phải TTS/CPU."""
    from server.voice.textnorm import SentenceSplitter, for_tts
    cuts = []
    clock = None
    def cut(raw, reason, info):
        cuts.append({'raw':raw, 'say':for_tts(raw), 'reason':reason, 'input_ready_ms':clock})
    sp = SentenceSplitter(first_min, max_chars, first_max, on_cut=cut)
    cancelled = False
    for event in events:
        clock = event['t_ms']
        if event['ev'] == 'cancel':
            cancelled = True
        elif event['ev'] == 'delta' and not cancelled:
            sp.feed(event['text'])
        elif event['ev'] == 'end' and not cancelled:
            sp.flush()
    return cuts


def compare_replay(events):
    from server.voice.spike.first_clause_replay import deltas_from_telemetry, replay
    ids = {e['stream_id'] for e in events}
    if len(ids) != 1:
        raise ValueError('replay_requires_one_stream')
    actual = [e['raw'] for e in events if e['ev'] == 'segment']
    baseline = replay_stream(events)
    if [r['raw'] for r in baseline] != actual:
        raise ValueError('replay_25_does_not_match')
    # Không flush giả sau cancel: helper đo câu đầu chỉ dùng stream đã end.
    first = None
    if any(e['ev'] == 'end' for e in events) and not any(e['ev'] == 'cancel' for e in events):
        deltas, end = deltas_from_telemetry(events, next(iter(ids)))
        first = {str(n): replay(deltas, n, end_t_ms=end) for n in (25, 10)}
        expected = next((r for r in baseline if r['say']), None)
        if expected and first['25']['raw'] != expected['raw']:
            raise ValueError('first_clause_replay_does_not_match')
    return {'baseline_25':baseline, 'simulation_10':replay_stream(events,first_min=10),
            'first_clause_replay': first,
            'measured_TTS_or_CPU':False}


def main():
    parser = argparse.ArgumentParser(description='T5.70 chuẩn bị offline, không API/GPU/server')
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument('--analyze', type=Path, help='Đọc artifact và tính bảng ghép cặp offline')
    parser.add_argument('--pair-review', type=Path, help='JSON xác nhận setup/history/revision theo số pair')
    args = parser.parse_args()
    if args.pair_review and not args.analyze:
        parser.error('--pair-review cần --analyze')
    if args.analyze:
        from .t570_analysis import summarize
        result = summarize(json.loads(args.analyze.read_text()), pair_review=(
            json.loads(args.pair_review.read_text()) if args.pair_review else None))
    else:
        result, _ = build_plan(args.root)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()

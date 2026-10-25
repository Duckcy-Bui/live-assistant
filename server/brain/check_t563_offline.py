"""T5.63: cùng kịch bản HTTP giả trên snapshot main và checkout hiện tại; không API/key."""
import argparse
import asyncio
from contextlib import ExitStack
from hashlib import sha256
import importlib.abc
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
from unittest.mock import patch
from uuid import UUID

BASELINE = 'b5fd918bbe4d1a58e9c9d62381d5d7bd5dcb0bbf'
ROOT = Path(__file__).resolve().parents[2]
MODULES = ('__init__.py', 'engine.py', 'ledger.py', 'providers.py', 'async_provider.py',
           'costs.py', 'credentials.py', 'request_policy.py', 'usage_estimation.py',
           'observe_budget.py', 'memory_budget.py', 'testing_timers.py')
CASES = ('normal', 'hedge_wins', 'primary_wins_after_hedge', 'first_text_timeout',
         'midstream_error', 'budget_denied', 'missing_rate', 'header_timeout',
         'cancel_drain_eof', 'close_drain_eof', 'drain_idle', 'drain_90s', 'rate_change_during_drain')
NEW_TRACE_FIELDS = {'provider', 'provider_pricing_version', 'collect_header', 'effective_header_timeout_s',
                    'stop_reason', 'finish_reason'}


def digest(data): return sha256(data).hexdigest()


def denied(*args, **kwargs): raise AssertionError('T5.63 cấm network/key/model thật')


class BlockModels(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if any(fullname == name or fullname.startswith(name+'.') for name in
               ('server.app', 'server.voice', 'torch', 'faster_whisper', 'vieneu')):
            raise AssertionError('T5.63 cấm import ' + fullname)


async def until(predicate):
    # Chỉ watchdog của test dùng giờ thật; mọi deadline nghiệp vụ dùng ManualTimers.
    async with asyncio.timeout(15):
        while not predicate(): await asyncio.sleep(.001)


def worker(root, folder, fixture):
    sys.path.insert(0, str(root))
    sys.meta_path.insert(0, BlockModels())
    import httpx
    import server.brain.engine as engine_module
    import server.brain.async_provider as provider_module
    from server.brain.ledger import BudgetLedger
    from server.brain.providers import ProviderError
    from server.brain.testing_timers import ManualTimers
    for name, module in tuple(sys.modules.items()):
        if name.startswith('server.brain') and getattr(module, '__file__', None):
            assert Path(module.__file__).resolve().is_relative_to(root), (name, module.__file__)

    model, hedge = 'claude-haiku-5-5', 'claude-haiku-4-5-20251001'
    rate = {'quotaType': 0, 'input': 1, 'completion': 5, 'cacheRead': .25, 'cacheWrite': 1.25,
            'reserve_vnd': 20}
    image = fixture.read_bytes()

    def wire(event): return ('data: '+json.dumps(event, ensure_ascii=False)+'\n\n').encode()

    class Body(httpx.AsyncByteStream):
        def __init__(self, invalid=False):
            self.ready, self.text_gate, self.eof_gate = asyncio.Event(), asyncio.Event(), asyncio.Event()
            self.closed = False
            self.invalid = invalid
        async def __aiter__(self):
            yield wire({'type': 'message_start', 'message': {'usage': {'input_tokens': 100, 'output_tokens': 0,
                'cache_read_input_tokens': 7, 'cache_creation_input_tokens': 11}}})
            self.ready.set()
            await self.text_gate.wait()
            yield wire({'type': 'content_block_delta', 'delta': {'type': 'text_delta', 'text': 'Câu giả.'}})
            await self.eof_gate.wait()
            if self.invalid:
                yield b'data: invalid-json\n\n'
            else:
                yield wire({'type': 'message_delta', 'usage': {'output_tokens': 10}})
                yield wire({'type': 'message_stop'})
        async def aclose(self): self.closed = True

    async def run_case(case):
        timer = ManualTimers()
        clock = SimpleNamespace(mono=timer.monotonic, wall=lambda: 1800000000+timer.now)
        timeline, requests, outputs, estimates, bodies, checkpoints = [], [], [], [], [], []
        traces, ledgers = [], []
        class Ledger(BudgetLedger):
            async def reserve_with_reason(self, rid, upper, **kwargs):
                event = {'op': 'reserve', 'id': rid, 'upper': str(upper), 'options': kwargs}
                ledgers.append(event); timeline.append({'ledger': event})
                result = await super().reserve_with_reason(rid, upper, **kwargs)
                event = {'op': 'admit', 'id': rid, 'result': result}
                ledgers.append(event); timeline.append({'ledger': event})
                return result
            def settle(self, rid, value, status='estimated'):
                event = {'op': 'settle', 'id': rid, 'vnd': str(value), 'status': status}
                ledgers.append(event); timeline.append({'ledger': event})
                return super().settle(rid, value, status)
            def mark_unknown(self, rid):
                event = {'op': 'mark_unknown', 'id': rid}
                ledgers.append(event); timeline.append({'ledger': event})
                return super().mark_unknown(rid)
        ledger = Ledger(folder/(case+'.sqlite3'), cap_vnd=1 if case == 'budget_denied' else 100,
                        day=lambda: '2026-10-23', clock=clock)
        policy = engine_module.Policy(light_model=model, heavy_model=model, light_hedge_model=hedge,
            heavy_hedge_model=hedge, hedge_enabled=case in {'hedge_wins', 'primary_wins_after_hedge'},
            max_output_tokens=240, stream_idle_timeout_s=120 if case == 'drain_90s' else 30)
        headers_entered = asyncio.Event()
        async def handler(request):
            requests.append(request.content.decode())
            timeline.append({'http': len(requests)})
            headers_entered.set()
            if case == 'header_timeout': await asyncio.Future()
            body = Body(case == 'midstream_error'); bodies.append(body)
            return httpx.Response(200, headers={'content-type': 'text/event-stream'}, stream=body)
        async def output(text): outputs.append(text); timeline.append({'text': text})
        def trace(event):
            # Chỉ bỏ hai metadata mới được lead cho phép. UUID/giờ đã cố định.
            event = {k: v for k, v in event.items() if k not in NEW_TRACE_FIELDS}
            traces.append(event); timeline.append({'trace': event})
        def estimator(rate, prompt, system, image, history, tokens, exchange):
            estimates.append({'rate': dict(rate), 'max_tokens': tokens, 'exchange': exchange})
            return rate['reserve_vnd']
        def checkpoint(label):
            with ledger._connect() as conn:
                rows = list(conn.execute('SELECT id,day,reserved,amount,status,bucket FROM requests ORDER BY rowid'))
                stamps = list(conn.execute('SELECT * FROM request_clock ORDER BY rowid'))
                tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
                if 'request_providers' in tables:
                    assert conn.execute('SELECT count(*) FROM request_providers').fetchone()[0] == 0
            checkpoints.append({'at': label, 'requests': rows, 'clock': stamps, 'money': ledger.snapshot()})
        counter = iter(range(1, 100))
        outcome, result = None, None
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            provider = provider_module.AsyncProvider(client=client, key_reader=lambda: 'fixture-not-a-key',
                model_requests={model: {'thinking': {'type': 'disabled'}}},
                timeout_factory=timer.timeout, monotonic=timer.monotonic)
            engine = engine_module.BrainEngine(provider, ledger, {} if case == 'missing_rate' else
                {model: dict(rate), hedge: dict(rate)}, policy, trace=trace,
                reserve_estimator=estimator, timers=timer)
            with patch.object(engine_module, 'uuid4', lambda: UUID(int=next(counter))), \
                 patch.object(engine_module, 'time', SimpleNamespace(time=clock.wall)):
                task = asyncio.create_task(engine.generate('Câu hỏi fixture.', system='System fixture.', image=image,
                    history=[{'role': 'user', 'content': 'Lịch sử fixture.'}], on_text=output))
                try:
                    if case in {'missing_rate', 'budget_denied'}:
                        pass
                    elif case == 'header_timeout':
                        await headers_entered.wait()
                        await until(lambda: sum(at == 8 for at, _ in timer.waiters) >= 2)
                        timer.advance(8.01)
                    else:
                        await until(lambda: (bodies and bodies[0].ready.is_set()) or task.done())
                        if task.done():
                            raise AssertionError((case, repr(task.exception()), traces, ledgers))
                        if case in {'hedge_wins', 'primary_wins_after_hedge'}:
                            await until(lambda: any(at == 3.9 for at, _ in timer.waiters))
                            timer.advance(4)
                            await until(lambda: len(bodies) == 2 and bodies[1].ready.is_set())
                            winner = 1 if case == 'hedge_wins' else 0
                            timer.advance(1); bodies[winner].text_gate.set()
                            await until(lambda: outputs)
                            timer.advance(.5); bodies[winner].eof_gate.set()
                        elif case == 'first_text_timeout':
                            await until(lambda: any(at == 8 for at, _ in timer.waiters))
                            timer.advance(8.01)
                        elif case in {'cancel_drain_eof', 'close_drain_eof', 'drain_idle', 'drain_90s', 'rate_change_during_drain'}:
                            timer.advance(2); task.cancel()
                        else:
                            timer.advance(1); bodies[0].text_gate.set()
                            await until(lambda: outputs)
                            timer.advance(.5); bodies[0].eof_gate.set()
                    try:
                        result = await asyncio.wait_for(asyncio.shield(task), 15)
                        outcome = 'complete'
                    except asyncio.CancelledError: outcome = 'cancelled'
                    except ProviderError as exc: outcome = str(exc)
                    checkpoint('generation_end')
                    if case == 'close_drain_eof':
                        await engine.aclose()
                        assert bodies and not bodies[0].closed
                    if case == 'rate_change_during_drain':
                        engine.rates[model] = {**rate, 'input': 2, 'completion': 10}
                        engine.credit_to_vnd = 2000
                    if case == 'drain_idle':
                        await until(lambda: any(at == 30 for at, _ in timer.waiters))
                        timer.advance(28.01)
                    elif case == 'drain_90s':
                        await until(lambda: any(at == 92 for at, _ in timer.waiters))
                        timer.advance(90.01)
                    else:
                        timer.advance(1)
                        for body in bodies: body.text_gate.set(); body.eof_gate.set()
                    await asyncio.wait_for(engine.wait_drained(), 15)
                    await engine.aclose()
                    checkpoint('drained')
                    expected = {'first_text_timeout': 'first_text_timeout', 'midstream_error': 'invalid_sse',
                        'budget_denied': 'budget_denied', 'missing_rate': 'missing_rate',
                        'header_timeout': 'first_text_timeout'}
                    if case in {'cancel_drain_eof', 'close_drain_eof', 'drain_idle', 'drain_90s', 'rate_change_during_drain'}:
                        expected[case] = 'cancelled'
                    assert outcome == expected.get(case, 'complete'), (case, outcome, expected)
                    if case == 'missing_rate':
                        assert not requests and not estimates and not ledgers
                    if case == 'budget_denied': assert not requests and estimates
                    expected_count = (0 if case in {'missing_rate', 'budget_denied'} else
                                      2 if case in {'hedge_wins', 'primary_wins_after_hedge'} else 1)
                    assert len(requests) == expected_count, (case, len(requests))
                    if case == 'hedge_wins': assert result.model == hedge
                    if case == 'primary_wins_after_hedge': assert result.model == model
                    if result is not None: assert result.text == 'Câu giả.'
                    assert all(b.closed for b in bodies)
                    assert not engine.pending and not engine.draining
                finally:
                    for body in bodies: body.text_gate.set(); body.eof_gate.set()
                    if not task.done(): task.cancel()
                    await asyncio.gather(task, return_exceptions=True)
                    await asyncio.wait_for(engine.wait_drained(), 15)
                    await engine.aclose()
        return {'case': case, 'requests': requests, 'trace': traces, 'ledger_ops': ledgers,
                'timeline': timeline, 'checkpoints': checkpoints, 'output': outputs,
                'outcome': outcome, 'estimator_calls': estimates,
                'result': None if result is None else {'text': result.text, 'model': result.model,
                    'hedged': result.hedged, 'first_text_ms': result.first_text_ms}}

    async def run(): return [await run_case(case) for case in CASES]
    with ExitStack() as guard:
        guard.enter_context(patch('socket.socket.connect', denied))
        guard.enter_context(patch('socket.create_connection', denied))
        guard.enter_context(patch('httpx.AsyncHTTPTransport.handle_async_request', denied))
        guard.enter_context(patch('urllib.request.OpenerDirector.open', denied))
        guard.enter_context(patch.object(provider_module, 'read_shop_key', denied))
        return asyncio.run(run())


def compare(baseline_ref=BASELINE, *, report=None):
    baseline = subprocess.check_output(['git', 'rev-parse', baseline_ref+'^{commit}'], cwd=ROOT, text=True).strip()
    script = Path(__file__).resolve()
    source_hashes = {'baseline': {}, 'candidate': {}}
    with tempfile.TemporaryDirectory(prefix='t563-', dir=ROOT/'server/brain') as tmp:
        tmp = Path(tmp); baseline_root = tmp/'baseline'
        target = baseline_root/'server/brain'; target.mkdir(parents=True)
        for name in MODULES:
            source = subprocess.check_output(['git', 'show', f'{baseline}:server/brain/{name}'], cwd=ROOT)
            (target/name).write_bytes(source)
            source_hashes['baseline'][name] = digest(source)
            source_hashes['candidate'][name] = digest((ROOT/'server/brain'/name).read_bytes())
        results = {}
        for label, root in [('baseline', baseline_root), ('candidate', ROOT)]:
            folder = tmp/label/'data'; folder.mkdir(parents=True)
            output = tmp/(label+'.json')
            env = {**os.environ, 'CUDA_VISIBLE_DEVICES': '', 'PYTHONPATH': str(root), 'PYTHONDONTWRITEBYTECODE': '1'}
            command = [sys.executable, str(script), '--worker', '--root', str(root), '--folder', str(folder),
                       '--fixture', str(ROOT/'tests/fixtures/terminal-error.jpg'), '--output', str(output)]
            result = subprocess.run(command, env=env, cwd=root, capture_output=True, text=True, timeout=90)
            if result.returncode:
                raise AssertionError(label + '\n' + result.stdout + result.stderr)
            results[label] = json.loads(output.read_text())
        if results['baseline'] != results['candidate']:
            import difflib
            diff = '\n'.join(difflib.unified_diff(
                json.dumps(results['baseline'], ensure_ascii=False, indent=2).splitlines(),
                json.dumps(results['candidate'], ensure_ascii=False, indent=2).splitlines(),
                fromfile='main', tofile='fallback-off'))
            raise AssertionError(diff)
        rows = results['candidate']
        # So byte body đầy đủ trước; artifact chỉ giữ hash để không lặp base64 fixture.
        for row in rows:
            row['requests'] = [{'sha256': digest(body.encode()), 'bytes': len(body.encode()),
                                'model': json.loads(body)['model']} for body in row['requests']]
        evidence = {'baseline_commit': baseline, 'source_sha256': source_hashes,
                    'fixture_sha256': digest((ROOT/'tests/fixtures/terminal-error.jpg').read_bytes()),
                    'guards': ['no network', 'no key reader', 'no app/voice/GPU imports'],
                    'dropped_trace_fields': sorted(NEW_TRACE_FIELDS), 'cases': rows, 'equal': True}
        if report is not None:
            destination = Path(report).resolve()
            if not destination.is_relative_to(ROOT/'server/brain'): raise ValueError('Artifact phải trong server/brain')
            destination.write_text(json.dumps(evidence, ensure_ascii=False, indent=2)+'\n')
        return evidence


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--baseline-ref', default=BASELINE)
    parser.add_argument('--report')
    parser.add_argument('--worker', action='store_true')
    for name in ('root', 'folder', 'fixture', 'output'): parser.add_argument('--'+name)
    args = parser.parse_args()
    if args.worker:
        output = worker(Path(args.root), Path(args.folder), Path(args.fixture))
        Path(args.output).write_text(json.dumps(output, ensure_ascii=False))
    else:
        result = compare(args.baseline_ref, report=args.report)
        print(f"PASS {len(result['cases'])} ca tương đương; main {result['baseline_commit']}; không API/key/GPU")


if __name__ == '__main__': main()

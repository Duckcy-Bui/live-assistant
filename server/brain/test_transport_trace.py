"""HTTPX/httpcore HTTP1.1 thật, network backend RAM; không socket/key thật."""
import asyncio
from dataclasses import replace
import json
from pathlib import Path
import tempfile
import unittest

import httpcore
import httpx

from .async_provider import AsyncProvider
from .engine import BrainEngine, Policy
from .ledger import BudgetLedger
from .providers import ProviderError
from .runtime import OperationalTrace
from .testing_timers import ManualTimers
from .test_cancel_cost import wire, start, text
from .test_runtime import MODEL, RATES
from .transport_trace import TransportTrace, safe_phase

SECRET = 'fixture-only-secret-host-key-body-exception'
SSE = b''.join(wire(e) for e in (
    start(input_tokens=100, output_tokens=0), text('fixture'),
    {'type':'message_delta','usage':{'output_tokens':7}}, {'type':'message_stop'}))
RESPONSE = b'HTTP/1.1 200 OK\r\nContent-Type: text/event-stream\r\nContent-Length: '+str(len(SSE)).encode()+b'\r\n\r\n'+SSE


class RamStream:
    def __init__(self, mode='ok', released=True):
        self.mode=mode; self.writes=[]; self.closed=False
        self.waiting=asyncio.Event(); self.release=asyncio.Event()
        if released:self.release.set()
    async def start_tls(self, **kwargs):
        if self.mode=='tls':raise httpcore.ConnectError(SECRET)
        return self
    async def write(self, buffer, timeout=None):
        if self.mode=='body' and buffer.startswith(b'{'):raise httpcore.WriteTimeout(SECRET)
        self.writes.append(buffer)
    async def read(self, max_bytes, timeout=None):
        self.waiting.set()
        await self.release.wait()
        if self.mode=='header':raise httpcore.ReadError(SECRET)
        return RESPONSE
    async def aclose(self):self.closed=True
    def get_extra_info(self, name):return False if name=='is_readable' else None


class RamBackend:
    def __init__(self, mode='ok', released=True):
        self.stream=RamStream(mode,released); self.streams=[self.stream]; self.mode=mode; self.connects=0
    async def connect_tcp(self, **kwargs):
        self.connects+=1
        if self.mode=='connect':raise httpcore.ConnectError(SECRET)
        if self.connects>1:self.streams.append(RamStream())
        return self.streams[-1]


class PhaseTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.tmp=tempfile.TemporaryDirectory(dir=Path(__file__).parent)
        self.clients=[]; self.engines=[]; self.backends=[]; self.tasks=[]
    async def asyncTearDown(self):
        for b in self.backends:
            for stream in b.streams:stream.release.set()
        for t in self.tasks:
            if not t.done():t.cancel()
        async with asyncio.timeout(10):
            await asyncio.gather(*self.tasks,return_exceptions=True)
            for e in self.engines:await e.wait_drained();await e.aclose()
            for c in self.clients:await c.aclose()
        self.tmp.cleanup()
    def provider(self, mode='ok', released=True, clock=None):
        b=RamBackend(mode,released); self.backends.append(b)
        t=httpx.AsyncHTTPTransport(retries=0)
        # Test-only private adapter: keeps HTTPX/httpcore parsing and trace hooks real.
        t._pool=httpcore.AsyncConnectionPool(network_backend=b,retries=0)
        c=httpx.AsyncClient(transport=t,trust_env=False);self.clients.append(c)
        kw={} if clock is None else dict(timeout_factory=clock.timeout,monotonic=clock.monotonic)
        return AsyncProvider(client=c,key_reader=lambda:SECRET,**kw),b
    def engine(self, provider, events, clock):
        ledger=BudgetLedger(Path(self.tmp.name)/f'ledger{len(self.engines)}.sqlite3')
        e=BrainEngine(provider,ledger,RATES,Policy(hedge_enabled=False,collect_late_headers=True),
                      timers=clock,trace=events.append)
        self.engines.append(e); return e,ledger
    async def collect(self, provider, callback=None):
        return [e async for e in provider.stream(MODEL,'fixture',transport_trace=callback)]

    async def test_real_httpcore_hooks_order_and_no_sensitive_info(self):
        p,b=self.provider(); events=[]
        result=await self.collect(p,events.append)
        self.assertEqual([(e['phase'],e['phase_state']) for e in events],
            [(p,s) for p in ('connect_tcp','tls','request_headers','request_body','response_headers') for s in ('started','complete')])
        self.assertEqual(result[-1].kind,'done')
        self.assertEqual([e.text for e in result if e.kind=='text'],['fixture'])
        self.assertNotIn(SECRET,json.dumps(events))
        self.assertTrue(all(set(e)=={'phase','phase_state','elapsed_ms','phase_ms'} for e in events))
        self.assertTrue(all(e['phase_ms'] is None if e['phase_state']=='started' else e['phase_ms']>=0 for e in events))
        self.assertEqual(b.connects,1)

    async def test_reused_connection_does_not_invent_tcp_tls_dns(self):
        p,b=self.provider(); first=[]; second=[]
        await self.collect(p,first.append);await self.collect(p,second.append)
        self.assertEqual(b.connects,1)
        self.assertEqual({e['phase'] for e in second},{'request_headers','request_body','response_headers'})
        self.assertTrue(all('dns' not in e for e in first+second))

    async def test_phase_failure_does_not_log_exception_or_change_provider_error(self):
        for mode,phase in [('connect','connect_tcp'),('tls','tls'),('body','request_body'),('header','response_headers')]:
            with self.subTest(mode=mode):
                p,b=self.provider(mode); events=[]
                with self.assertRaisesRegex(ProviderError,'^network_error$'):await self.collect(p,events.append)
                self.assertIn((phase,'failed'),[(e['phase'],e['phase_state']) for e in events])
                self.assertNotIn(SECRET,json.dumps(events))

    async def test_callback_error_keeps_output_and_usage(self):
        p,_=self.provider()
        def broken(event):raise RuntimeError(SECRET)
        result=await self.collect(p,broken)
        self.assertEqual(result[-1].kind,'done')
        self.assertEqual([e.usage.output_tokens for e in result if e.kind=='usage'],[0,7])

    async def test_no_hook_transport_does_not_claim_observed_phases(self):
        c=httpx.AsyncClient(transport=httpx.MockTransport(lambda _:httpx.Response(200,
            headers={'content-type':'text/event-stream'},content=SSE)))
        self.clients.append(c);p=AsyncProvider(client=c,key_reader=lambda:SECRET); events=[]
        await self.collect(p,events.append)
        self.assertEqual(events,[])

    async def test_late_headers_trace_survives_detach_and_usage_settles(self):
        clock=ManualTimers();p,b=self.provider(released=False,clock=clock); events=[];out=[]
        engine,ledger=self.engine(p,events,clock)
        async def on_text(value):out.append(value)
        task=asyncio.create_task(engine.generate('fixture',on_text=on_text));self.tasks.append(task)
        async with asyncio.timeout(10):
            await b.stream.waiting.wait()
            clock.advance(8.01)
            with self.assertRaisesRegex(ProviderError,'first_text_timeout'):await task
            self.assertFalse([e for e in events if e['type']=='attempt_end'])
            clock.advance(1.99);b.stream.release.set();await engine.wait_drained()
        phases=[e for e in events if e['type']=='attempt_transport_phase']
        end=next(e for e in events if e['type']=='attempt_end')
        self.assertEqual({e['attempt_id'] for e in phases},{end['attempt_id']})
        header=next(e for e in phases if e['phase']=='response_headers' and e['phase_state']=='complete')
        self.assertEqual(header['elapsed_ms'],10000)
        self.assertEqual(header['phase_ms'],10000)
        self.assertEqual(end['outcome'],'complete');self.assertFalse(out)
        self.assertEqual(ledger.snapshot()['unknown_vnd'],0)
        self.assertEqual(end['usage']['output_tokens'],7)

    async def test_hedge_phases_keep_losing_attempt_id_after_winner(self):
        clock=ManualTimers();p,b=self.provider(released=False,clock=clock);events=[];out=[]
        engine,ledger=self.engine(p,events,clock)
        engine.policy=replace(engine.policy,hedge_enabled=True)
        async def on_text(value):out.append(value)
        task=asyncio.create_task(engine.generate('fixture',on_text=on_text));self.tasks.append(task)
        async with asyncio.timeout(10):
            await b.stream.waiting.wait();clock.advance(3.91)
            result=await task
            self.assertTrue(result.hedged);self.assertEqual(out,['fixture'])
            clock.advance(6.09);b.stream.release.set();await engine.wait_drained()
        starts=[e for e in events if e['type']=='attempt_start']
        ends=[e for e in events if e['type']=='attempt_end']
        self.assertEqual(len(starts),2);self.assertEqual(len(ends),2)
        for begin in starts:
            phases=[e for e in events if e['type']=='attempt_transport_phase' and e['attempt_id']==begin['attempt_id']]
            self.assertEqual(len(phases),10)
            self.assertEqual({e['source'] for e in phases},{begin['source']})
            header=next(e for e in phases if e['phase']=='response_headers' and e['phase_state']=='complete')
            self.assertAlmostEqual(header['elapsed_ms'],10000 if begin['source']=='primary' else 0)
        self.assertEqual(ledger.snapshot()['unknown_vnd'],0)

    async def test_no_header_at_thirty_records_failed_phase_and_unknown(self):
        clock=ManualTimers();p,b=self.provider(released=False,clock=clock);events=[]
        engine,ledger=self.engine(p,events,clock)
        async def no_text(value):raise AssertionError(value)
        task=asyncio.create_task(engine.generate('fixture',on_text=no_text));self.tasks.append(task)
        async with asyncio.timeout(10):
            await b.stream.waiting.wait();clock.advance(8.01)
            with self.assertRaises(ProviderError):await task
            clock.advance(22);await engine.wait_drained()
        phases=[e for e in events if e['type']=='attempt_transport_phase']
        self.assertIn(('request_body','complete'),[(e['phase'],e['phase_state']) for e in phases])
        self.assertIn(('response_headers','failed'),[(e['phase'],e['phase_state']) for e in phases])
        end=next(e for e in events if e['type']=='attempt_end')
        self.assertEqual(end['outcome'],'header_timeout');self.assertIsNone(end['header_ms'])
        self.assertEqual(ledger.snapshot()['unknown_vnd'],20)

    async def test_closed_schema_unknown_events_info_not_touched_and_bound(self):
        class Poison:
            def __repr__(self):raise AssertionError('must not inspect')
            def get(self,*args):raise AssertionError('must not inspect')
        events=[];trace=TransportTrace(events.append,lambda:1,0)
        for _ in range(10):await trace('connection.connect_tcp.started',Poison())
        await trace('evil.secret.complete',Poison())
        self.assertEqual(len(events),1)
        for value in [float('nan'),float('inf'),True,-1,10**400,86_400_001]:
            self.assertIsNone(safe_phase(dict(phase='tls',phase_state='complete',elapsed_ms=value)))
        self.assertIsNone(safe_phase(dict(phase=[],phase_state='started',elapsed_ms=0)))
        self.assertIsNone(safe_phase(dict(phase='tls',phase_state='secret',elapsed_ms=0)))

    async def test_operational_trace_keeps_join_and_drops_arbitrary_phase_data(self):
        path=Path(self.tmp.name)/'trace.jsonl'
        trace=OperationalTrace(path,group='fixture',pricing_version='fixture')
        trace(dict(type='attempt_transport_phase',attempt_id='fixture-id',model=MODEL,
                   phase='request_body',phase_state='complete',elapsed_ms=5,phase_ms=2,
                   headers=SECRET,body=SECRET,exception=SECRET,cost={'key':SECRET}))
        trace(dict(type='attempt_transport_phase',phase=SECRET,phase_state='complete',elapsed_ms=1))
        rows=[json.loads(s) for s in path.read_text().splitlines()]
        self.assertEqual(len(rows),1);self.assertEqual(rows[0]['attempt_id'],'fixture-id')
        self.assertEqual(rows[0]['phase_ms'],2);self.assertNotIn(SECRET,path.read_text())

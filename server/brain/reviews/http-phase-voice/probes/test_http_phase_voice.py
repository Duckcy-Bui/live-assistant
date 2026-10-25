"""Probe reviewer: RAM HTTP1.1, không socket/key/data thật."""
import dataclasses
import json
from pathlib import Path
import tempfile
import unittest

import httpcore
import httpx

from server.brain.async_provider import AsyncProvider
from server.brain.runtime import OperationalTrace
from server.brain.test_transport_trace import RamBackend
from server.brain.transport_trace import TransportTrace, EVENTS, PHASES, STATES, safe_phase

SENTINEL='VOICE_FIXTURE_PRIVATE_METADATA_ONLY'

class NoInfo:
    def __getattribute__(self, name): raise AssertionError('trace_info_read')
    def __repr__(self): raise AssertionError('trace_info_repr')
    def __str__(self): raise AssertionError('trace_info_str')
    def __iter__(self): raise AssertionError('trace_info_iter')

class VoicePhaseProbes(unittest.IsolatedAsyncioTestCase):
    async def test_all_protocol_names_collapse_to_fifteen_scalar_events(self):
        now=[0.0]; out=[]; trace=TransportTrace(out.append,lambda:now[0],0.0)
        names=sorted(EVENTS,key=lambda n:({'started':0,'complete':1,'failed':2}[n.rsplit('.',1)[1]],n))
        for _ in range(3):
            for name in names:
                now[0]+=.001;await trace(name,NoInfo())
            await trace('http11.receive_response_body.complete',NoInfo())
        self.assertEqual(15,len(out))
        self.assertEqual({(p,s) for p in PHASES for s in STATES},{(x['phase'],x['phase_state']) for x in out})
        for e in out:
            self.assertEqual(set(e),{'phase','phase_state','elapsed_ms','phase_ms'})
            self.assertTrue(type(e['elapsed_ms']) in (int,float))
            self.assertTrue(e['phase_ms'] is None or 0<=e['phase_ms']<=e['elapsed_ms'])
        self.assertEqual(len(out),len(trace.seen))

    async def test_invalid_clock_does_not_consume_valid_event_and_schema_drops_extras(self):
        now=[float('nan')];out=[];trace=TransportTrace(out.append,lambda:now[0],0)
        await trace('connection.connect_tcp.started',NoInfo());self.assertEqual([],out)
        now[0]=.25;await trace('connection.connect_tcp.started',NoInfo());self.assertEqual(250,out[0]['elapsed_ms'])
        good={'phase':'tls','phase_state':'complete','elapsed_ms':2,'phase_ms':1,'headers':SENTINEL,'exception':SENTINEL}
        self.assertEqual(set(safe_phase(good)),{'phase','phase_state','elapsed_ms','phase_ms'})
        for field, value in [('elapsed_ms',True),('elapsed_ms',float('inf')),('elapsed_ms',-1),('phase_ms',3),('phase_ms',float('nan'))]:
            changed=dict(good);changed[field]=value;self.assertIsNone(safe_phase(changed))

    async def test_callback_exception_is_bounded_and_later_phases_continue(self):
        attempts=[]
        def broken(e):attempts.append(e);raise OSError(SENTINEL)
        trace=TransportTrace(broken,lambda:1,0)
        for _ in range(5):await trace('connection.connect_tcp.started',NoInfo())
        await trace('connection.connect_tcp.complete',NoInfo())
        await trace('connection.start_tls.started',NoInfo())
        self.assertEqual(['connect_tcp','connect_tcp','tls'],[x['phase'] for x in attempts])
        self.assertEqual(3,len(trace.seen))

    async def test_real_httpcore_callback_off_and_on_keep_request_and_delivery_equal(self):
        requests=[];deliveries=[];traces=[]
        for enabled in (False,True):
            backend=RamBackend();transport=httpx.AsyncHTTPTransport(retries=0)
            transport._pool=httpcore.AsyncConnectionPool(network_backend=backend,retries=0)
            async with httpx.AsyncClient(transport=transport,trust_env=False) as client:
                provider=AsyncProvider(client=client,key_reader=lambda:'voice-fixture-key',
                    model_requests={'claude-haiku-5-5':{'thinking':{'type':'disabled'}}})
                out=[]
                events=[e async for e in provider.stream('claude-haiku-5-5','fixture question',transport_trace=out.append if enabled else None)]
                normalized=[]
                for e in events:
                    row=dataclasses.asdict(e);row.pop('elapsed_s',None);normalized.append(row)
                deliveries.append(normalized);requests.append(b''.join(backend.stream.writes));traces.append(out)
        self.assertEqual(requests[0],requests[1]);self.assertEqual(deliveries[0],deliveries[1])
        self.assertEqual([],traces[0]);self.assertEqual(10,len(traces[1]))
        self.assertNotIn('voice-fixture-key',json.dumps(traces))

    async def test_operational_log_discards_content_and_rejects_invalid_phase(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as folder:
            path=Path(folder)/'trace.jsonl';sink=OperationalTrace(path,group='fixture',pricing_version='fixture')
            event=dict(type='attempt_transport_phase',attempt_id='fixture-attempt',model='fixture-model',source='primary',
                provider='shopaikey',provider_pricing_version=None,at_ms=10,phase='request_body',phase_state='complete',elapsed_ms=2,phase_ms=1)
            for field in ('headers','body','key','exception','host','stream','reason','outcome','usage','cost'):
                event[field]={'fixture_sensitive':SENTINEL}
            sink(event)
            for change in ({'phase':SENTINEL},{'elapsed_ms':True},{'phase_ms':3}):sink(event|change)
            rows=[json.loads(line) for line in path.read_text().splitlines()]
            self.assertEqual(1,len(rows));self.assertNotIn(SENTINEL,path.read_text())
            self.assertEqual(set(rows[0]),{'type','attempt_id','model','source','provider','provider_pricing_version','at_ms',
                'phase','phase_state','elapsed_ms','phase_ms','group','pricing_version','hour'})

"""T4.46: AppSession/VoiceBridge/SpeechStream/Brain/HTTP parser/ledger thật; cổng ngoài giả."""
import asyncio
import csv
from dataclasses import replace
from decimal import Decimal
import io
import json
import os
from pathlib import Path
import subprocess
import time
import unittest

import httpx

from server.brain import test_commands as fixtures
from server.brain.async_provider import AsyncProvider
from server.brain.test_cancel_cost import ControlledSSE, start, text, wire
from server.brain.test_runtime import MODEL
from server.brain.test_session import FIXTURE_TIMEOUT_S


class KnownTts:
    sample_rate=24000
    def __init__(self,name,amount=0,*,block=False,cancel_billing='free',upper=None):
        self.name=name;self.amount=amount;self.upper=amount if upper is None else upper
        self.block=block;self.cancel_billing=cancel_billing;self.sends_text_out=name=='openai'
        self.started=asyncio.Event();self.release=asyncio.Event()
    async def synth(self,value,meta=None):
        meta.update(engine=self.name,model=self.name+'-fixture',usage={'fixture_vnd':self.amount})
        self.started.set()
        if self.block:await self.release.wait()
        yield bytes(480)
    def cost_vnd(self,text,audio_ms,usage=None):return self.amount if usage else self.upper
    def full_cost_vnd(self,text):return self.amount


class TruncatedSSE(ControlledSSE):
    async def __aiter__(self):
        for event in self.initial:yield wire(event)
        self.waiting.set()


class MoneyPipelineTests(unittest.IsolatedAsyncioTestCase):
    setUp=fixtures.AppCommandTests.setUp
    final=fixtures.AppCommandTests.final
    async def asyncSetUp(self):
        await fixtures.AppCommandTests.asyncSetUp(self)
        self.ledger.cap=Decimal(20000)
        self.brain.policy.voice_commands=False
        self.engine.policy=replace(self.engine.policy,attempt_first_text_timeout_s=8,total_turn_timeout_s=12)
        self.queue=[];self.bodies=[];self.voice_events=[];self.checkpoints=[]
        async def response(request):
            assert self.queue,'unexpected HTTP'
            return httpx.Response(200,headers={'content-type':'text/event-stream'},stream=self.queue.pop(0))
        self.client=httpx.AsyncClient(transport=httpx.MockTransport(response))
        self.engine.provider=AsyncProvider(client=self.client,key_reader=lambda:'fixture')
        original=self.brain.on_voice_event
        async def observe(event):
            await original(event)
            if event.get('type')=='voice.cost':self.voice_events.append(dict(event))
        self.brain.on_voice_event=observe
    async def asyncTearDown(self):
        for body in self.bodies:body.release.set()
        await fixtures.AppCommandTests.asyncTearDown(self)
        await self.engine.wait_drained();await self.client.aclose()
    def body(self,inp,out,*,held=False,truncated=False):
        cls=TruncatedSSE if truncated else ControlledSSE
        b=cls([start(input_tokens=inp,output_tokens=0)],
              [text('Kết quả mẫu.'),{'type':'message_delta','usage':{'output_tokens':out}}])
        if not held:b.release.set()
        self.queue.append(b);self.bodies.append(b);return b
    def use_tts(self,*args,**kw):
        t=KnownTts(*args,**kw);self.app.voice.session.engine=t;return t
    async def partial(self,turn,revision=1):
        self.app.voice.session.turn=turn;self.app.voice.session.state='thinking'
        ev={'type':'user.utterance_partial','turn':turn,'utt_id':turn,'revision':revision,
            'text':'Câu hỏi mẫu.','profile_epoch':self.app.voice.session.epoch,
            'speech_end_mono_ns':time.monotonic_ns()-800_000_000,'speech_end_ms':time.time()*1000-800}
        await self.app.voice._emit(ev)
    async def resume(self,turn):
        await self.app.voice._emit({'type':'user.speech_resume','turn':turn,'utt_id':turn})
    def snapshot(self,label):
        msg=self.brain._cost(include_rows=True)
        self.assertAlmostEqual(sum(r['total_vnd'] for r in msg['rows']),msg['session'])
        self.assertAlmostEqual(msg['session'],self.ledger.snapshot()['total_vnd'])
        self.checkpoints.append({'label':label,'cost':msg})
        return msg

    async def test_known_money_through_real_runtime(self):
        self.body(100,10);self.use_tts('vieneu_local')
        await self.final('Câu hỏi mẫu.',1);self.snapshot('normal_vieneu')

        self.engine.rates['claude-haiku-fixture']=dict(self.engine.rates[MODEL])
        self.engine.policy=replace(self.engine.policy,hedge_enabled=True,light_hedge_after_s=.02,
                                   light_hedge_model='claude-haiku-fixture')
        loser=self.body(200,20,held=True);self.body(80,8)
        self.use_tts('openai',1.23456,upper=2)
        await self.final('Câu hỏi mẫu.',2)
        pending=self.snapshot('hedge_before_drain')
        self.assertTrue(pending['last']['unknown']);self.assertFalse(loser.closed)
        loser.release.set();await self.engine.wait_drained();await asyncio.sleep(0)
        self.snapshot('hedge_after_drain')
        self.engine.policy=replace(self.engine.policy,hedge_enabled=False)

        discarded=self.body(300,30,held=True);self.use_tts('piper')
        await self.partial(3);await asyncio.wait_for(discarded.waiting.wait(),FIXTURE_TIMEOUT_S)
        await self.resume(3);self.assertFalse(discarded.closed)
        self.body(400,40);await self.final('Câu hỏi mẫu đã sửa.',3)
        self.snapshot('discard_before_drain')
        discarded.release.set();await self.engine.wait_drained();await asyncio.sleep(0)
        self.snapshot('discard_after_drain')

        self.body(100,10);shop=self.use_tts('openai',.55555,block=True,cancel_billing='full',upper=2)
        await self.partial(4);await asyncio.wait_for(shop.started.wait(),FIXTURE_TIMEOUT_S)
        await self.resume(4)
        self.body(100,10);self.use_tts('vieneu_local')
        await self.final('Câu hỏi mẫu đã sửa.',4);self.snapshot('cancel_shop_full')

        self.body(1000,0,truncated=True);self.use_tts('piper')
        await self.final('Câu hỏi mẫu.',5);self.snapshot('llm_unknown')

        self.body(100,10);shop=self.use_tts('openai',1,block=True,cancel_billing=None,upper=2.5)
        task=asyncio.create_task(self.final('Câu hỏi mẫu.',6))
        await asyncio.wait_for(shop.started.wait(),FIXTURE_TIMEOUT_S)
        await self.app.stop_session(by='button')
        with self.assertRaises(asyncio.CancelledError):await task
        for _ in range(10):await asyncio.sleep(0)
        before=self.snapshot('tts_unknown_after_stop')
        for event in list(self.voice_events):await self.brain.on_voice_event(event)
        after=self.snapshot('duplicate_events')
        self.assertEqual(before,after)
        self.assertFalse(self.queue)

        expected={1:('0.4875','0','0'),2:('1.365','1.23456','0'),
                  3:('3.4125','0','1.4625'),4:('0.975','.55555','1.04305'),
                  5:('5','0','0'),6:('.4875','2.5','0')}
        tokens={1:(100,10),2:(280,28),3:(700,70),4:(200,20),5:(1000,0),6:(100,10)}
        rows=after['rows'];total=Decimal(0)
        for row in rows:
            llm,tts,discarded=map(Decimal,expected[row['turn']])
            self.assertEqual((row['input_tokens'],row['output_tokens']),tokens[row['turn']])
            self.assertEqual(row['unknown'],row['turn'] in (5,6))
            self.assertEqual(len(row['llm_attempts']),2 if row['turn'] in (2,3,4) else 1)
            self.assertEqual(Decimal(str(row['llm_vnd'])),llm)
            self.assertEqual(Decimal(str(row['tts_vnd'])),tts)
            self.assertEqual(Decimal(str(row['discarded_vnd'])),discarded)
            self.assertEqual(Decimal(str(row['total_vnd'])),llm+tts)
            self.assertEqual(sum(Decimal(str(v['vnd'])) for v in row['tts_by_engine'].values()),tts)
            total+=llm+tts
        self.assertEqual(total,Decimal('16.01761'))
        for key in ('session','today','hour_rate'):self.assertEqual(Decimal(str(after[key])),total)
        self.assertEqual(Decimal(str(self.ledger.snapshot()['total_vnd'])),total)
        self.assertEqual(after['unknown_vnd'],7.5)
        self.assertEqual(len(rows),6)
        artifact={'schema':1,'session_id':self.app.id,'exchange':3250,
                  'expected_total_vnd':str(total),'expected_rows':expected,
                  'messages':[m for m in self.sent if m['type'] in ('cost','assistant_done')],
                  'checkpoints':self.checkpoints,'final':after,'ledger':self.ledger.snapshot(),
                  'voice_cost':self.voice_events}
        # Không xuất chữ hội thoại dù đều là fixture; chỉ metadata tiền để replay bảng web.
        artifact['messages']=[m if m['type']=='cost' else {'type':'assistant_done','turn':m['turn']} for m in artifact['messages']]
        # Module web thật, DOM tối thiểu; Firefox replay riêng được pin trong báo cáo.
        fixture=Path(self.tmp.name)/'money.json'
        result=Path(self.tmp.name)/'table.json'
        fixture.write_text(json.dumps(artifact,ensure_ascii=False))
        for ref,turn_key in [('cd4af5d','luot'),('a52be6f','turn')]:
            with self.subTest(web=ref):
                await asyncio.to_thread(subprocess.run,
                    ['node',str(Path(__file__).with_name('money_table_node.mjs')),str(fixture),str(result),ref],
                    cwd=Path(__file__).resolve().parents[2],check=True,capture_output=True,text=True,timeout=15)
                report=json.loads(result.read_text())
                def read_csv(name):
                    raw=report[name]['csv'].lstrip('\ufeff')
                    if turn_key=='turn':
                        self.assertTrue(raw.splitlines()[-1].startswith('#'))
                        self.assertEqual(raw.splitlines()[0].split(',')[:2],['session_id','turn'])
                    # Bỏ record chú thích; csv vẫn xử lý trường có dấu phẩy/quote.
                    return list(csv.DictReader(io.StringIO('\n'.join(
                        line for line in raw.splitlines() if not line.startswith('#')))))
                for name,rate in [('main',Decimal(3250)),('resumed',Decimal(3250)),('exchangeProbe',Decimal(2000))]:
                    exported=read_csv(name)
                    self.assertEqual(len(exported),6)
                    self.assertEqual(sum(Decimal(r['tong_vnd']) for r in exported),total)
                    for row in exported:
                        turn=int(row[turn_key])
                        llm,tts,discarded=map(Decimal,expected[turn])
                        if turn_key=='turn':
                            self.assertNotIn('luot',row)
                            self.assertEqual(row['session_id'],self.app.id)
                        self.assertEqual((int(row['token_vao']),int(row['token_ra'])),tokens[turn])
                        if turn==2:
                            self.assertEqual(set(row['model_thuc_te'].split(', ')),{MODEL,'claude-haiku-fixture'})
                        for key,value in [('llm_vnd',llm),('tts_vnd',tts),('trong_do_da_huy_vnd',discarded)]:
                            self.assertEqual(Decimal(row[key]),value)
                        self.assertEqual(Decimal(row['credit_to_vnd']),rate)
                        self.assertLess(abs(Decimal(row['tong_credit'])-(llm+tts)/rate),Decimal('1e-18'))
                if turn_key=='turn':
                    self.assertEqual(read_csv('totalsOnly'),read_csv('main'))
                    self.assertEqual(report['totalsOnly']['rows'],report['main']['rows'])
                    combined=read_csv('multiSession')
                    self.assertEqual(len(combined),7)
                    self.assertEqual(len({(r['session_id'],r['turn']) for r in combined}),7)
                    for row in combined:
                        rate=Decimal(2000) if row['session_id']==self.app.id else Decimal(3250)
                        self.assertEqual(Decimal(row['credit_to_vnd']),rate)
                        self.assertLess(abs(Decimal(row['tong_credit'])-Decimal(row['tong_vnd'])/rate),Decimal('1e-18'))
        target=os.getenv('LA_MONEY_AUDIT_OUT')
        if target:Path(target).write_text(json.dumps(artifact,ensure_ascii=False,indent=2)+'\n')

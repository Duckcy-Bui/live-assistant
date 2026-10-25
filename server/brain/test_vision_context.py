"""T4.97/L02: session/engine thật, provider/voice giả; chỉ ảnh fixture, không API."""
import asyncio
import json
from dataclasses import replace
from decimal import Decimal
from io import BytesIO
from pathlib import Path
import time
import unittest

from PIL import Image
import httpx
from server.brain.async_provider import AsyncProvider
from server.app.session import Frame
from server.brain import test_session as f
from server.brain.test_runtime import MODEL
from server.brain.providers import StreamEvent,Usage

ROOT=Path(__file__).resolve().parents[2]
H55="claude-haiku-5-5"


def jpeg(name):
    with Image.open(ROOT/'tests/fixtures/g2'/name) as im:
        out=BytesIO();im.convert('RGB').save(out,'JPEG',quality=90);return out.getvalue()


class VisionContextTests(unittest.IsolatedAsyncioTestCase):
    setUp=f.SessionTests.setUp
    asyncTearDown=f.SessionTests.asyncTearDown
    partial=f.SessionTests.partial
    final=f.SessionTests.final
    draft_ready=f.SessionTests.draft_ready

    async def asyncSetUp(self):
        await f.SessionTests.asyncSetUp(self)
        self.ledger.cap=Decimal(20000)
        self.engine.rates={**self.engine.rates,H55:dict(self.engine.rates[MODEL])}
        self.engine.policy=replace(self.engine.policy,light_model=H55,light_hedge_model=H55)
        self.brain.policy.frame_change_hint=True
        self.a,self.b=jpeg('general-01.png'),jpeg('general-05.png')
        self.ctx.frame=Frame(self.a,1,1,1,0,0,None,time.monotonic(),time.monotonic(),1)
        self.calls=[]
        async def stream(model,prompt,**kwargs):
            self.calls.append((model,prompt,kwargs))
            text='Ảnh A trước đó có số 120.000 và 20.000.' if len(self.calls)==1 else 'Câu trả lời fixture.'
            yield StreamEvent('text',text=text)
            yield StreamEvent('usage',usage=Usage(100,10))
            yield StreamEvent('done')
        self.provider.stream=stream

    async def ask(self,text):
        await self.brain.on_client({'type':'text_in','text':text})
        await self.brain.draft.task
        return self.calls[-1]

    async def assert_no_current_image(self,call,paused=False):
        model,prompt,kwargs=call
        self.assertEqual(model,H55)
        self.assertIsNone(kwargs['image'])
        self.assertIn('Không có ảnh hiện tại.',prompt)
        self.assertIn('Mô tả màn hình trong lịch sử chỉ thuộc lượt trước',kwargs['system'])
        self.assertIn('không xác nhận màn hình hiện tại',kwargs['system'])
        if paused:self.assertIn('Nhìn đang tạm dừng.',prompt)
        # Body Anthropic cuối không có image block hoặc bytes A/B ẩn trong lịch sử.
        bodies=[]
        def response(req):
            bodies.append(json.loads(req.content))
            return httpx.Response(200,headers={'content-type':'text/event-stream'},
                                  content=b'data: {"type":"message_stop"}\n\n')
        async with httpx.AsyncClient(transport=httpx.MockTransport(response)) as client:
            provider=AsyncProvider(client=client,key_reader=lambda:'fixture-key',
                                   model_requests={H55:{'thinking':{'type':'disabled'}}})
            [event async for event in provider.stream(model,prompt,**kwargs)]
        self.assertEqual(len(bodies),1)
        body=bodies[0]
        self.assertEqual(body['thinking'],{'type':'disabled'})
        for msg in body['messages']:
            if isinstance(msg['content'],list):
                self.assertTrue(all(block['type']=='text' for block in msg['content']))
        self.assertNotIn('Ảnh giống lượt trước',prompt)
        self.assertNotIn('Ảnh hiện tại khác ảnh lượt trước',prompt)

    async def test_l02_a_sent_pause_ack_then_local_b_never_sent_with_history_a(self):
        await self.ask('Màn hình này đang hiện gì?')
        self.assertEqual(self.calls[0][2]['image'],self.a)
        requests=self.ctx.frame_requests
        # AppSession.set_controls: pause làm drop cache và báo brain trước ACK controls.
        self.ctx.controls['vision']='paused';self.ctx.frame=None
        await self.brain.on_client({'type':'controls','vision':'paused','by':'page'})
        self.local_page_image=self.b  # B chỉ đổi trên trang, không vào cache máy chủ.
        cases=json.loads((ROOT/'tests/fixtures/g2/cases.json').read_text())['observation_limits']
        case=next(c for c in cases if c['id']=='L02')
        call=await self.ask(case['question'])
        await self.assert_no_current_image(call,paused=True)
        self.assertTrue(any('120.000' in row['content'] for row in call[2]['history']))
        self.assertEqual(self.ctx.frame_requests,requests)
        self.assertEqual(len(self.calls),2)
        done=[m for m in self.ctx.messages if m['type']=='assistant_done'][-1]
        self.assertFalse(done['with_frame'])
        self.assertTrue(any(m.get('code')=='frame_unavailable' for m in self.ctx.messages))

    async def test_pause_drops_even_retained_fresh_cache(self):
        await self.ask('Màn hình A?')
        self.ctx.controls['vision']='paused'  # Cổng lỗi vẫn giữ A: brain cũng phải bỏ.
        call=await self.ask('Màn hình hiện tại?')
        await self.assert_no_current_image(call,paused=True)
        self.assertIsNotNone(self.ctx.frame)
        self.assertEqual(self.ctx.frame_requests,1)

    async def test_no_ack_drops_cached_a_then_valid_unchanged_restores_image(self):
        await self.ask('Màn hình A?')
        self.ctx.confirm=False
        await self.assert_no_current_image(await self.ask('Cửa sổ này?'))
        self.ctx.confirm=True
        _,prompt,kwargs=await self.ask('Tiếp tục nhìn?')
        self.assertEqual(kwargs['image'],self.a)
        self.assertNotIn('Không có ảnh hiện tại.',prompt)
        self.assertNotIn('Mô tả màn hình trong lịch sử chỉ thuộc lượt trước',kwargs['system'])

    async def test_pause_while_frame_request_pending_never_uses_late_a(self):
        await self.ask('Màn hình A?')
        entered=asyncio.Event();release=asyncio.Event()
        async def request(reason,timeout):
            entered.set();await release.wait();return self.ctx.frame
        self.ctx.request_frame=request
        task=asyncio.create_task(self.ask('Cửa sổ hiện tại?'))
        try:
            await asyncio.wait_for(entered.wait(),f.FIXTURE_TIMEOUT_S)
            self.ctx.controls['vision']='paused';release.set()
            await self.assert_no_current_image(await task,paused=True)
        finally:
            release.set();await asyncio.gather(task,return_exceptions=True)

    async def test_resume_before_final_replaces_paused_draft_with_confirmed_b(self):
        self.ctx.controls['vision']='paused'
        p=self.partial()
        await self.brain.on_voice_event(p);await self.draft_ready()
        await self.assert_no_current_image(self.calls[-1],paused=True)
        self.ctx.controls['vision']='on'
        self.ctx.frame=replace(self.ctx.frame,jpeg=self.b,seq=2)
        await self.brain.on_client({'type':'controls','vision':'on','by':'page'})
        await self.final(p)
        self.assertEqual(len(self.calls),2)
        self.assertEqual(self.calls[-1][2]['image'],self.b)
        self.assertNotIn('Nhìn đang tạm dừng',self.calls[-1][1])
        self.assertNotIn('Không có ảnh hiện tại.',self.calls[-1][2]['system'])

"""T5.86: controller thật, provider/ảnh giả; metadata phải bám đúng ảnh LLM."""
import asyncio
# Watchdog fixture cho Event/task/SQLite dưới tải; không phải hạn nghiệp vụ.
from server.brain.test_session import FIXTURE_TIMEOUT_S
from types import SimpleNamespace
import unittest

from . import test_observe as fixtures
from .testing_timers import ManualTimers


class CursorFrameTests(unittest.IsolatedAsyncioTestCase):
    setUp = fixtures.ObserveTests.setUp
    asyncTearDown = fixtures.ObserveTests.asyncTearDown
    candidate = fixtures.ObserveTests.candidate
    finish = fixtures.ObserveTests.finish

    async def asyncSetUp(self):
        await fixtures.ObserveTests.asyncSetUp(self)
        base=self.ctx.request_frame
        self.frame_seq=7
        async def frame(*args,**kwargs):
            result=await base(*args,**kwargs)
            if result is not None:
                result.seq=self.frame_seq; self.frame_seq+=1; result.epoch=3
            return result
        self.ctx.request_frame=frame

    def bound_meta(self,**changes):
        return {**self.meta,'candidate_ref':{'seq':7,'source_epoch':1,'baseline_id':1,'revision':1},
                'candidate_change_bp':1,'candidate_tile_max_bp':100,**changes}

    async def run_with_replacement(self, jpeg, *, meta=None, epoch=3, stale=False, advance=0):
        self.engine.timers = ManualTimers()
        self.provider.answer = fixtures.SPEAK
        self.provider.wait = asyncio.Event()
        await self.candidate()
        await asyncio.wait_for(self.provider.entered.wait(), FIXTURE_TIMEOUT_S)
        self.clock.advance(advance)
        self.ctx.frame = SimpleNamespace(jpeg=jpeg, observe=dict(self.meta) if meta is None else meta,
            last_confirmed_mono=self.clock.mono()-(3 if stale else 0), diff_bp=1, seq=8, epoch=epoch)
        self.provider.wait.set()
        await self.finish()

    async def test_tiny_frame_change_without_bound_metadata_still_discards(self):
        await self.run_with_replacement(self.image + b'-cursor-only-fixture')
        self.assertEqual(len(self.provider.calls), 1)
        self.assertFalse(self.voice.streams)
        self.assertEqual(self.resets[-1][1], 'frame_changed')
        self.assertGreater(self.ledger.snapshot()['total_vnd'], 0)
        self.assertEqual(self.ledger.observe_snapshot(self.p)['views'], 1)

    async def test_new_sequence_with_same_jpeg_can_speak(self):
        await self.run_with_replacement(self.image)
        self.assertEqual(len(self.voice.streams), 1)
        self.assertEqual(self.resets[-1][1], 'spoken')

    async def test_cursor_frame_bound_to_actual_llm_image_can_speak(self):
        await self.run_with_replacement(self.image+b'-cursor',meta=self.bound_meta())
        self.assertEqual(len(self.voice.streams),1)
        self.assertEqual(len(self.provider.calls),1)
        self.assertEqual(self.resets[-1][1],'spoken')

    async def test_same_bytes_from_other_epoch_cannot_speak(self):
        await self.run_with_replacement(self.image,epoch=4,meta=self.bound_meta())
        self.assertFalse(self.voice.streams)
        self.assertEqual(self.resets[-1][1],'frame_changed')

    async def test_accumulated_change_from_candidate_discards_despite_small_last_delta(self):
        # FRAME_IN.diff_bp=1 chỉ so khung liền trước, không phủ định đổi tích lũy.
        await self.run_with_replacement(self.image+b'-new-content',
            meta=self.bound_meta(candidate_change_bp=800,candidate_tile_max_bp=0))
        self.assertFalse(self.voice.streams)
        self.assertEqual(self.resets[-1][1],'frame_changed')
        self.assertEqual(len(self.provider.calls),1)
        self.assertGreater(self.ledger.snapshot()['total_vnd'],0)

    async def test_candidate_frame_seq_hint_is_not_anchor(self):
        self.meta['frame_seq']=6
        await self.run_with_replacement(self.image+b'-cursor',meta=self.bound_meta())
        self.assertEqual(len(self.voice.streams),1)
        self.assertEqual(self.provider.calls[0][2]['image'],self.image)

    async def test_stale_recheck_without_confirmation_cannot_speak(self):
        old=self.ctx.request_frame
        async def frame(*args,**kwargs):
            if self.frame_seq>7: self.ctx.confirm=False
            return await old(*args,**kwargs)
        self.ctx.request_frame=frame
        await self.run_with_replacement(self.image+b'-cursor',meta=self.bound_meta(),stale=True)
        self.assertEqual(len(self.frames),2)
        self.assertFalse(self.voice.streams)

    async def test_fresh_cursor_frame_avoids_unnecessary_second_frame(self):
        await self.run_with_replacement(self.image+b'-cursor',meta=self.bound_meta(),advance=3)
        self.assertEqual(len(self.frames),1)
        self.assertEqual(len(self.voice.streams),1)

    async def test_stale_changed_frame_recheck_keeps_original_reference(self):
        old=self.ctx.request_frame
        async def frame(*args,**kwargs):
            if self.frame_seq>7:
                self.image+=b'-cursor-recheck'
                self.meta.update(self.bound_meta())
                # Baseline đã xuống dưới gate, nhưng so ảnh LLM chỉ đổi1bp.
                self.meta['change_bp']=799
            return await old(*args,**kwargs)
        self.ctx.request_frame=frame
        await self.run_with_replacement(self.image+b'-cursor',meta=self.bound_meta(),stale=True)
        self.assertEqual(len(self.frames),2)
        self.assertEqual(len(self.voice.streams),1)

    async def test_bad_recheck_reference_cannot_speak(self):
        old=self.ctx.request_frame
        async def frame(*args,**kwargs):
            if self.frame_seq>7:
                self.image+=b'-cursor'
                self.meta.update(self.bound_meta(candidate_ref={'seq':8,'source_epoch':1,'baseline_id':1,'revision':1}))
            return await old(*args,**kwargs)
        self.ctx.request_frame=frame
        await self.run_with_replacement(self.image+b'-cursor',meta=self.bound_meta(),stale=True)
        self.assertEqual(len(self.frames),2)
        self.assertFalse(self.voice.streams)

    def test_thresholds_refs_and_invalid_values_fail_closed(self):
        from .observe import Candidate
        original=SimpleNamespace(jpeg=b'fixture',seq=7,epoch=3)
        c=Candidate(self.meta,0,self.brain.profile,(1,1,1))
        def accepts(meta,seq=8):
            latest=SimpleNamespace(jpeg=b'fixture-cursor',seq=seq,epoch=3,observe=meta)
            return self.obs._same_candidate_frame(c,original,latest)
        for change,tile,expected in [(0,10000,True),(99,10000,True),(100,2499,True),
                                     (100,2500,False),(799,2499,True),(800,0,False)]:
            with self.subTest(change=change,tile=tile):
                self.assertEqual(accepts(self.bound_meta(candidate_change_bp=change,candidate_tile_max_bp=tile)),expected)
        for key,value in [('candidate_ref',None),('candidate_ref',{'seq':7}),
                          ('candidate_change_bp',True),('candidate_change_bp',float('nan')),
                          ('candidate_change_bp',1.5),
                          ('candidate_tile_max_bp',10001),('candidate_change_bp',-1),
                          ('stable_ms',1999),('visible',False),('revision',2)]:
            with self.subTest(key=key,value=value): self.assertFalse(accepts(self.bound_meta(**{key:value})))
        for key in ('seq','source_epoch','baseline_id','revision'):
            ref=dict(self.bound_meta()['candidate_ref']);ref[key]+=1
            with self.subTest(wrong_ref=key): self.assertFalse(accepts(self.bound_meta(candidate_ref=ref)))
        ref=dict(self.bound_meta()['candidate_ref']);ref['revision']=True
        self.assertFalse(accepts(self.bound_meta(candidate_ref=ref)))

    def test_candidate_gate_uses_configured_thresholds(self):
        from dataclasses import replace
        self.obs.policy=replace(self.p,change_bp=900,small_change_bp=200,tile_change_bp=3000)
        self.assertFalse(self.obs._content_changed(800,0))
        self.assertFalse(self.obs._content_changed(100,2500))
        self.assertTrue(self.obs._content_changed(900,0))
        self.assertTrue(self.obs._content_changed(200,3000))

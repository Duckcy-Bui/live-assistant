"""T5.70 finalizer: tất cả cổng giả, không HTTP/server/model."""
from decimal import Decimal
from types import SimpleNamespace
import unittest

from .t570_finalize import RunFinalizer, settle_offsets, validate_usage


KEY_PATH = '~/.config/shopaikey/live-assistant.key'


def sample(vnd='10'):
    return dict(at='2026-10-23T17:00:00+07:00', scope='live-assistant-key',
                key_path=KEY_PATH, day='2026-10-23', day_basis='local_window_cumulative_key',
                credit_to_vnd='1000', total_usage_cents=str(Decimal(vnd) / 10), total_vnd=vnd)


class UsageTests(unittest.TestCase):
    def test_explicit_schedule_only(self):
        self.assertEqual(settle_offsets([0, 10, 30]), (0., 10., 30.))
        for bad in (None, [], [1], [0, 0], [0, -1], [0, True], [0, float('inf')]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                settle_offsets(bad)

    def test_scope_day_exchange_and_cents_exact(self):
        def check(value):
            return validate_usage(value, day='2026-10-23', key_path=KEY_PATH, credit_to_vnd=1000)
        self.assertEqual(check(sample()), sample())
        for changes in ({'key_path':'~/.config/shopaikey/key'}, {'day':'2026-10-24'},
                        {'day_basis':'shop_claim'}, {'credit_to_vnd':'3250'},
                        {'total_vnd':'NaN'}, {'total_vnd':'11'}, {'scope':'another-key'}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                check({**sample(), **changes})
        self.assertNotIn('untrusted_extra', check({**sample(), 'untrusted_extra':'discard-me'}))


class FinalizerTests(unittest.IsolatedAsyncioTestCase):
    def setup_run(self, *, statuses=('estimated',), clean=True, samples=None, offsets=(0,30)):
        calls = []
        rows = {str(i):dict(vnd='10',status=status) for i,status in enumerate(statuses)}
        budget = SimpleNamespace(day='2026-10-23', shop_baseline=Decimal(0), shop_delta=Decimal(0),
                                 run_cap=Decimal(1500), reason=None, owners=set(rows))
        def stop(reason):
            if budget.reason is None: budget.reason=reason
        budget.stop=stop
        budget.ledger=SimpleNamespace(day=lambda:budget.day,
                                     cost_snapshot=lambda ids:dict(requests=rows))
        async def stop_turns(): calls.append('stop_new_turns')
        async def shutdown():
            calls.append('shutdown')
            return {'stopped':True}
        async def drain():
            calls.append('drain')
            return dict(pending_ids=[] if clean else ['pending'],reserved_count=0,
                        reserved_vnd=0,engine_pending=not clean,speech_pending=False)
        responses=iter(samples or [sample(), sample()])
        async def usage():
            calls.append('usage')
            response=next(responses)
            if isinstance(response,Exception): raise response
            return response
        async def wait_until(offset): calls.append(('wait',offset))
        finalizer=RunFinalizer(budget=budget,driver=SimpleNamespace(drain=drain),
            controller=SimpleNamespace(stop_new_turns=stop_turns,shutdown=shutdown),
            usage=usage,wait_until=wait_until,save=lambda:calls.append('save'),
            key_path=KEY_PATH,credit_to_vnd=1000,offsets=offsets)
        return finalizer,budget,calls

    async def test_order_and_no_automatic_acceptance_or_slot_release(self):
        finalizer,_,calls=self.setup_run()
        result=await finalizer.finish({})
        self.assertEqual([x for x in calls if x!='save'],
            ['stop_new_turns','drain','shutdown',('wait',0.),'usage',('wait',30.),'usage'])
        self.assertEqual(result['state'],'SNAPSHOTS_COMPLETE')
        self.assertTrue(result['eligible_for_reconciliation_review'])
        self.assertTrue(result['snapshots_equal'])
        self.assertFalse(result['reconciled'])
        self.assertFalse(result['may_release_slot'])
        self.assertIsNone(result['billing_window_complete'])
        with self.assertRaisesRegex(ValueError,'already_started'):
            await finalizer.finish({})

    async def test_pending_never_shutdown_or_usage(self):
        finalizer,budget,calls=self.setup_run(clean=False)
        result=await finalizer.finish({})
        self.assertEqual(result['state'],'BLOCKED_DRAIN')
        self.assertNotIn('shutdown',calls)
        self.assertNotIn('usage',calls)
        self.assertEqual(budget.reason,'finalization_pending')

    async def test_usage_error_no_retry_no_exception_contents(self):
        finalizer,_,calls=self.setup_run(samples=[RuntimeError('do-not-save-this')])
        result=await finalizer.finish({})
        self.assertEqual(calls.count('usage'),1)
        self.assertEqual(result['state'],'BLOCKED_ERROR')
        self.assertNotIn('do-not-save-this',repr(result))
        self.assertEqual(result['error_phase'],'usage')

    async def test_unknown_stays_in_total_even_when_arithmetic_matches(self):
        finalizer,_,_=self.setup_run(statuses=('unknown',))
        result=await finalizer.finish({})
        self.assertEqual(result['unknown_vnd'],'10')
        self.assertEqual(result['ledger_vnd'],'10')
        self.assertTrue(result['within_10pct_arithmetic'])
        self.assertFalse(result['eligible_for_reconciliation_review'])

    async def test_decrease_against_last_run_checkpoint_is_warning_and_keeps_max(self):
        finalizer,budget,calls=self.setup_run()
        budget.shop_delta=Decimal(11)
        result=await finalizer.finish({})
        self.assertEqual(result['state'],'SNAPSHOTS_COMPLETE')
        self.assertEqual(calls.count('usage'),2)
        self.assertEqual(result['warnings'][0]['code'],'usage_decreased')
        self.assertEqual(result['max_seen_delta_vnd'],'11')
        self.assertEqual(result['final_delta_vnd'],'10')
        self.assertEqual(budget.shop_delta,Decimal(11))
        self.assertTrue(result['eligible_for_reconciliation_review'])

    async def test_all_three_samples_increasing_and_decreasing_final_drives_math(self):
        for values in (('8','9','10'), ('11','10.5','10')):
            with self.subTest(values=values):
                f,b,calls=self.setup_run(samples=[sample(v) for v in values],offsets=(0,30,120))
                result=await f.finish({})
                self.assertEqual(calls.count('usage'),3)
                self.assertEqual([s['total_vnd'] for s in result['snapshots']],list(values))
                self.assertEqual([s['offset_s'] for s in result['snapshots']],[0,30,120])
                self.assertEqual(result['shop_delta_vnd'],'10')
                self.assertEqual(result['diff_vnd'],'0')
                self.assertEqual(Decimal(result['max_seen_delta_vnd']),max(map(Decimal,values)))
                self.assertEqual(len(result['warnings']),2 if values[0]=='11' else 0)
                self.assertTrue(result['eligible_for_reconciliation_review'])

    async def test_below_baseline_is_retained_then_blocks_no_next_get(self):
        f,b,calls=self.setup_run(samples=[sample('110'),sample('99'),sample('111')],offsets=(0,30,120))
        b.shop_baseline=Decimal(100)
        result=await f.finish({})
        self.assertEqual(result['state'],'BLOCKED_ERROR')
        self.assertEqual(result['error_code'],'usage_below_baseline')
        self.assertEqual(calls.count('usage'),2)
        self.assertEqual([s['total_vnd'] for s in result['snapshots']],['110','99'])
        self.assertEqual(result['final_delta_vnd'],'-1')
        self.assertEqual(result['max_seen_delta_vnd'],'10')
        self.assertFalse(result['reconciled'])

    async def test_max_crosses_cap_then_correction_cannot_clear_stop(self):
        f,b,calls=self.setup_run(samples=[sample('12'),sample('11'),sample('10')],offsets=(0,30,120))
        b.run_cap=Decimal(12)
        result=await f.finish({})
        self.assertEqual(calls.count('usage'),3)
        self.assertEqual(result['max_seen_delta_vnd'],'12')
        self.assertEqual(result['shop_delta_vnd'],'10')
        self.assertTrue(result['within_10pct_arithmetic'])
        self.assertEqual(result['run_error'],'shop_cap')
        self.assertFalse(result['eligible_for_reconciliation_review'])

    async def test_http_code_is_safe_but_arbitrary_error_contents_are_not(self):
        for code,expected in (('usage_http_502','usage_http_502'),
                              ('usage_http_502 secret','unexpected_error')):
            with self.subTest(code=code):
                f,b,calls=self.setup_run(samples=[ValueError(code)])
                result=await f.finish({})
                self.assertEqual(result['error_code'],expected)
                self.assertNotIn('secret',repr(result))

    async def test_wrong_day_or_cap_does_not_qualify(self):
        finalizer,budget,_=self.setup_run()
        budget.ledger.day=lambda:'2026-10-24'
        self.assertEqual((await finalizer.finish({}))['state'],'BLOCKED_ERROR')
        finalizer,budget,_=self.setup_run()
        budget.run_cap=Decimal(10)
        result=await finalizer.finish({})
        self.assertEqual(result['run_error'],'shop_cap')
        self.assertFalse(result['eligible_for_reconciliation_review'])

    async def test_shutdown_not_confirmed_never_usage(self):
        finalizer,_,calls=self.setup_run()
        async def no_shutdown(): return {'stopped':False}
        finalizer.controller.shutdown=no_shutdown
        result=await finalizer.finish({})
        self.assertEqual(result['state'],'BLOCKED_ERROR')
        self.assertEqual(result['error_phase'],'shutdown')
        self.assertNotIn('usage',calls)

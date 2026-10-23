import unittest

from .t570_readiness import wait_readiness, ReadinessBlocked
from .test_t570_guards import healthy_fixture


class Clock:
    def __init__(self): self.t=0
    def now(self): return self.t
    async def sleep(self, seconds): self.t+=seconds


class ReadinessTests(unittest.IsolatedAsyncioTestCase):
    async def test_ready_then_strict_health_without_wait(self):
        calls=[];clock=Clock()
        async def fetch(path):
            calls.append(path)
            return 200, {'ready':True} if path=='/ready' else healthy_fixture()
        result=await wait_readiness(fetch,clock=clock.now,sleep=clock.sleep)
        self.assertTrue(result['ok']);self.assertEqual(calls,['/ready','/health'])
        self.assertEqual(clock.t,0)

    async def test_503_until_ready_then_worker_restart_and_recovery(self):
        clock=Clock()
        async def fetch(path):
            if path=='/ready':return (503,{'ready':False}) if clock.t<2 else (200,{'ready':True})
            state=healthy_fixture()
            if clock.t<5:state.update(status='degraded',vieneu={'state':'restarting','pid':None})
            return 200,state
        result=await wait_readiness(fetch,clock=clock.now,sleep=clock.sleep)
        self.assertTrue(result['ok']);self.assertEqual(clock.t,5)

    async def test_ready_timeout_180_no_restart_or_retry(self):
        clock=Clock();calls=[]
        async def fetch(path):calls.append(path);return 503,{'ready':False}
        with self.assertRaisesRegex(ReadinessBlocked,'readiness_timeout'):
            await wait_readiness(fetch,clock=clock.now,sleep=clock.sleep)
        self.assertEqual(clock.t,180);self.assertEqual(set(calls),{'/ready'})

    async def test_worker_only_gets_30_seconds(self):
        clock=Clock()
        async def fetch(path):
            return (200,{'ready':True}) if path=='/ready' else (200,
                {**healthy_fixture(),'status':'degraded','vieneu':{'state':'restarting','pid':None}})
        with self.assertRaisesRegex(ReadinessBlocked,'worker_restart_timeout'):
            await wait_readiness(fetch,clock=clock.now,sleep=clock.sleep)
        self.assertEqual(clock.t,30)

    async def test_nonrestart_degraded_bad_health_or_error_block_no_wait(self):
        for reply in ((200,[]),(503,{}),(200,{**healthy_fixture(),'status':'degraded'}),RuntimeError('private')):
            with self.subTest(reply=type(reply).__name__):
                clock=Clock();calls=[]
                async def fetch(path):
                    calls.append(path)
                    if path=='/ready':return 200,{'ready':True}
                    if isinstance(reply,Exception):raise reply
                    return reply
                with self.assertRaises(ReadinessBlocked) as err:
                    await wait_readiness(fetch,clock=clock.now,sleep=clock.sleep)
                self.assertNotIn('private',str(err.exception))
                self.assertEqual(clock.t,0);self.assertEqual(calls,['/ready','/health'])

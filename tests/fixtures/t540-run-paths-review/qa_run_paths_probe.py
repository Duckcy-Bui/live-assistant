"""243d6b8: nhánh live với GO/transport/key/ledger giả; không socket hoặc dữ liệu thật."""
import copy,json,unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch
import httpx
from server.brain import probe_t540 as P
from server.brain import test_probe_t540 as F
from server.brain import test_t540_approval as A

class Wire(httpx.AsyncBaseTransport):
    def __init__(self):self.shop=F.Shop();self.seen=[]
    async def handle_async_request(self,req):
        self.seen.append((req.method,req.url.path));return await self.shop(req)
    async def aclose(self):pass

class RunPathsReview(unittest.IsolatedAsyncioTestCase):
    asyncSetUp=F.ProbeTests.asyncSetUp
    grant=A.GoTests.grant
    def opts(self):
        a=self.grant()
        return dict(plan=self.plan,images=self.images,cfg=replace(self.cfg,main_root=a.main_root),
                    go_ref='OFFLINE-NOT-GO',expected_plan=self.plan['plan_sha256'],max_run_vnd=60,
                    ledger=self.ledger,clean_before=True,slot_path=self.root/'slot',sleep=F.no_sleep,approval=a)
    async def no_io(self,expected,**overrides):
        opts=self.opts();opts.update(overrides);opts['ledger']=None
        with patch.object(P,'BudgetLedger',side_effect=AssertionError('ledger_before_paths')), \
             patch.object(P,'RunSlot',side_effect=AssertionError('slot_before_paths')), \
             patch.object(P,'PinnedKey',side_effect=AssertionError('key_before_paths')), \
             patch.object(P.httpx,'AsyncClient',side_effect=AssertionError('http_before_paths')), \
             self.assertRaises(expected):
            await P.execute(**opts,transport=Wire())
    async def fake_live(self,**overrides):
        opts=self.opts();opts.update(overrides);calls=[]
        class Key:
            def __init__(self,slot):self.slot=slot
            def __call__(self):self.slot.require();calls.append('fake');return 'FAKE_ONLY_NO_REAL_KEY'
        w=Wire()
        with patch.object(P,'PinnedKey',Key):r=await P.execute(**opts,transport=w)
        return r,w,calls
    async def test_omitted_overrides_use_plan_and_preserve_old_evidence(self):
        old=self.root/'historical-24.json';old.write_bytes(b'FIXTURE_HISTORY_24')
        r,w,calls=await self.fake_live()
        self.assertEqual((r['state'],r['post_count']),('complete',3));self.assertTrue(calls)
        self.assertEqual(old.read_bytes(),b'FIXTURE_HISTORY_24')
        for name in ('output','fence'):self.assertTrue(Path(self.plan['run_paths'][name]).is_file())
        self.assertEqual(json.loads(Path(self.plan['run_paths']['output']).read_text())['plan']['run_paths'],self.plan['run_paths'])
        self.assertTrue(r['slot_released']);self.assertFalse((self.root/'slot').exists())
    async def test_overrides_do_not_escape_go_pins(self):
        for name in ('output','fence'):
            with self.subTest(name=name):await self.no_io(ValueError,**{name:self.root/(name+'-different')})
        self.assertFalse(Path(self.plan['run_paths']['output']).exists());self.assertFalse(Path(self.plan['run_paths']['fence']).exists())
    async def test_existing_output_stops_before_any_sensitive_constructor(self):
        old=Path(self.plan['run_paths']['output']);old.write_bytes(b'HISTORY')
        await self.no_io(FileExistsError)
        self.assertEqual(old.read_bytes(),b'HISTORY');self.assertFalse(Path(self.plan['run_paths']['fence']).exists())
    async def test_existing_hardlinked_fence_is_not_changed(self):
        import os
        target=self.root/'history';target.write_bytes(b'HISTORY')
        os.link(target,self.plan['run_paths']['fence'])
        await self.no_io(FileExistsError)
        self.assertEqual(target.read_bytes(),b'HISTORY');self.assertFalse(Path(self.plan['run_paths']['output']).exists())
    async def test_parent_symlink_and_dangling_leaf_are_rejected(self):
        f=Path(self.plan['run_paths']['fence']);f.symlink_to(self.root/'absent')
        await self.no_io(ValueError)
        self.assertTrue(f.is_symlink());self.assertFalse((self.root/'absent').exists())
    async def test_output_creation_race_still_does_not_open_http(self):
        output=Path(self.plan['run_paths']['output']);original=P.exclusive_json
        def race(path,value):
            output.write_bytes(b'RACE_FIXTURE_HISTORY');return original(path,value)
        with patch.object(P,'exclusive_json',race):r,w,calls=await self.fake_live()
        self.assertEqual((r['post_count'],w.seen,calls),(0,[],[]))
        self.assertEqual(output.read_bytes(),b'RACE_FIXTURE_HISTORY');self.assertTrue(r['slot_released'])
        self.assertEqual(r['state'],'runner_error')
    async def test_changed_pinned_path_without_new_go_is_rejected(self):
        original=self.plan
        self.plan=copy.deepcopy(original);self.plan['run_paths']['fence']=str(self.root/'new-fence')
        self.plan['plan_sha256']=P.sha(P.canonical({k:v for k,v in self.plan.items() if k!='plan_sha256'}))
        opts=self.opts();self.plan=original;opts['approval']=self.grant()
        with patch.object(P,'BudgetLedger',side_effect=AssertionError('ledger')),self.assertRaises(ValueError):
            await P.execute(**opts,transport=Wire())

if __name__=='__main__':unittest.main()

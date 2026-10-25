import asyncio
from dataclasses import replace
from pathlib import Path
import tempfile
import tomllib
import unittest
from unittest.mock import patch

from server.brain.app_adapter import make_brain_factory
from server.brain.ledger import BudgetLedger
from server.brain.session import BrainSession
from server.brain.test_runtime import FakeProvider, MODEL, RATES
from server.brain.test_session import FakeContext, FakeVoice, FIXTURE_TIMEOUT_S

ROOT=Path(__file__).resolve().parents[2]
PRICING={'pricing_version':'fixture','groups':[{'name':'claude_code_max','models':[
    {'name':MODEL,**RATES[MODEL]}, {'name':'claude-haiku-5-5',**RATES[MODEL]}, {'name':'claude-sonnet-5-5',**RATES[MODEL]}]},
    {'name':'claude_code','models':[{'name':MODEL,**RATES[MODEL]}]}]}


class AdapterTests(unittest.IsolatedAsyncioTestCase):
    async def test_app_wiring_calls_sync_adapter_and_returns_real_brain_factory(self):
        from server.app.wiring import brain_factory
        with tempfile.TemporaryDirectory(dir=ROOT/'server/brain') as folder:
            conf=tomllib.loads((ROOT/'config/config.toml').read_text())
            conf['cost']['ledger_path']=str(Path(folder)/'ledger.sqlite3')
            conf['cost']['trace_path']=str(Path(folder)/'trace.jsonl')
            with patch('server.brain.app_adapter.fetch_pricing',return_value=PRICING) as get:
                factory=brain_factory('real',conf=conf)
            get.assert_called_once_with('https://api.shopaikey.com/pricing')
            provider=FakeProvider([.001])
            factory.provider_factory=lambda:provider
            ctx,voice=FakeContext(),FakeVoice();ctx.controls['vision']='off'
            brain=factory(ctx,voice);voice.brain=brain
            self.assertIsInstance(brain,BrainSession)
            await brain.on_client({'type':'text_in','text':'Câu fixture.'})
            await asyncio.wait_for(asyncio.shield(brain.draft.task),FIXTURE_TIMEOUT_S)
            self.assertEqual(provider.calls,1)
            self.assertEqual(len(brain.history),2)
            self.assertTrue(factory.ledger.snapshot()['total_vnd']>0)
            await brain.close()

    async def test_injected_pricing_does_not_fetch_or_read_key(self):
        conf=tomllib.loads((ROOT/'config/config.toml').read_text())
        with tempfile.TemporaryDirectory(dir=ROOT/'server/brain') as folder:
            ledger=BudgetLedger(Path(folder)/'ledger.sqlite3')
            with patch('server.brain.app_adapter.fetch_pricing',side_effect=AssertionError('network')), \
                 patch('server.brain.async_provider.read_shop_key',side_effect=AssertionError('key')):
                factory=make_brain_factory(conf,pricing=PRICING,ledger=ledger,trace=lambda e:None)
            self.assertIs(factory.ledger,ledger)

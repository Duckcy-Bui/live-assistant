"""Probe QA độc lập cho đổi condition, mồi và telemetry muộn; chỉ SQLite giả."""
import asyncio
import os
from pathlib import Path
from types import SimpleNamespace

import pytest

from server.brain.ledger import BudgetLedger
from server.brain.runner_t570 import execute
from server.brain.stt_metadata import SttMeasurements
from server.brain.t570_budget import ExperimentBudget
from server.brain.t570_plan import build_plan
from server.brain.t570_provider_policy import ProviderFailures

ROOT=Path(__import__('server.brain.t570_plan',fromlist=['x']).__file__).resolve().parents[2]
assert ROOT==Path(os.environ['QA_L63_PEER_ROOT'])


@pytest.mark.parametrize('guard,expected',[(None,3),('ack_callback_errors',1),('connection_closed_early',1),('unknown',1)])
def test_q8_three_warmups_share_failure_and_money_gates(tmp_path,guard,expected):
    async def run():
        plan,cats=build_plan(ROOT,study='q8')
        ledger=BudgetLedger(tmp_path/'ledger.db',20000)
        budget=ExperimentBudget(ledger,study='q8',run_cap=3000,arm_cap=1000)
        policy=ProviderFailures(budget)
        calls=[];pending={};saved=[]
        class Driver:
            offline_fixture=True
            binding=SimpleNamespace(provider_failures=policy)
            async def select(self,pair,arm,*args):
                assert not pending
                self.origin=dict(pair=pair['pair'],case_id=pair['case_id'],arm=arm,session_id='s-'+arm)
                if guard=='connection_closed_early' and calls:
                    saved[-1]['connection_closed_early']=True
            async def drain(self):
                for rid,arm in list(pending.items()):
                    if guard=='unknown':ledger.mark_unknown(rid)
                    else:ledger.settle(rid,1,'estimated')
                    pending.pop(rid)
                return dict(pending_ids=[],reserved_count=0,reserved_vnd=0)
            def validate_fixture(self,row):return None
            async def run(self,pair,report,after,admitted):
                saved.append(report)
                assert admitted()
                rid='request-'+self.origin['arm']
                assert await budget.arm(self.origin['arm']).reserve(rid,2)
                calls.append(self.origin['arm']);pending[rid]=self.origin['arm']
                policy.observe(self.origin,1,'first_text_timeout')
                policy.observe(self.origin,1,'first_text_timeout')  # warning/end cùng lượt.
                if guard=='ack_callback_errors':report['ack_callback_errors']=['fixture']
                return {**self.origin,'turn':1,'answer':'','interrupted':True}
        async def usage():
            total=sum(float(r['vnd']) for r in ledger.cost_snapshot(budget.owners)['requests'].values())
            return dict(day=ledger.day(),scope='live-assistant-key',total_vnd=100+total)
        report=await execute(plan,cats,budget,Driver(),usage,output=tmp_path/'output.json',
                             fence=tmp_path/'fence.json',expected_plan=plan['sha256'],go_ref='QA fixture only')
        assert calls==['B','BC','BCH'][:expected]
        assert len(policy.events)==expected  # Không reset và không đếm warning+end hai lần.
        assert all(r['status']=='UNRUN' for r in report['schedule'])
        assert len(ledger.snapshot()['requests'])==expected
        if guard is None:
            assert budget.reason=='provider_error_limit'
            assert all(r['status']=='FAILED' for r in report['warmup_results'])
        elif guard=='unknown':
            assert ledger.snapshot()['unknown_vnd']==2
        else:assert budget.reason=='transport_or_health_error'
        assert not pending
    asyncio.run(run())


def test_old_hint_does_not_attach_to_new_condition_same_turn():
    m=SttMeasurements()
    base=dict(type='user.utterance',turn=1,stt_wait_ms=0,stt_early_busy_at_commit=False,voice_after_pause_ms=0)
    m.observe(dict(base,stt_source='full'),dict(arm='B',session_id='new',case_id='D01',pair=7))
    m.observe(dict(base,stt_source='hint',stt_hint_used=True),dict(arm='BCH',session_id='old',case_id='D01',pair=7))
    report=dict(results=[dict(arm='B',session_id='new',turn=1),dict(arm='BCH',session_id='old',turn=1)])
    m.update_report(report)
    assert report['results'][0]['stt_metadata']['stt_source']=='full'
    assert 'stt_hint_used' not in report['results'][0]['stt_metadata']
    assert report['results'][1]['stt_metadata']['stt_hint_used'] is True
    m.observe(dict(base,stt_source='early',stt_hint_used=False),dict(arm='BCH',session_id='old'))
    m.update_report(report)
    assert report['results'][1]['stt_metadata_status']=='conflict'
    assert report['results'][1]['stt_metadata']['stt_source'] is None
    assert report['results'][0]['stt_metadata_status']=='matched'

"""Tiến trình cha không nạp voice: đợi con thoát, kiểm sạch rồi đối soát."""
import asyncio
import json
import os
from pathlib import Path
import subprocess
import sys
from decimal import Decimal
from types import SimpleNamespace

from .bench_t478 import Journal
from .ledger import BudgetLedger, money
from .t570_budget import ExperimentBudget
from .t570_environment import EnvironmentGuard
from .t570_entrypoint import SHARED_SLOT, ledger_admission
from .t570_finalize import RunFinalizer
from .t570_slot import RunSlot
from .t570_usage import PinnedKey, ShopUsage, KEY_PATH


class ExitedController:
    def __init__(self, process, report, environment, runtime, port):
        self.process,self.report,self.environment=process,report,environment
        self.runtime,self.port=runtime,port
        self.shutdown_mono=None

    async def stop_new_turns(self):
        if self.process.poll() is None:raise ValueError('child_not_exited')

    async def shutdown(self):
        if self.process.poll()!=0 or self.report.get('child_shutdown',{}).get('stopped') is not True:
            return {'stopped':False,'reason':'child_shutdown_unconfirmed'}
        try:
            evidence=await self.environment.check('after_child_exit',runtime_dir=self.runtime,port=self.port)
        except ValueError:
            return {'stopped':False,'reason':'gpu_socket_or_listener_not_clean',
                    'checks':self.environment.checks}
        self.shutdown_mono=asyncio.get_running_loop().time()
        return {'stopped':True,'child_pid':self.process.pid,'child_exit':0,'environment':evidence}

    async def wait_until(self, offset):
        if self.shutdown_mono is None:raise ValueError('settle_before_cleanup')
        await asyncio.sleep(max(0,self.shutdown_mono+offset-asyncio.get_running_loop().time()))


def restored_budget(config, plan, ledger, report):
    saved=report.get('budget_state',{})
    if saved.get('day')!=ledger.day() or report.get('plan',{}).get('sha256')!=plan['sha256']:
        raise ValueError('child_report_day_or_plan_changed')
    budget=ExperimentBudget(ledger,run_cap=plan['max_run_vnd'],arm_cap=plan['max_arm_vnd'])
    owners=saved.get('owners')
    if not isinstance(owners,dict) or any(not isinstance(k,str) or v not in {'A','B'} for k,v in owners.items()):
        raise ValueError('child_owners_invalid')
    if (set(report.get('ledger_requests',{}))!=set(owners) or
            set(ledger.cost_snapshot(owners)['requests'])!=set(owners)):
        raise ValueError('child_cohort_mismatch')
    budget.owners=dict(owners)
    budget.shop_baseline=money(saved['shop_baseline'])
    budget.shop_delta=money(saved['shop_delta'])
    budget.reason=saved.get('reason')
    return budget


async def finish_exited_child(config, plan, ledger, process, report, slot, key_reader, output,
                              *, environment=None, transport=None, wait_until=None):
    """Ports inject cho CPU. Không gọi GET khi con còn sống/chưa sạch GPU/socket."""
    budget=restored_budget(config,plan,ledger,report)
    runtime=Path(config.main_root)/'data'/('t570-'+plan['sha256'][:12])
    controller=ExitedController(process,report,environment or EnvironmentGuard(),runtime,plan['execution']['port'])
    async def drain():
        snapshot=ledger.cost_snapshot(budget.owners)['requests']
        result=dict(report.get('final_drain') or {})
        result['reserved_count']=ledger_admission(ledger)['reserved_count']
        result['reserved_vnd']=sum(float(r['vnd']) for r in snapshot.values() if r['status']=='reserved')
        if process.poll() is None:result['engine_pending']=True
        return result
    journal=Journal.__new__(Journal);journal.path=Path(output);journal.data=report
    usage=ShopUsage(slot=slot,key_reader=key_reader,day=ledger.day,
                    credit_to_vnd=config.cost['credit_to_vnd'],transport=transport)
    finalizer=RunFinalizer(budget=budget,driver=SimpleNamespace(drain=drain),controller=controller,
        usage=usage,wait_until=wait_until or controller.wait_until,save=journal.save,
        key_path=KEY_PATH,credit_to_vnd=config.cost['credit_to_vnd'],offsets=plan['execution']['settle_s'])
    await finalizer.finish(report)
    return report


async def parent_run(config, pricing_path, plan_path, plan, approval, output, *, clean_before):
    """Chỉ CLI đã qua cờ+GO gọi. Không kill con; Ctrl-C giữ slot và con tự drain."""
    grant=approval.verify(plan,__import__('datetime').datetime.now().astimezone().date().isoformat())
    ledger=BudgetLedger(Path(config.cost['ledger_path']),cap_vnd=config.cost['daily_vnd'])
    admission=ledger_admission(ledger)
    data=Path(config.main_root)/'data'
    if data.is_symlink():raise ValueError('shared_data_symlink')
    data.mkdir(parents=True,exist_ok=True,mode=0o700)
    slot=RunSlot(data/'api-run-slot.json',day=ledger.day)
    slot.acquire(go_ref=grant['go_ref'],plan_sha256=plan['sha256'],port=plan['execution']['port'],
        ledger_day=ledger.day(),clean_before=clean_before is True and admission['reserved_count']==0,
        daily_remaining_vnd=admission['remaining'],max_run_vnd=plan['max_run_vnd'])
    slot.guard=lambda:approval.verify(plan,ledger.day())
    environment=EnvironmentGuard()
    state={'task':'T5.70','state':'PARENT_PREFLIGHT','plan_sha256':plan['sha256'],
           'go_sha256':approval.sha256,'slot_released':False}
    journal=Journal(Path(str(output)+'.parent.json'),state)
    seed_read=seed_write=stop_read=stop_write=None
    wait_task=None
    process=None
    try:
        state['environment_checks']=environment.checks
        await environment.check('before_startup')
        key=PinnedKey(slot)
        key()  # ghim trong RAM trước spawn; không gửi nội dung key sang con
        seed_read,seed_write=os.pipe()
        os.write(seed_write,json.dumps({'key_stamp':key._stamp}).encode())
        os.close(seed_write);seed_write=None
        stop_read,stop_write=os.pipe()
        command=[sys.executable,'-m','server.brain.t570_cli','--child',
            '--root',str(config.root),'--plan',str(plan_path),'--pricing',str(pricing_path),
            '--go-file',str(approval.path),'--go-sha256',approval.sha256,
            '--max-run-vnd',str(plan['max_run_vnd']),'--max-arm-vnd',str(plan['max_arm_vnd']),
            '--output',str(output),'--slot-fd',str(slot.fd),'--seed-fd',str(seed_read),
            '--stop-fd',str(stop_read)]
        process=subprocess.Popen(command,cwd=config.root,pass_fds=(slot.fd,seed_read,stop_read),
            start_new_session=True,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        os.close(seed_read);seed_read=None
        os.close(stop_read);stop_read=None
        state.update(state='CHILD_RUNNING',child_pid=process.pid);journal.save()
        wait_task=asyncio.create_task(asyncio.to_thread(process.wait))
        await asyncio.shield(wait_task)
        state['child_exit']=process.returncode
        if process.returncode!=0:
            # Kể cả chết bất thường vẫn kiểm, nhưng tuyệt đối không tự trả slot.
            try:await environment.check('after_abnormal_exit',
                runtime_dir=data/('t570-'+plan['sha256'][:12]),port=plan['execution']['port'])
            except ValueError:pass
            raise ValueError('child_exit_failed')
        report=json.loads(Path(output).read_text())
        result=await finish_exited_child(config,plan,ledger,process,report,slot,key,output,environment=environment)
        state['state']=result['financial_finalization']['state'];journal.save()
        return result
    except BaseException as exc:
        # Ctrl-C/CancelledError cũng phải chặn con mở lượt/request mới.
        # Đóng pipe => EOF kể cả khi cha chết; không gửi signal hủy stream.
        if stop_write is not None:
            os.close(stop_write);stop_write=None
        state.update(state='STOP_REQUESTED',error_type=type(exc).__name__)
        journal.save()
        if wait_task is not None and not wait_task.done():
            try:await asyncio.shield(wait_task)
            except BaseException:
                state['cleanup_pending']=True
                journal.save()
                raise
        if process is not None and process.poll() is not None and not any(
                c.get('phase') in {'after_child_exit','after_abnormal_exit'} for c in environment.checks):
            # Report hỏng cũng phải kiểm sau con thoát; không GET/nhả slot.
            try:await environment.check('after_abnormal_exit',
                runtime_dir=data/('t570-'+plan['sha256'][:12]),port=plan['execution']['port'])
            except ValueError:pass
        state.update(state='BLOCKED',error_type=type(exc).__name__)
        journal.save()
        raise
    finally:
        for fd in (seed_read,seed_write,stop_read,stop_write):
            if fd is not None:os.close(fd)
        slot.abandon_handle()  # file vẫn giữ; không quyền release tự động

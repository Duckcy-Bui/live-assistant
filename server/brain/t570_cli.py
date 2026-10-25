"""CLI T5.70: chuẩn bị offline; --run chỉ qua GO JSON/SHA + plan/giá/đường đã ghim."""
import argparse
import asyncio
from datetime import datetime
import json
import os
from pathlib import Path
import stat

from . import t570_entrypoint as entry
from .bench_t478 import exclusive_json
from .config import load_config
from .ledger import BudgetLedger
from .t570_approval import ApprovalFile
from .t570_plan import build_plan, canonical, digest, verify_pins, catalogs
from .t570_slot import RunSlot
from .t570_usage import PinnedKey
from .t570_stop import ParentStop
from .t570_study import validate_study, catalogs_for_plan, limits
from .t570_pricing import verify_price_plan, artifact_paths
from .t570_preflight import build_preflight


def within_project(path, root):
    result=Path(path).absolute()
    if not result.resolve().is_relative_to(Path(root).resolve()):
        raise ValueError('path_outside_project')
    return result


def load_inputs(args):
    config=load_config(Path(args.root)/'config/config.toml')
    plan_path=within_project(args.plan,config.main_root)
    pricing_path=within_project(args.pricing,config.main_root)
    plan=json.loads(plan_path.read_text());pricing_raw=pricing_path.read_bytes();pricing=json.loads(pricing_raw)
    if (plan.get('sha256')!=digest(canonical({k:v for k,v in plan.items() if k!='sha256'})) or
            plan.get('max_run_vnd')!=args.max_run_vnd or plan.get('max_arm_vnd')!=args.max_arm_vnd):
        raise ValueError('plan_or_CLI_cap_mismatch')
    validate_study(plan)
    verify_pins(config.root,plan)
    if plan.get('execution',{}).get('settle_s')!=entry.APPROVED_SETTLE_S:
        raise ValueError('settle_not_pinned')
    verify_price_plan(config,plan,pricing_raw,pricing)
    output,_=artifact_paths(config,plan,args.output,args.fence,child=args.child)
    approval=ApprovalFile(within_project(args.go_file,config.main_root),args.go_sha256,Path(config.main_root))
    approval.verify(plan,datetime.now().astimezone().date().isoformat())
    return config,plan,pricing,approval,output,plan_path,pricing_path,pricing_raw


async def child_run(args, loaded):
    config,plan,pricing,approval,output,_,_,pricing_raw=loaded
    if args.slot_fd is None or args.seed_fd is None or min(args.slot_fd,args.seed_fd)<3:
        raise ValueError('child_requires_inherited_descriptors')
    if not stat.S_ISFIFO(os.fstat(args.seed_fd).st_mode):raise ValueError('child_seed_not_pipe')
    seed=json.loads(os.read(args.seed_fd,4096));os.close(args.seed_fd)
    ledger=BudgetLedger(Path(config.cost['ledger_path']),cap_vnd=config.cost['daily_vnd'])
    slot=RunSlot(Path(config.main_root)/entry.SHARED_SLOT,day=ledger.day)
    slot.fd=args.slot_fd
    slot.record=json.loads(os.pread(slot.fd,8192,0))
    if slot.record.get('pid')!=os.getppid():raise ValueError('child_parent_mismatch')
    stop=ParentStop(args.stop_fd)
    def guard():
        stop.require()
        approval.verify(plan,ledger.day())
    slot.guard=guard
    slot.require()
    reader=PinnedKey(slot,inherited_stamp=seed['key_stamp'])
    spec=json.loads((Path(__file__).parent/'t5.70-plan.json').read_text())
    cats=catalogs_for_plan(config.root,spec,plan)
    experiment=entry.WSExperiment(config,pricing,plan,cats,ledger,ports=entry.EntryPorts(key_reader=reader),
                                  pricing_raw=pricing_raw)
    grant=approval.verify(plan,ledger.day())
    experiment.admission_guard=stop.require
    watcher=asyncio.create_task(stop.watch(experiment.request_stop))
    try:
        result=await experiment.run(output=output,go_ref=grant['go_ref'],expected_plan=plan['sha256'],
            clean_before=True,inherited_slot=slot,defer_settle=True,approval=approval,
            fence=args.fence,inherited_pricing=seed['pricing_gate'])
    finally:
        watcher.cancel()
        await asyncio.gather(watcher,return_exceptions=True)
        stop.close()
    if result.get('child_shutdown',{}).get('stopped') is True:return 0
    # Không để asyncio.run tự cancel pump/server còn sống sau lỗi startup/run.
    controller=experiment.controller
    if ((controller is not None and controller.task is not None and not controller.task.done()) or
            result.get('startup',{}).get('voice_close',{}).get('stopped') is False):
        await asyncio.Event().wait()  # BLOCKED: lead xử lý; không retry/kill/nhả slot
    return 2


def parser():
    p=argparse.ArgumentParser(description='T5.70 CLI cần GO JSON + SHA lead công bố')
    mode=p.add_mutually_exclusive_group(required=True)
    mode.add_argument('--prepare',action='store_true')
    mode.add_argument('--run',action='store_true')
    mode.add_argument('--child',action='store_true',help=argparse.SUPPRESS)
    p.add_argument('--study', choices=('q7','q8','q11'), help='Chỉ dùng với --prepare; run lấy study đã ghim trong plan')
    p.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[2])
    p.add_argument('--pricing',type=Path,required=True)
    p.add_argument('--plan',type=Path,required=True)
    p.add_argument('--max-run-vnd',type=int,required=True)
    p.add_argument('--max-arm-vnd',type=int,required=True)
    p.add_argument('--port',type=int,default=18770)
    p.add_argument('--go-file',type=Path)
    p.add_argument('--go-sha256')
    p.add_argument('--output',type=Path)
    p.add_argument('--fence',type=Path)
    p.add_argument('--clean-before',action='store_true')
    p.add_argument('--slot-fd',type=int,help=argparse.SUPPRESS)
    p.add_argument('--seed-fd',type=int,help=argparse.SUPPRESS)
    p.add_argument('--stop-fd',type=int,help=argparse.SUPPRESS)
    return p


def main(argv=None):
    args=parser().parse_args(argv)
    if not args.prepare and not entry.LIVE_ENTRYPOINT_ENABLED:
        raise ValueError('live_entrypoint_closed_pending_review_GO')
    if args.study is not None and not args.prepare:raise ValueError('study_only_at_prepare')
    # --run caps are checked against the signed plan in load_inputs before I/O.
    max_run,max_arm,_=limits(args.study) if args.prepare else (3000,1250,())
    if not 0<args.max_run_vnd<=max_run or not 0<args.max_arm_vnd<=max_arm:
        raise ValueError('experiment_cap_invalid')
    if args.prepare:
        if not args.output or not args.fence:raise ValueError('output_fence_required')
        config=load_config(args.root/'config/config.toml')
        pricing_raw=within_project(args.pricing,config.main_root).read_bytes()
        pricing=json.loads(pricing_raw)
        plan,cats=build_plan(config.root,study=args.study)
        plan.update(max_run_vnd=args.max_run_vnd,max_arm_vnd=args.max_arm_vnd)
        validate_study(plan)
        plan['preflight']=asyncio.run(build_preflight(config,plan,cats,pricing_raw))
        plan=entry.execution_plan(plan,port=args.port,settle_s=entry.APPROVED_SETTLE_S,pricing=pricing,
                                  pricing_raw=pricing_raw,config=config,output=args.output,fence=args.fence)
        artifact_paths(config,plan,args.output,args.fence)
        exclusive_json(within_project(args.plan,config.main_root),plan)
        print(json.dumps({'plan_sha256':plan['sha256'],'state':'PREPARED_NOT_GO'},ensure_ascii=False))
        return 0
    if not args.go_file or not args.go_sha256 or not args.output or not args.fence:
        raise ValueError('GO_file_hash_output_fence_required')
    loaded=load_inputs(args)
    if args.child:return asyncio.run(child_run(args,loaded))
    from .t570_parent import parent_run
    config,plan,_,approval,output,plan_path,pricing_path,_=loaded
    result=asyncio.run(parent_run(config,pricing_path,plan_path,plan,approval,output,
                                  fence=args.fence,clean_before=args.clean_before))
    final=result.get('financial_finalization',{})
    print(json.dumps({'state':final.get('state'),'run_error':final.get('run_error'),'slot_released':False}))
    return 0 if final.get('state')=='SNAPSHOTS_COMPLETE' and final.get('run_error') is None else 2


if __name__=='__main__':
    try:raise SystemExit(main())
    except Exception as error:
        # Không in message/body provider/key hoặc traceback của tiến trình con.
        print(json.dumps({'state':'BLOCKED','error_type':type(error).__name__}))
        raise SystemExit(2)

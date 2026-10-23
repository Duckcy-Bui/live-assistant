"""Canh runner H, không sửa runner main; chỉ gửi SIGINT cho đúng child đã tạo."""
import json
import signal
import subprocess
import sys
import time
from pathlib import Path


def stamp():
    return subprocess.check_output(['date','-Is'],text=True).strip()


def failed_first_five(report, plan):
    first=plan[:5]
    votes={}
    for n,case in enumerate(report.get('results',[])[:5]):
        if n>=len(first):break
        if (case.get('case_finished_ms') is not None or case.get('status')=='UNRUN') and not (case.get('received_audio_samples') or 0):
            votes[n]={'id':first[n][0],'mode':first[n][1],'scope':'target','reason':case.get('reason') or case.get('error'),'case_finished_ms':case.get('case_finished_ms')}
    for prelude in report.get('prelude_results',[]):
        if prelude.get('case_finished_ms') is None or (prelude.get('received_audio_samples') or 0):continue
        indexes=[n for n,(cid,mode) in enumerate(first) if cid==prelude.get('parent_case')]
        for n in indexes:
            votes[n]={'id':first[n][0],'mode':first[n][1],'scope':'prelude','reason':prelude.get('reason') or prelude.get('error'),'case_finished_ms':prelude.get('case_finished_ms')}
    return list(votes.values())


def supervise(command, output, record, plan, cwd):
    proc=subprocess.Popen(command,cwd=cwd,start_new_session=True)
    state={'started_at':stamp(),'runner_pid':proc.pid,'command':command,'rule':'at least3 cases without audio in first5; failed prelude counts for parent','poll_s':.05,'stop_sent':False,'first5_cleared':False,'runner_output':str(output)}
    def save():
        record.write_text(json.dumps(state,ensure_ascii=False,indent=2)+'\n')
    def stop(reason):
        if state['stop_sent']:return
        state.update(stop_sent=True,stop_reason=reason,stop_sent_at=stamp())
        if proc.poll() is None:proc.send_signal(signal.SIGINT)
        save()
    old={}
    for sig in (signal.SIGINT,signal.SIGTERM):
        old[sig]=signal.signal(sig,lambda signum,frame:stop('operator_signal_'+str(signum)))
    save()
    try:
        while proc.poll() is None:
            if not state['stop_sent'] and not state['first5_cleared']:
                try:r=json.loads(output.read_text())
                except (OSError,json.JSONDecodeError):r=None
                if r is not None:
                    failed=failed_first_five(r,plan)
                    if len(failed)>=3:
                        state.update(failed=failed,observed_report_at=r.get('checked_at'),records_at_stop=len(r.get('results',[])))
                        stop('first5_no_audio_threshold')
                    elif len(r.get('results',[]))>=min(5,len(plan)):
                        state.update(first5_cleared=True,first5_checked_at=stamp(),failed=failed)
                        save()
            time.sleep(.05)
        state.update(runner_exit_code=proc.wait(),finished_at=stamp())
        save()
        return state
    finally:
        for sig,handler in old.items():signal.signal(sig,handler)


if __name__=='__main__':
    # CLI: controller.py OUTPUT CONTROLLER_JSON PLAN -- RUNNER_ARGV...
    out,record,plan=sys.argv[1:4]
    if sys.argv[4]!='--':raise SystemExit('thiếu -- trước argv runner')
    plan=[tuple(entry.split(':')) for entry in plan.split(',')]
    result=supervise(sys.argv[5:],Path(out),Path(record),plan,Path('/home/duckcy/work/live-assistant'))
    print(json.dumps({'controller':result},ensure_ascii=False),flush=True)
    raise SystemExit(result['runner_exit_code'])

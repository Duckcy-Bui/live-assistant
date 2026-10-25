"""Chỉ chẩn đoán: 5 lượt voice với brain song song, không sửa peer."""
from datetime import datetime
import json, os, subprocess, time
from pathlib import Path

OWN=Path(__file__).resolve().parents[3]
ROOT=Path('/tmp/laqa-voice-flake-fa52b68')
OUT=OWN/'.scratch/voice-flake-fa52b68'
OUT.mkdir(parents=True,exist_ok=False)
PY='/home/duckcy/work/live-assistant/.venv/bin/python'
GUARD=Path(__file__).with_name('cpu_audit.py')
core=min(os.sched_getaffinity(0))
env=dict(os.environ,CUDA_VISIBLE_DEVICES='',HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',
         PYTHONDONTWRITEBYTECODE='1',QA_INTEGRATION_ROOT=str(ROOT))
summary=[]
for repeat in range(1,6):
    jobs=[]
    for suite,args in [('brain',['server/brain']),('voice',['server/voice/tests'])]:
        stem=OUT/f'r{repeat}-{suite}'
        child_env=dict(env,QA_NODE_REPORTS=str(stem.with_suffix('.jsonl')))
        cmd=[PY,str(GUARD),'-q','-rf','-p','no:cacheprovider','-m','not gpu',
             '-o','faulthandler_timeout=120',*args,'--junitxml',str(stem.with_suffix('.xml'))]
        log=stem.with_suffix('.txt').open('w')
        process=subprocess.Popen(cmd,cwd=ROOT,env=child_env,stdout=log,stderr=subprocess.STDOUT,
                                 preexec_fn=lambda:os.sched_setaffinity(0,{core}))
        job=dict(round=repeat,suite=suite,command=cmd,pid=process.pid,core=core,
                 started=datetime.now().astimezone().isoformat(timespec='seconds'))
        jobs.append((process,log,job,time.monotonic()))
        print('START '+json.dumps(job,ensure_ascii=False),flush=True)
    pending=list(jobs)
    while pending:
        for item in list(pending):
            process,log,job,start=item
            if process.poll() is None:continue
            log.close();job.update(exit_code=process.returncode,seconds=round(time.monotonic()-start,3))
            summary.append(job);pending.remove(item)
            (OUT/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
            print('END '+json.dumps(job,ensure_ascii=False),flush=True)
        if pending:time.sleep(1)
print('LOADED_FIVE_FINISHED',flush=True)
raise SystemExit(any(j['exit_code'] for j in summary))

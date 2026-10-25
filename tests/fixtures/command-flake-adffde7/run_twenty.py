import json,os,subprocess,time
from datetime import datetime
from pathlib import Path
OWN=Path(__file__).resolve().parents[3];ROOT=Path('/tmp/laqa-t65a-adffde7')
OUT=OWN/'.scratch/command-flake-adffde7-valid';OUT.mkdir(parents=True,exist_ok=False)
PY='/home/duckcy/work/live-assistant/.venv/bin/python';GUARD=Path(__file__).with_name('cpu_audit.py')
CASE='tests/test_voice_command_attacks.py::test_confusing_examples_real_session_side_effects['+'Đừng tạm dừng nghe'.encode('unicode_escape').decode()+']'
# Validate exact escaped pytest ID before spending any repeat.
preenv=dict(os.environ,CUDA_VISIBLE_DEVICES='',PYTHONDONTWRITEBYTECODE='1',QA_INTEGRATION_ROOT=str(ROOT))
pre=subprocess.run([PY,str(GUARD),'-c',str(ROOT/'tests/pytest.ini'),'--collect-only','-q',CASE],cwd=ROOT,env=preenv,capture_output=True,text=True)
(OUT/'collection.txt').write_text(pre.stdout+pre.stderr)
if pre.returncode or '1 test collected' not in pre.stdout:raise SystemExit('exact_case_not_collected')
rows=[]
for n in range(1,21):
    stem=OUT/f'r{n:02}';env=dict(os.environ,CUDA_VISIBLE_DEVICES='',HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',PYTHONDONTWRITEBYTECODE='1',QA_INTEGRATION_ROOT=str(ROOT),QA_NODE_REPORTS=str(stem.with_suffix('.jsonl')))
    cmd=[PY,str(GUARD),'-c',str(ROOT/'tests/pytest.ini'),'-q','-rf','-p','no:cacheprovider','-m','not gpu',CASE,'--junitxml',str(stem.with_suffix('.xml'))]
    at=datetime.now().astimezone().isoformat(timespec='seconds');start=time.monotonic()
    with stem.with_suffix('.txt').open('w') as out:
        p=subprocess.run(cmd,cwd=ROOT,env=env,stdout=out,stderr=subprocess.STDOUT,preexec_fn=lambda:os.sched_setaffinity(0,{0}))
    row=dict(repeat=n,command=cmd,core=0,started=at,seconds=round(time.monotonic()-start,3),exit_code=p.returncode)
    rows.append(row);(OUT/'summary.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n');print(json.dumps(row),flush=True)
raise SystemExit(any(r['exit_code'] for r in rows))

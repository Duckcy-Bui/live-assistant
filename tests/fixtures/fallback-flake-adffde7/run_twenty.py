import json,os,subprocess,time
from datetime import datetime
from pathlib import Path
OWN=Path(__file__).resolve().parents[3];ROOT=Path('/tmp/laqa-t65a-adffde7')
OUT=OWN/'.scratch/fallback-flake-adffde7';OUT.mkdir(parents=True,exist_ok=False)
PY='/home/duckcy/work/live-assistant/.venv/bin/python';GUARD=Path(__file__).with_name('cpu_audit.py')
CASE='server/brain/test_fallback_metadata.py::MetadataTests::test_fallback_winner_resume_notice_catalog_and_no_direct_selection'
rows=[]
for n in range(1,21):
    stem=OUT/f'r{n:02}';env=dict(os.environ,CUDA_VISIBLE_DEVICES='',HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',PYTHONDONTWRITEBYTECODE='1',QA_INTEGRATION_ROOT=str(ROOT),QA_NODE_REPORTS=str(stem.with_suffix('.jsonl')))
    cmd=[PY,str(GUARD),'-q','-rf','-p','no:cacheprovider','-m','not gpu',CASE,'--junitxml',str(stem.with_suffix('.xml'))]
    at=datetime.now().astimezone().isoformat(timespec='seconds');start=time.monotonic()
    with stem.with_suffix('.txt').open('w') as out:
        p=subprocess.run(cmd,cwd=ROOT,env=env,stdout=out,stderr=subprocess.STDOUT,preexec_fn=lambda:os.sched_setaffinity(0,{0}))
    row=dict(repeat=n,command=cmd,core=0,started=at,seconds=round(time.monotonic()-start,3),exit_code=p.returncode)
    rows.append(row);(OUT/'summary.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n');print(json.dumps(row),flush=True)
raise SystemExit(any(r['exit_code'] for r in rows))

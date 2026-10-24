"""Sequential authorized CPU suites. No build/device/API command."""
from pathlib import Path
import json,os,re,subprocess,time,xml.etree.ElementTree as ET
from datetime import datetime
OWN=Path('/home/duckcy/work/live-assistant/.worktrees/la-qa');ROOT=Path('/tmp/laqa-cpu-4a5ea723');OUT=OWN/'bench/results/main-cpu-4a5ea723';PY='/home/duckcy/work/live-assistant/.venv/bin/python';GUARD=OWN/'tests/fixtures/main-cpu-4a5ea723/cpu_audit.py'
env=dict(os.environ,CUDA_VISIBLE_DEVICES='',HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',PYTHONDONTWRITEBYTECODE='1',QA_INTEGRATION_ROOT=str(ROOT))
sets=[('brain',['server/brain','-m','not gpu']),('app',['server/app/tests','-m','not gpu']),('voice',['server/voice','-m','not gpu']),('tests',['-c','tests/pytest.ini','tests','-m','not gpu and not live_api']),('ops',['ops']),('android-tools',['android/tools'])]
commands=[]
for name,args in sets:commands.append((name,[PY,str(GUARD),'-q','-p','no:cacheprovider',*args,'--junitxml',str(OUT/(name+'.xml'))]))
commands.extend([('web',['node','--test',*[str(p.relative_to(ROOT)) for p in sorted((ROOT/'web/tests').glob('*.test.mjs'))]]),('bench',['node','--test',*[str(p.relative_to(ROOT)) for p in sorted((ROOT/'bench/tests').glob('*.test.mjs'))],*[str(p.relative_to(ROOT)) for p in sorted((ROOT/'bench/calibration').glob('*.test.mjs'))]])])
summary=[]
for name,cmd in commands:
 at=datetime.now().astimezone().isoformat(timespec='seconds');print(f'START {name} {at}',flush=True);start=time.monotonic()
 with (OUT/(name+'.txt')).open('w') as log:
  result=subprocess.run(cmd,cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT)
 text=(OUT/(name+'.txt')).read_text();lines=text.splitlines();rec=dict(suite=name,command=cmd,started=at,seconds=round(time.monotonic()-start,3),exit_code=result.returncode,summary=[x for x in lines if re.search(r'\d+ (passed|failed|skipped|deselected)|QA_AUDIT=|^ℹ (tests|pass|fail|cancelled|skipped)|^# (tests|pass|fail|cancelled|skipped)',x)])
 xml=OUT/(name+'.xml')
 if xml.exists():
  doc=ET.parse(xml);cases=doc.findall('.//testcase');rec['junit']={k:sum(1 for c in cases if c.find(tag) is not None) for k,tag in [('failures','failure'),('errors','error'),('skipped','skipped')]};rec['junit']['parent_testcases']=len(cases);rec['junit']['reported_total_including_subtests']=sum(int(n.attrib['tests']) for n in doc.findall('.//testsuite'))
 summary.append(rec);(OUT/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n');print(f'END {name} exit={result.returncode} seconds={rec["seconds"]} {rec["summary"][-2:]}',flush=True)
print('ALL_CPU_SUITES_FINISHED',flush=True)
raise SystemExit(any(x['exit_code'] for x in summary))

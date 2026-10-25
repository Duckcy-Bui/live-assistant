"""Run bounded diagnostic repeats; own CPU load children only, always reap."""
import json
import os
from pathlib import Path
import select
import subprocess
import sys
import time

QA = Path(__file__).resolve().parents[3]
OUT = QA/'bench/results/sqlite-lock-diagnosis'
WORKER = Path(__file__).with_name('repeat_vision.py')
cpus = sorted(os.sched_getaffinity(0))
cpu = str(cpus[-1])
env = {**os.environ,'CUDA_VISIBLE_DEVICES':'','PYTHONDONTWRITEBYTECODE':'1'}
load = "import os\nprint('READY',flush=True)\nx=1\nwhile True:\n for i in range(50000): x=(x*1664525+1013904223)&0xffffffff"
runs = []
for name,root,n,loaded in [('old-normal','/tmp/laqa-sql-old',10,False),
                            ('old-loaded','/tmp/laqa-sql-old',20,True),
                            ('main-loaded','/tmp/laqa-sql-main',20,True)]:
    run = {'name':name,'root':root,'repeats':n,'load_cpu':cpu if loaded else None,'workers':[]}
    processes=[]
    try:
        if loaded:
            for _ in range(2):
                p=subprocess.Popen(['taskset','-c',cpu,sys.executable,'-c',load],env=env,stdout=subprocess.PIPE,text=True)
                processes.append(p)
                assert select.select([p.stdout],[],[],10)[0] and p.stdout.readline().strip()=='READY'
        cmd=[sys.executable,str(WORKER),root,str(OUT/name),str(n)]
        if loaded: cmd=['taskset','-c',cpu]+cmd
        start=time.monotonic()
        with (OUT/(name+'.log')).open('x') as log:
            p=subprocess.Popen(cmd,env=env,stdout=log,stderr=subprocess.STDOUT)
            try: run['exit_code']=p.wait(timeout=240)
            except BaseException:
                p.terminate()
                try:p.wait(timeout=10)
                except subprocess.TimeoutExpired:p.kill();p.wait()
                raise
        run.update(seconds=time.monotonic()-start,pid=p.pid,argv=cmd)
        for w in processes:
            fields=Path(f'/proc/{w.pid}/stat').read_text().split()
            run['workers'].append({'pid':w.pid,'alive_at_test_end':w.poll() is None,
                'cpu_s':sum(map(int,fields[13:15]))/os.sysconf('SC_CLK_TCK')})
    finally:
        for w in processes:
            if w.poll() is None:w.terminate()
        for w in processes:
            try:w.wait(timeout=10)
            except subprocess.TimeoutExpired:w.kill();w.wait()
            w.stdout.close()
        run['reaped']=[{'pid':w.pid,'exit_code':w.returncode} for w in processes]
        runs.append(run)
        (OUT/'runs.json').write_text(json.dumps(runs,indent=2)+'\n')
    print(json.dumps(run),flush=True)

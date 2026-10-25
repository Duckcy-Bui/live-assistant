"""One full suite, two bounded/reaped CPU hogs sharing one core."""
import json,os,select,subprocess,sys,time
from pathlib import Path
QA=Path(__file__).resolve().parents[3];OUT=QA/'bench/results/sqlite-lock-diagnosis'
cpu=str(sorted(os.sched_getaffinity(0))[-1]);workers=[];meta={}
name=sys.argv[1] if len(sys.argv)>1 else 'full-loaded'
root=sys.argv[2] if len(sys.argv)>2 else '/tmp/laqa-sql-main'
# Final historical run: one hog on two cores, sufficient load without starving
# every fixture thread onto one core. Earlier file repeats used two hogs/core.
final_old='old-final' in name
cpu=','.join(map(str,sorted(os.sched_getaffinity(0))[-2:])) if final_old else cpu
env={**os.environ,'CUDA_VISIBLE_DEVICES':'','PYTHONDONTWRITEBYTECODE':'1'}
hog="print('READY',flush=True)\nx=1\nwhile True:\n for i in range(10000):x=(x*1664525+1013904223)&0xffffffff"
try:
    for _ in range(1 if final_old else 2):
        p=subprocess.Popen(['taskset','-c',cpu,sys.executable,'-c',hog],env=env,stdout=subprocess.PIPE,text=True)
        workers.append(p)
        assert select.select([p.stdout],[],[],10)[0] and p.stdout.readline().strip()=='READY'
    cmd=['taskset','-c',cpu,sys.executable,str(Path(__file__).with_name('full_sqlite.py')),
        root,str(OUT/name)]
    t=time.monotonic()
    with (OUT/(name+'.log')).open('x') as f:
        p=subprocess.Popen(cmd,env=env,stdout=f,stderr=subprocess.STDOUT)
        try:code=p.wait(timeout=900 if final_old else 600)
        except subprocess.TimeoutExpired:
            import signal
            p.send_signal(signal.SIGUSR1)
            time.sleep(.1)
            p.send_signal(signal.SIGINT)
            try:code=p.wait(timeout=25)
            except subprocess.TimeoutExpired:p.terminate();p.wait(timeout=10);code=p.returncode
            meta['deadline_reached']=True
        except BaseException:
            p.terminate()
            try:p.wait(timeout=10)
            except subprocess.TimeoutExpired:p.kill();p.wait()
            raise
    meta.update(pid=p.pid,argv=cmd,exit_code=code,seconds=time.monotonic()-t,cpu=cpu,workers=[])
    for w in workers:
        fields=Path(f'/proc/{w.pid}/stat').read_text().split()
        meta['workers'].append({'pid':w.pid,'alive_at_suite_end':w.poll() is None,
            'cpu_s':sum(map(int,fields[13:15]))/os.sysconf('SC_CLK_TCK')})
finally:
    for w in workers:
        if w.poll() is None:w.terminate()
    for w in workers:
        try:w.wait(timeout=10)
        except subprocess.TimeoutExpired:w.kill();w.wait()
        w.stdout.close()
    meta['reaped']=[{'pid':w.pid,'exit_code':w.returncode} for w in workers]
    (OUT/(name+'-run.json')).write_text(json.dumps(meta,indent=2)+'\n')
print(json.dumps(meta),flush=True)

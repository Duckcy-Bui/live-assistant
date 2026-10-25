"""Exactly one normal suite then one CPU-loaded suite; owned load lifecycle recorded."""
import os,subprocess,sys,time,json,select
from pathlib import Path
ROOT=Path('/tmp/laqa-t584b-79f94e4');OUT=Path('/home/duckcy/work/live-assistant/.worktrees/la-qa/bench/results/t584b-review');HERE=Path(__file__).parent.resolve()
meta={'revision':'79f94e4d11a7aabbc74cdce749f45ac7dbde57f1','runs':[]};env={**os.environ,'CUDA_VISIBLE_DEVICES':'','PYTHONDONTWRITEBYTECODE':'1','QA_INTEGRATION_ROOT':str(ROOT)}
cpus=sorted(os.sched_getaffinity(0))[:2];mask=','.join(map(str,cpus))
code="import os\nprint('READY',flush=True)\nx=1\nwhile True:\n for i in range(10000): x=(x*1664525+1013904223)&0xffffffff"
(ROOT/'tests/.pytest-tmp').mkdir(mode=0o700,parents=True,exist_ok=True)
for name in ['normal-valid','loaded-valid']:
 workers=[];run={'name':name,'load':[],'cpus':cpus if name=='loaded-valid' else None};started=time.monotonic()
 try:
  if name=='loaded-valid':
   for _ in range(2):
    p=subprocess.Popen(['taskset','-c',mask,sys.executable,'-c',code],stdout=subprocess.PIPE,text=True);workers.append(p)
    assert select.select([p.stdout],[],[],15)[0] and p.stdout.readline().strip()=='READY'
  cmd=[sys.executable,str(HERE/'cpu_audit.py'),'-q','-p','no:cacheprovider','-c','tests/pytest.ini','--rootdir=.','-rf','server/app/tests','tests','--basetemp='+str(ROOT/'tests/.pytest-tmp'/('qa-'+name)),'--junitxml='+str(OUT/(name+'.xml'))]
  if name=='loaded-valid':cmd=['taskset','-c',mask]+cmd
  with (OUT/(name+'.txt')).open('w') as f:
   p=subprocess.Popen(cmd,cwd=ROOT,env={**env,'QA_NODE_REPORTS':str(OUT/(name+'.jsonl'))},stdout=f,stderr=subprocess.STDOUT)
   try:rc=p.wait(timeout=600)
   except BaseException:
    p.terminate()
    try:p.wait(timeout=15)
    except subprocess.TimeoutExpired:p.kill();p.wait()
    raise
  run.update(exit_code=rc,elapsed_s=time.monotonic()-started,pid=p.pid,argv=cmd)
  for w in workers:
   stat=Path('/proc/'+str(w.pid)+'/stat').read_text().split()
   run['load'].append({'pid':w.pid,'cpu_s':sum(map(int,stat[13:15]))/os.sysconf('SC_CLK_TCK'),'alive_at_suite_exit':w.poll() is None})
 finally:
  for w in workers:
   if w.poll() is None:w.terminate()
  for w in workers:
   try:w.wait(timeout=15)
   except subprocess.TimeoutExpired:w.kill();w.wait()
   w.stdout.close()
  run['reaped']=[{'pid':w.pid,'exit_code':w.returncode,'reaped':w.poll() is not None} for w in workers]
  meta['runs'].append(run);(OUT/'runs-valid.json').write_text(json.dumps(meta,indent=2)+'\n')
 print(json.dumps(run),flush=True)
 if rc:raise SystemExit(rc)

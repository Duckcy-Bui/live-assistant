import subprocess,os,time,json
from pathlib import Path
root=Path.cwd();out=Path('/tmp/la-brain-lot3-load-controller');out.mkdir(exist_ok=False);cpu=min(os.sched_getaffinity(0));env=dict(os.environ,CUDA_VISIBLE_DEVICES='',PYTHONDONTWRITEBYTECODE='1')
py='/home/duckcy/work/live-assistant/.venv/bin/python'
burn=subprocess.Popen(['taskset','-c',str(cpu),py,'-c','while True: sum(i*i for i in range(10000))'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
start=time.monotonic()
try:
 with (out/'load.log').open('w') as f:
  proc=subprocess.Popen(['taskset','-c',str(cpu),py,'server/brain/reviews/check_t584c_offline.py','/tmp/la-brain-lot3-load-1352','server/brain'],stdout=f,stderr=subprocess.STDOUT,env=env)
  try:rc=proc.wait(timeout=900)
  except subprocess.TimeoutExpired:
   proc.terminate()
   try:proc.wait(timeout=15)
   except subprocess.TimeoutExpired:proc.kill();proc.wait()
   raise
finally:
 burn.terminate();burn.wait(timeout=10)
 (out/'load-controller.json').write_text(json.dumps({'cpu':cpu,'load':'one owned Python integer loop pinned to same CPU as pytest','load_pid':burn.pid,'load_reaped':burn.poll() is not None,'elapsed_s':time.monotonic()-start,'suite_returncode':proc.returncode},indent=2)+'\n')
print('LOAD_DONE',rc)

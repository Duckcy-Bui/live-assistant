"""Build offline có cổng load<4; artifact/log chỉ trong vùng QA, không thiết bị/mạng."""
import datetime
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import zipfile

OWN=Path('/home/duckcy/work/live-assistant/.worktrees/la-qa')
ROOT=OWN/'.scratch/apk-repro-15d710d1/archive'
ART=OWN/'.scratch/apk-repro-15d710d1/artifacts'
OUT=OWN/'bench/results/apk-repro-15d710d1'
label=sys.argv[1]
assert label in ('build1','build2')
mode='clean'
assert not (ART/(label+'.apk')).exists(), 'Do not overwrite a completed build'
load=os.getloadavg();record=dict(at=datetime.datetime.now().astimezone().isoformat(),load_before=load,label=label,mode=mode)
if load[0]>=4:
 record.update(state='BLOCKED_LOAD',gradle_started=False)
 path=OUT/(label+'-gate-'+str(time.time_ns())+'.json');path.write_text(json.dumps(record,indent=2)+'\n')
 print(json.dumps(record));sys.exit(3)
cmd=[str(ROOT/'android/gradlew'),'-p',str(ROOT/'android'),'--offline','--no-daemon','--max-workers=2']
if mode=='clean':cmd+=['clean']
cmd+=['assembleDebug']
env={**os.environ,'JAVA_HOME':'/home/duckcy/Android/jdk-21','ANDROID_HOME':'/home/duckcy/Android/Sdk','CUDA_VISIBLE_DEVICES':''}
record.update(state='STARTED',gradle_started=True,command=cmd)
(OUT/(label+'-start.json')).write_text(json.dumps(record,indent=2)+'\n')
t=time.monotonic()
with (OUT/(label+'.log')).open('w') as log:rc=subprocess.run(cmd,env=env,stdout=log,stderr=subprocess.STDOUT).returncode
record.update(exit_code=rc,seconds=time.monotonic()-t,load_after=os.getloadavg(),finished_at=datetime.datetime.now().astimezone().isoformat())
if rc==0:
 raw=(ROOT/'android/app/build/outputs/apk/debug/app-debug.apk').read_bytes();dest=ART/(label+'.apk')
 fd=os.open(dest,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
 with os.fdopen(fd,'wb') as f:f.write(raw)
 with zipfile.ZipFile(dest) as z:
  entries={n:hashlib.sha256(z.read(n)).hexdigest() for n in z.namelist()}
  (ART/(label+'-classes8.dex')).write_bytes(z.read('classes8.dex'))
 record.update(state='COMPLETE',sha256=hashlib.sha256(raw).hexdigest(),size=len(raw),artifact=str(dest),zip_entries=entries)
else:record['state']='BUILD_FAILED'
(OUT/(label+'.json')).write_text(json.dumps(record,indent=2)+'\n');print(json.dumps({k:v for k,v in record.items() if k!='zip_entries'}));sys.exit(rc)

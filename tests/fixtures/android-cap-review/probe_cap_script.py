"""Gỡ cáp bằng adb giả: không adb thật, token thật, socket hoặc điện thoại."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

script=Path(sys.argv[1]).resolve()
root=Path(sys.argv[2]).resolve();root.mkdir(parents=True,exist_ok=True)
with tempfile.TemporaryDirectory(prefix='qa-cap-stub-',dir=root) as name:
    folder=Path(name);sdk=folder/'sdk';(sdk/'platform-tools').mkdir(parents=True)
    adb=sdk/'platform-tools/adb'
    adb.write_text('''#!/usr/bin/env python3
import os,sys,json
from pathlib import Path
with Path(os.environ['QA_ADB_CALLS']).open('a') as f:f.write(json.dumps(sys.argv[1:])+"\\n")
if sys.argv[1:]==['devices']:print('List of devices attached\\nfixture-only\\tdevice')
''')
    adb.chmod(0o700)
    results=[]
    for value in [None,'8770','8772','not-a-port']:
        calls=folder/('calls-'+str(value)+'.jsonl')
        env={**os.environ,'ANDROID_HOME':str(sdk),'QA_ADB_CALLS':str(calls)}
        env.pop('LA_STT_PORT',None)
        if value is not None:env['LA_STT_PORT']=value
        p=subprocess.run(['/bin/bash',str(script),'go'],env=env,capture_output=True,text=True,timeout=5)
        seen=[json.loads(x) for x in calls.read_text().splitlines()] if calls.exists() else []
        reverse=[x for x in seen if 'reverse' in x]
        results.append(dict(port_override=value,exit=p.returncode,adb_calls=seen,
            outside_8771=any(any(x.startswith('tcp:') and x!='tcp:8771' for x in c) for c in reverse),stdout=p.stdout,stderr=p.stderr))
    print(json.dumps(results,ensure_ascii=False,indent=2))

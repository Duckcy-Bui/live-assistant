"""Pinned archive oracle check; no file secrets/network/model or subprocess."""
from pathlib import Path
import sys,os,json,hashlib,runpy
ROOT=Path('/tmp/laqa-android-history-archive-e7f8ecf');OUT=Path('/home/duckcy/work/live-assistant/.worktrees/la-qa/bench/results/android-history-review')
blocked=[]
def audit(event,args):
 deny=False
 if event=='open' and isinstance(args[0],(str,bytes,os.PathLike)):
  p=os.fsdecode(args[0]);deny='/shopaikey/' in p or p.endswith('.key') or p.startswith('/home/duckcy/work/live-assistant/data/')
 if event in ('socket.connect','socket.bind','socket.getaddrinfo','socket.sendto','subprocess.Popen'):deny=True
 if deny:blocked.append(event);raise RuntimeError('QA offline oracle forbidden real I/O')
sys.addaudithook(audit);sys.path.insert(0,str(ROOT));sys.dont_write_bytecode=True
try:
 path=ROOT/'android/tools/sinh_mau_history_da_doc.py';sys.argv=[str(path),'--check'];runpy.run_path(str(path),run_name='__main__')
 data=json.loads((ROOT/'android/app/src/test/resources/brain/spoken-history-v1.json').read_text())
 for f,h in data['sources'].items():assert hashlib.sha256((ROOT/f).read_bytes()).hexdigest()==h
 assert len(data['cases'])==48
 assert len({r['id'] for r in data['cases']})==48
 # Independently enforce completed raw prefix and no in-progress partial sentence.
 for row in data['cases']:
  assert row['played']==row['ack_count']
  assert row['spoken_text']==' '.join(row['raw_segments'][:row['ack_count']])
  if row['ack_count']==0:assert row['spoken_text']==''
 summary={'cases':48,'scope':data['scope'],'vector_sha256':hashlib.sha256((ROOT/'android/app/src/test/resources/brain/spoken-history-v1.json').read_bytes()).hexdigest(),'pc_source_pins':data['sources'],'raw_prefix_check_all':True,'no_played_ms_estimation':True}
 (OUT/'oracle.json').write_text(json.dumps(summary,indent=2)+'\n')
finally:print('QA_ORACLE_AUDIT='+json.dumps({'blocked_attempts':blocked}))

import sys,os,json,collections,hashlib
from pathlib import Path
root=Path(sys.argv[1]).resolve();sys.path.insert(0,str(root));blocked=[]
def audit(event,args):
 if event=='open':
  name=args[0]
  if isinstance(name,(str,bytes)) and ('.config/shopaikey' in os.fsdecode(name) or '/live-assistant/data/' in os.fsdecode(name)):
   blocked.append('key_or_main_data');raise AssertionError('real_key_or_data_forbidden')
 if event in {'socket.connect','socket.bind','socket.getaddrinfo','socket.sendto'}:
  blocked.append(event);raise AssertionError('network_forbidden')
 if event=='subprocess.Popen':
  a=args[1]
  if not a or Path(a[0]).name!='git':blocked.append('process');raise AssertionError('only_git_allowed')
sys.addaudithook(audit)
from server.brain.t570_plan import build_plan,verify_pins
from server.brain import t570_entrypoint
p,c=build_plan(root);verify_pins(root,p)
groups=collections.Counter((x['suite'],x['mode']) for x in p['pairs']);order=collections.Counter(''.join(x['order']) for x in p['pairs'])
assert len(p['pairs'])==30 and order=={'AB':15,'BA':15}
assert set(groups.values())=={10}
assert p['warmup']['case_id']=='D02' and p['warmup']['arm']=='A' and p['warmup']['scored'] is False
assert p['max_run_vnd']==1500 and p['max_arm_vnd']==750
assert p['first_clause_any_comma'] is False and p['first_clause_min_chars']==25
assert p['harness_feature_override']=={'observe':False,'memory':False,'voice_commands':False}
assert t570_entrypoint.LIVE_ENTRYPOINT_ENABLED is False
print(json.dumps({'build_plan':'OK','verify_pins':'OK','pairs':len(p['pairs']),'groups':{str(k):v for k,v in groups.items()},'orders':dict(order),'source_pins':len(p['source_code_pins']),'warmup':{k:p['warmup'][k] for k in ('case_id','arm','scored')},'runtime':False,'blocked_io':blocked,'price_guard':'MISSING_ACKNOWLEDGED_BY_PREP'},ensure_ascii=False,indent=2))

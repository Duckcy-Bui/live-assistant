"""Parent-process CPU guard: local IPC only, no key/main data/real adb."""
import ipaddress,json,os,socket,subprocess,sys,time
from pathlib import Path
ROOT=Path(os.environ['QA_INTEGRATION_ROOT']).resolve();REV='f7947a3e76076edae803d270ece020af166768f7'
if Path.cwd().resolve()!=ROOT or subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()!=REV:raise SystemExit('QA wrong revision/cwd')
# Hostname resolution/local-interface refusal is part of test_usb_stt; not remote API.
host=socket.gethostname();local_ips=set()
try:local_ips={x[4][0] for x in socket.getaddrinfo(host,None,socket.AF_INET)}
except OSError:pass
blocked=[];private=[Path('/home/duckcy/.config/shopaikey'),Path('/home/duckcy/work/live-assistant/data'),Path('/home/duckcy/work/live-assistant/server/brain/runtime-data')]
def local(value,connect=False):
 if not isinstance(value,tuple):return True
 name=value[0]
 if name in ('localhost',b'localhost'):return True
 if connect and name in local_ips:return True
 try:return ipaddress.ip_address(name).is_loopback
 except (ValueError,TypeError):return False

def audit(event,args):
 deny=False
 if event=='open' and args and isinstance(args[0],(str,bytes,os.PathLike)):
  p=Path(os.fsdecode(args[0])).absolute();deny=any(p.is_relative_to(x) for x in private)
 elif event in ('socket.connect','socket.bind','socket.sendto'):
  deny=not local(args[-1],connect=event=='socket.connect')
 elif event=='socket.getaddrinfo':deny=not (args[0]==host or local((args[0],args[1]),connect=True))
 elif event=='subprocess.Popen':
  cmd=args[1]
  if isinstance(cmd,(list,tuple)) and cmd:
   name=Path(os.fsdecode(cmd[0]));deny=str(name)=='/home/duckcy/Android/Sdk/platform-tools/adb' or str(name)=='/usr/bin/adb' or str(name)=='/bin/adb' or str(name)=='adb'
 if deny:blocked.append(event);raise RuntimeError('QA CPU forbidden real I/O')
sys.addaudithook(audit);sys.path.insert(0,str(ROOT));sys.dont_write_bytecode=True
(ROOT/'tests/.pytest-tmp').mkdir(mode=0o700,parents=True,exist_ok=True)
import pytest
class Timings:
 def pytest_runtest_logreport(self, report):
  context=getattr(report,'context',None)
  subtest=None if context is None else {'msg':str(context.msg),'kwargs':repr(context.kwargs)}
  rec={'nodeid':report.nodeid,'when':report.when,'outcome':report.outcome,'seconds':report.duration,'report_type':type(report).__name__,'subtest':subtest}
  if report.failed:rec['longrepr']=str(report.longrepr)
  with open(os.environ['QA_NODE_REPORTS'],'a') as out:out.write(json.dumps(rec,ensure_ascii=False)+'\n')
started=time.monotonic();code=pytest.main(sys.argv[1:],plugins=[Timings()]);print('QA_AUDIT='+json.dumps({'blocked_attempts':blocked,'seconds':round(time.monotonic()-started,3),'local_hostname_resolution_allowed':True,'local_self_interface_connect_allowed':True,'inherited_by_subprocess':False}));raise SystemExit(code)

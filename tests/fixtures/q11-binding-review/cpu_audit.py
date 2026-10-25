"""Parent-process CPU guard: local IPC only, no key/main data/real adb."""
import ipaddress,json,os,socket,subprocess,sys,time
from pathlib import Path
ROOT=Path(os.environ['QA_INTEGRATION_ROOT']).resolve();REV='9f8f18353b0e1a9b4c9c4258c87a3b74b408d2f6'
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
import runpy
try:runpy.run_module('server.brain.reviews.check_q11_binding_offline',run_name='__main__')
finally:print('QA_OUTER_AUDIT='+json.dumps({'blocked_attempts':blocked,'inherited_by_subprocess':False}))

"""CPU integration: cho loopback/UNIX IPC của fixture, chặn key/main data và mạng ngoài."""
import ipaddress,json,os,subprocess,sys
from pathlib import Path
ROOT=Path(os.environ['QA_INTEGRATION_ROOT']).resolve()
REV='3543d959672c98add1c35e41b2d4db732ca52609'
if Path.cwd().resolve()!=ROOT:raise SystemExit('QA wrong cwd')
if subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()!=REV:raise SystemExit('QA wrong revision')
blocked=[]
private=[Path('/home/duckcy/.config/shopaikey'),Path('/home/duckcy/work/live-assistant/data'),Path('/home/duckcy/work/live-assistant/server/brain/runtime-data')]
def loopback(value):
    if not isinstance(value,tuple):return True # UNIX/abstract IPC, không IP listener.
    name=value[0]
    if name in ('localhost',b'localhost'):return True
    try:return ipaddress.ip_address(name).is_loopback
    except (ValueError,TypeError):return False

def audit(event,args):
    deny=False
    if event=='open' and isinstance(args[0],(str,bytes,os.PathLike)):
        p=Path(os.fsdecode(args[0])).absolute();deny=any(p.is_relative_to(x) for x in private)
    elif event in ('socket.connect','socket.bind','socket.sendto'):
        deny=not loopback(args[-1])
    elif event=='socket.getaddrinfo':deny=not loopback((args[0],args[1]))
    elif event=='subprocess.Popen':
        cmd=args[1];execname=Path(os.fsdecode(cmd[0])) if isinstance(cmd,(list,tuple)) and cmd else Path('')
        deny=str(execname)=='/home/duckcy/Android/Sdk/platform-tools/adb'
    if deny:blocked.append(event);raise RuntimeError('QA integration forbidden real I/O')
sys.addaudithook(audit);sys.path.insert(0,str(ROOT))
import pytest
code=pytest.main(sys.argv[1:]);print('QA_BLOCKED_ATTEMPTS='+json.dumps(blocked));raise SystemExit(code)

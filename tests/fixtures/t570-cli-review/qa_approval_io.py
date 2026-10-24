"""GO reader phải từ chối FIFO ngay; child CPU có hạn, không API/key/data thật."""
import hashlib,json,os,subprocess,tempfile,time
from pathlib import Path
ROOT=Path(os.environ['QA_GO_IO_ROOT']).resolve()
REV=os.environ['QA_GO_IO_REV']
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()==REV
CHILD=r'''
import sys,os,json
from pathlib import Path
def audit(event,args):
    if event in ('socket.connect','socket.bind','socket.getaddrinfo','socket.sendto'):
        raise AssertionError('QA forbids network')
    if event in ('open','sqlite3.connect') and args and isinstance(args[0],(str,bytes,os.PathLike)):
        p=Path(os.fsdecode(args[0])).absolute()
        if p.is_relative_to(Path('/home/duckcy/.config/shopaikey')) or p.is_relative_to(Path('/home/duckcy/work/live-assistant/data')):
            raise AssertionError('QA forbids private file')
sys.addaudithook(audit)
from server.brain.t570_approval import ApprovalFile
print('QA_READ_ENTER',flush=True)
try:
    d=ApprovalFile(Path(sys.argv[1]),sys.argv[2],Path(sys.argv[3])).read_document('T5.70')
    print(json.dumps({'read':True,'fixture':d=={'fixture':True}}),flush=True)
except ValueError:
    print(json.dumps({'rejected':True}),flush=True)
'''
rows=[]
with tempfile.TemporaryDirectory(dir=ROOT) as folder:
    root=Path(folder);(root/'status').mkdir();body=b'{"fixture":true}'
    sha=hashlib.sha256(body).hexdigest();(root/'status/lead-checks.md').write_text('T5.70 GO-SHA256: '+sha+'\n')
    for mode in ('regular600','regular644','fifo600'):
        path=root/mode
        if mode=='fifo600':os.mkfifo(path,0o600)
        else:path.write_bytes(body);path.chmod(0o600 if mode=='regular600' else 0o644)
        start=time.monotonic()
        try:
            r=subprocess.run(['/home/duckcy/work/live-assistant/.venv/bin/python','-c',CHILD,str(path),sha,str(root)],cwd=ROOT,capture_output=True,text=True,timeout=1)
            entered='QA_READ_ENTER' in r.stdout
            tail=json.loads(r.stdout.splitlines()[-1]) if r.returncode==0 else {'error':r.returncode}
            ok=entered and (tail=={'read':True,'fixture':True} if mode=='regular600' else tail=={'rejected':True})
            row={'case':mode,'entered':entered,'timed_out':False,'pass':ok,'result':tail}
        except subprocess.TimeoutExpired as error:
            raw=error.stdout or b''
            entered=b'QA_READ_ENTER' in raw if isinstance(raw,bytes) else 'QA_READ_ENTER' in raw
            row={'case':mode,'entered':entered,'timed_out':True,'child_killed_and_waited':True,'pass':False}
        row['elapsed_s']=round(time.monotonic()-start,3);rows.append(row)
print(json.dumps({'revision':REV,'rows':rows,'passed':sum(r['pass'] for r in rows),'failures':sum(not r['pass'] for r in rows),'scope':'owned fixtures; child audit blocks private files and socket; timeout kills and waits only own child'},indent=2))
raise SystemExit(any(not r['pass'] for r in rows))

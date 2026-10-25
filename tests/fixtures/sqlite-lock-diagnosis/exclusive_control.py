"""Artificial positive control ONLY. Product never sets locking_mode=EXCLUSIVE."""
import json,os,sqlite3,sys,tempfile,time
from pathlib import Path
root=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve();sys.path.insert(0,str(root))
from server.brain.ledger import BudgetLedger
blocked=[]
def audit(event,args):
    deny=event in ('socket.connect','socket.bind','socket.getaddrinfo','subprocess.Popen')
    if event in ('open','sqlite3.connect') and isinstance(args[0],(str,bytes,os.PathLike)):
        p=Path(os.fsdecode(args[0])).absolute()
        deny=any(p.is_relative_to(x) for x in (Path('/home/duckcy/.config/shopaikey'),Path('/home/duckcy/work/live-assistant/data'),root/'data'))
    if deny:blocked.append(event);raise RuntimeError('QA offline/private')
sys.addaudithook(audit)
result={'scope':'artificial exclusive-lock control; NOT reproduction of historical VisionContext failure'}
with tempfile.TemporaryDirectory(prefix='qa-exclusive-control-') as temp:
    ledger=BudgetLedger(Path(temp)/'ledger.sqlite3')
    with ledger._connect() as holder:
        result['journal_mode']=holder.execute('PRAGMA journal_mode').fetchone()[0]
        result['locking_mode']=holder.execute('PRAGMA locking_mode=EXCLUSIVE').fetchone()[0]
        holder.execute('BEGIN IMMEDIATE')
        holder.execute("INSERT INTO request_providers VALUES ('fixture','shopaikey','fixture-model')")
        holder.commit()
        result['holder_pid']=os.getpid();result['holder_still_open']=True
        start=time.monotonic()
        try:ledger.snapshot();raise AssertionError('expected busy with artificial exclusive holder')
        except sqlite3.OperationalError as e:
            result['error']={'type':type(e).__name__,'message':str(e),'code':e.sqlite_errorcode,
                'name':e.sqlite_errorname,'seconds':time.monotonic()-start}
            assert e.sqlite_errorcode==sqlite3.SQLITE_BUSY
    assert ledger.snapshot()['requests']=={}
    result.update(after_holder_close_snapshot_passed=True,blocked_attempts=blocked)
out.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))

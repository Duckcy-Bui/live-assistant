"""Một probe nhẹ, kho tạm giả: xóa/TTL của note cũ mới bị coi unsafe."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import types

root,output=map(Path,sys.argv[1:]);sys.path.insert(0,str(root))
from server.brain.memory_schema import MemoryError
from server.brain.memory_store import MemoryStore
from server.brain.test_memory_store import save

raw=subprocess.check_output(['git','show','d383dd72:server/brain/memory_schema.py'],cwd=root,text=True)
old=types.ModuleType('qa_old_schema');exec(compile(raw,'<old tracked schema>','exec'),old.__dict__)
with tempfile.TemporaryDirectory(prefix='qa-ev4-retention-') as folder:
    now=[10000];store=MemoryStore(Path(folder)/'memory',now=lambda:now[0])
    note=save(store,session='legacy-fixture');path=store.root/'chung'/(note['id']+'.json')
    obj=json.loads(path.read_text());obj['content']['goal']='CCCD: ０００００００００００１'
    obj['content']=old.content(obj['content'],store.policy)
    path.write_text(json.dumps(obj,ensure_ascii=False));before=path.read_bytes()
    clean=save(store,session='plain-fixture');clean_path=store.root/'chung'/(clean['id']+'.json')
    epoch=store.state('chung')['epoch'];reason=None
    try:store.delete('chung',[note['id']],epoch=epoch,confirmed=True)
    except MemoryError as exc:reason=str(exc)
    assert reason=='unsafe_content' and path.read_bytes()==before
    assert store.state('chung')['epoch']==epoch and clean_path.is_file()
    now[0]=max(note['expires_at'],clean['expires_at'])+1
    removed=store.cleanup()
    assert removed=={'chung':1} and not clean_path.exists()
    assert path.is_file() and path.read_bytes()==before
    result=dict(fixture_only=True,old_content_valid=True,delete_reason=reason,
        cleanup_after_expiry=removed,control_safe_note_removed=True,
        newly_unsafe_note_still_exists_after_expiry=True,unsafe_bytes_unchanged=True,
        unsafe_sha256=hashlib.sha256(before).hexdigest(),no_real_note_opened=True)
output.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))

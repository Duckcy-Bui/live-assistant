"""Regression từ QA legacy-delete-ttl: cùng input cũ, kết quả mong muốn xóa/TTL được."""
import json
import subprocess
import types
import pytest
from server.brain.memory_schema import MemoryError
from server.brain.memory_store import MemoryStore
from server.brain.test_memory_store import save

ROWS=[('E01_literal',r'mật kh\u200bẩu là VN_FIXTURE_ONLY'),
      ('E01_real','mật kh\u200bẩu là VN_FIXTURE_ONLY'),
      ('E02','mật khẩu của em là VN_FIXTURE_ONLY'),
      ('E03','CCCD: ０００００００００００１'),
      ('E04_literal',r'mật kh\nẩu là VN_FIXTURE_ONLY'),
      ('E04_real','mật kh\nẩu là VN_FIXTURE_ONLY')]

@pytest.mark.parametrize('operation',['delete','cleanup'])
@pytest.mark.parametrize('case,source',ROWS,ids=[x[0] for x in ROWS])
def test_legacy_delete_and_expiry_while_read_stays_filtered(tmp_path,case,source,operation):
    old=types.ModuleType('old_schema')
    raw=subprocess.check_output(['git','show','d383dd72:server/brain/memory_schema.py'],text=True)
    exec(compile(raw,'<tracked old schema>','exec'),old.__dict__)
    now=[10000];store=MemoryStore(tmp_path/'memory',now=lambda:now[0])
    note=save(store,session='legacy-fixture');path=store.root/'chung'/(note['id']+'.json')
    record=json.loads(path.read_text());record['content']['goal']=source
    record['content']=old.content(record['content'],store.policy)
    path.write_text(json.dumps(record,ensure_ascii=False));before=path.read_bytes()
    # Sibling expires one second later, so cleanup at legacy boundary must preserve it.
    now[0]+=1
    clean=save(store,session='plain-fixture');clean_path=path.parent/(clean['id']+'.json')
    clean_bytes=clean_path.read_bytes()
    with pytest.raises(MemoryError,match='^unsafe_content$'):store.get('chung',note['id'])
    assert [r['id'] for r in store.list('chung')['notes']]==[clean['id']]
    assert store.list('chung')['warnings']==['invalid_file']
    assert store.previous('chung','next')['id']==clean['id']
    assert path.read_bytes()==before
    state=store.set_enabled('chung',False,store.state('chung')['epoch'])
    with pytest.raises(MemoryError,match='^confirmation_required$'):
        store.delete('chung',[note['id']],epoch=state['epoch'],confirmed=False)
    with pytest.raises(MemoryError,match='^stale_epoch$'):
        store.delete('chung',[note['id']],epoch=state['epoch']-1,confirmed=True)
    assert path.read_bytes()==before and store.state('chung')==state
    if operation=='delete':
        result=store.delete('chung',[note['id']],epoch=state['epoch'],confirmed=True)
        assert result=={**state,'epoch':state['epoch']+1}
    else:
        now[0]=note['expires_at']-.001
        assert store.cleanup()=={} and path.read_bytes()==before
        assert store.state('chung')==state
        now[0]=note['expires_at']
        assert store.cleanup()=={'chung':1}
        assert store.cleanup()=={}
    assert not path.exists() and clean_path.read_bytes()==clean_bytes
    assert store.state('chung')=={**state,'epoch':state['epoch']+1}
    (tmp_path/'qa-retention-result.json').write_text(json.dumps(dict(case=case,operation=operation,
        old_content_valid=True,unsafe_get_blocked=True,unsafe_list_hidden=True,unsafe_deleted=True,
        safe_sibling_bytes_unchanged=True,disabled=True,epoch_delta=1)))

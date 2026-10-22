"""T5.11: kho thật trên thư mục tạm; không đọc data/memory hay key thật."""
from dataclasses import replace
import json
import os
from unittest.mock import patch
from uuid import uuid4

import pytest

from server.brain.memory import empty_content
from server.brain.memory_policy import MemoryPolicy
from server.brain.memory_schema import MemoryError, content, parse_summary
from server.brain.memory_store import MemoryStore
from server.brain.test_observe_budget import FakeClock


VALUE = {**empty_content(), 'title': 'Kiểm thử', 'pending': ['Chưa chạy test'],
         'next_step': 'Chạy test với dữ liệu mẫu.'}
SCOPE = dict(kind='manual', start_ms=1000, end_ms=2000, message_count=0,
             interrupted_count=0, missing_ack_count=0)


@pytest.fixture
def store(tmp_path):
    return MemoryStore(tmp_path/'memory', now=lambda: 10000)


def save(store, *, profile='chung', session='session-1', value=None, scope=None, note=None):
    state = store.state(profile)
    if not state['enabled']:
        state = store.set_enabled(profile, True, state['epoch'])
    return store.save(profile, note['id'] if note else uuid4().hex, session,
                      value or VALUE, scope or SCOPE, epoch=state['epoch'],
                      revision=note['revision'] if note else 0, confirmed=True)[0]


def test_permissions_confirmation_revision_and_previous_session(store):
    state = store.state('chung')
    assert not state['enabled']
    with pytest.raises(MemoryError, match='confirmation_required'):
        store.save('chung', uuid4().hex, 's', VALUE, SCOPE, epoch=0, revision=0, confirmed=False)
    note = save(store)
    for path in (store.root, store.root/'chung'):
        assert path.stat().st_mode & 0o777 == 0o700
    for path in store.root.rglob('*'):
        if path.is_file(): assert path.stat().st_mode & 0o777 == 0o600
    assert store.previous('chung', 'session-1') is None
    assert store.previous('chung', 'next')['id'] == note['id']
    newer = save(store, note=note)
    assert newer['revision'] == 2
    assert len(store.list('chung')['notes']) == 1
    with pytest.raises(MemoryError, match='session_already_saved'):
        save(store)


def test_expiry_boundary_read_does_not_extend_and_cleanup_preserves_foreign(store):
    note = save(store)
    foreign = store.root/'chung'/'user-file.txt'; foreign.write_text('fixture')
    corrupt = store.root/'chung'/(uuid4().hex+'.json'); corrupt.write_text('{}'); corrupt.chmod(0o600)
    store.now = lambda: note['expires_at'] - .001
    assert store.get('chung', note['id'])[0]['expires_at'] == note['expires_at']
    store.now = lambda: note['expires_at']
    assert not store.list('chung')['notes']
    with pytest.raises(MemoryError, match='expired'): store.get('chung', note['id'])
    assert store.cleanup() == {'chung': 1}
    assert foreign.exists() and corrupt.exists()


def test_retention_count_and_edit_does_not_make_old_session_newest(store):
    store.policy = replace(store.policy, max_notes=2)
    old = save(store, session='a', scope={**SCOPE, 'end_ms': 1000})
    store.now = lambda: 10001
    recent = save(store, session='b', scope={**SCOPE, 'end_ms': 3000})
    store.now = lambda: 10002
    save(store, session='a', note=old, scope=old['scope'])
    assert store.previous('chung', 'c')['id'] == recent['id']
    store.now = lambda: 10003
    save(store, session='c', scope={**SCOPE, 'end_ms': 4000})
    assert len(store.list('chung')['notes']) == 2
    assert not (store.root/'chung'/(recent['id']+'.json')).exists()


def test_delete_invalidates_old_epoch_across_store_restart(store):
    note = save(store); epoch = store.state('chung')['epoch']
    store.delete('chung', [note['id']], epoch=epoch, confirmed=True)
    restarted = MemoryStore(store.root, now=store.now)
    with pytest.raises(MemoryError, match='stale_epoch'):
        restarted.save('chung',note['id'],'session-1',VALUE,SCOPE,epoch=epoch,revision=0,confirmed=True)
    assert restarted.previous('chung', 'new') is None
    assert store.state('code')['epoch'] == 0


def test_confirmed_edit_renews_expiry_but_read_after_restart_does_not(tmp_path):
    clock=FakeClock();store=MemoryStore(tmp_path/'memory',now=clock.wall)
    original=save(store)
    clock.advance(29*86400)
    edited=save(store,note=original,value={**VALUE,'goal':'Đã sửa có xác nhận'})
    assert edited['created_at']==original['created_at']
    assert edited['expires_at']==clock.wall()+30*86400
    store=MemoryStore(store.root,now=clock.wall)
    clock.advance(86400)  # mốc hết hạn cũ không xóa bản đã sửa
    assert store.cleanup()=={}
    assert store.get('chung',edited['id'])[0]==edited
    clock.advance(29*86400-1)
    assert store.previous('chung','next')['expires_at']==edited['expires_at']
    clock.advance(1)
    assert store.previous('chung','next') is None
    assert store.cleanup()=={'chung':1}


def test_wall_rollback_rejects_edit_without_mutating_note_or_epoch(tmp_path):
    clock=FakeClock();store=MemoryStore(tmp_path/'memory',now=clock.wall)
    note=save(store);state=store.state('chung')
    path=store.root/'chung'/(note['id']+'.json');before=path.read_bytes()
    clock.epoch-=1
    with pytest.raises(MemoryError,match='clock_error'):
        save(store,note=note,value={**VALUE,'goal':'Không được ghi khi giờ lùi'})
    assert path.read_bytes()==before
    assert store.state('chung')==state


def test_disable_keeps_local_note_but_blocks_recall_and_save(store):
    note = save(store); state = store.state('chung')
    state = store.set_enabled('chung', False, state['epoch'])
    assert store.get('chung', note['id'])[0] == note
    with pytest.raises(MemoryError, match='disabled'): store.previous('chung','next')
    with pytest.raises(MemoryError, match='disabled'):
        store.save('chung',uuid4().hex,'next',VALUE,SCOPE,epoch=state['epoch'],revision=0,confirmed=True)


def test_atomic_write_failure_keeps_previous_note_and_cleans_only_own_temp(store):
    note = save(store); path = store.root/'chung'/(note['id']+'.json')
    before = path.read_bytes(); replace_real = os.replace
    def failing(src, dst):
        if dst == path: raise OSError('fixture disk full')
        replace_real(src,dst)
    with patch('server.brain.memory_store.os.replace', side_effect=failing), pytest.raises(OSError):
        save(store,note=note,value={**VALUE,'goal':'Nội dung thay đổi'})
    assert path.read_bytes() == before
    assert not list(path.parent.glob('.tmp-*'))


def test_failed_delete_advances_epoch_but_never_reports_success(store):
    note=save(store);epoch=store.state('chung')['epoch']
    with patch('pathlib.Path.unlink',side_effect=OSError('fixture permission')), pytest.raises(OSError):
        store.delete('chung',[note['id']],epoch=epoch,confirmed=True)
    assert store.state('chung')['epoch']>epoch
    assert store.get('chung',note['id'])[0]==note
    with pytest.raises(MemoryError,match='stale_epoch'):
        store.save('chung',note['id'],'session-1',VALUE,SCOPE,epoch=epoch,revision=1,confirmed=True)


@pytest.mark.parametrize('attack',['symlink','hardlink','permissions','oversize','wrong_profile','version'])
def test_untrusted_files_fail_closed_without_removing_them(store,tmp_path,attack):
    note = save(store); path=store.root/'chung'/(note['id']+'.json')
    if attack == 'symlink':
        outside=tmp_path/'outside'; outside.write_bytes(path.read_bytes()); path.unlink(); path.symlink_to(outside)
    elif attack == 'hardlink': os.link(path,tmp_path/'hardlink')
    elif attack == 'permissions': path.chmod(0o644)
    elif attack == 'oversize': path.write_text('x'*8193)
    else:
        note['profile_id' if attack=='wrong_profile' else 'version'] = 'code' if attack=='wrong_profile' else 2
        path.write_text(json.dumps(note))
    with pytest.raises((MemoryError,OSError)): store.get('chung',note['id'])
    assert store.list('chung')['warnings'] == ['invalid_file']
    store.cleanup()
    assert path.exists()


def test_reject_symlink_root_profile_and_path_traversal(tmp_path,store):
    alias=tmp_path/'alias'; alias.symlink_to(store.root,target_is_directory=True)
    with pytest.raises(MemoryError): MemoryStore(alias)
    (store.root/'code').symlink_to(tmp_path,target_is_directory=True)
    with pytest.raises(MemoryError): store.state('code')
    with pytest.raises(MemoryError): store.state('../outside')
    with pytest.raises(MemoryError): store.get('chung','../outside')


@pytest.mark.parametrize('unsafe',['sk-fixturesecret123456', 'password=fixture', 'mật khẩu là fixture', 'Bearer fixture',
                                  'data:image/png;base64,AAAA','User: toàn bộ transcript','<script>x</script>'])
def test_content_filter_applies_to_edits_and_model_json(unsafe):
    value={**VALUE,'goal':unsafe}
    with pytest.raises(MemoryError): content(value,MemoryPolicy())
    with pytest.raises(MemoryError): parse_summary(json.dumps(value),MemoryPolicy())


def test_duplicate_keys_and_bounds_rejected():
    with pytest.raises(MemoryError): parse_summary('{"title":"a","title":"b"}',MemoryPolicy())
    for field,value in [('next_step','x'*161),('goal','x '*751),('done',[{'text':'a','source':'verified'}]),
                        ('title','a b c d e f g h i')]:
        with pytest.raises(MemoryError): content({**VALUE,field:value},MemoryPolicy())

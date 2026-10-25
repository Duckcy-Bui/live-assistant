"""Note cũ không qua bộ lọc mới vẫn xóa/TTL được; chỉ dùng kho tạm."""
from dataclasses import replace
import json
import os
from unittest.mock import patch

import pytest

from server.brain.memory_schema import MemoryError
from server.brain.memory_store import MemoryStore
from server.brain.test_memory_store import save


@pytest.fixture
def legacy(tmp_path):
    store = MemoryStore(tmp_path/'memory', now=lambda: 10000)
    note = save(store)
    path = store.root/'chung'/(note['id']+'.json')
    # Cùng fixture legacy của QA7826553b: hợp lệ dưới d383dd72,
    # bị bộ lọc E01–E04 mới chặn. Không sửa note thật của người dùng.
    note['content']['goal'] = 'CCCD: ０００００００００００１'
    path.write_text(json.dumps(note, ensure_ascii=False), encoding='utf-8')
    return store, note, path


def test_hidden_note_confirmed_delete_works_disabled_and_invalidates(legacy):
    store, note, path = legacy
    safe = save(store, session='safe')
    safe_path = path.parent/(safe['id']+'.json')
    safe_bytes = safe_path.read_bytes()
    before = path.read_bytes()
    assert [n['id'] for n in store.list('chung')['notes']] == [safe['id']]
    assert store.previous('chung', 'next')['id'] == safe['id']
    with pytest.raises(MemoryError, match='unsafe_content'):
        store.get('chung', note['id'])
    assert path.read_bytes() == before
    state = store.set_enabled('chung', False, store.state('chung')['epoch'])
    class Listener:
        def __init__(self): self.calls = []
        def invalidate(self, profile): self.calls.append(profile)
    listener = Listener()
    store.listeners.add(listener)
    after = store.delete('chung', [note['id']], epoch=state['epoch'], confirmed=True)
    assert after == {**state, 'epoch': state['epoch']+1}
    assert listener.calls == ['chung']
    assert not path.exists()
    assert safe_path.read_bytes() == safe_bytes
    with pytest.raises(MemoryError, match='stale_epoch'):
        store.delete('chung', [safe['id']], epoch=state['epoch'], confirmed=True)


def test_unsafe_expiry_exact_boundary_while_disabled(legacy):
    store, note, path = legacy
    safe = save(store, session='safe')
    state = store.set_enabled('chung', False, store.state('chung')['epoch'])
    before = path.read_bytes()
    store.now = lambda: note['expires_at']-.001
    assert store.cleanup() == {}
    assert path.read_bytes() == before
    assert store.state('chung') == state
    store.now = lambda: note['expires_at']
    assert store.cleanup() == {'chung': 2}
    assert not path.exists()
    assert not (path.parent/(safe['id']+'.json')).exists()
    assert store.state('chung') == {**state, 'epoch': state['epoch']+1}
    assert store.cleanup() == {}
    assert store.state('chung')['epoch'] == state['epoch']+1


def test_unsafe_notes_count_in_max_notes_pruning(legacy):
    store, note, path = legacy
    store.policy = replace(store.policy, max_notes=2)
    store.now = lambda: 10001
    second = save(store, session='second')
    assert path.exists()  # Không xóa trước hạn hoặc trước khi vượt quota.
    store.now = lambda: 10002
    third = save(store, session='third')
    assert not path.exists()
    assert {n['id'] for n in store.list('chung')['notes']} == {second['id'], third['id']}


@pytest.mark.parametrize('operation', ['delete', 'cleanup'])
def test_removal_does_not_parse_content_or_expose_it(legacy, operation):
    store, note, path = legacy
    note['content'] = ['invalid content shape, fixture only']
    path.write_text(json.dumps(note), encoding='utf-8')
    with patch('server.brain.memory_store.content', side_effect=AssertionError('content must not be read for removal')):
        if operation == 'delete':
            result = store.delete('chung', [note['id']], epoch=store.state('chung')['epoch'], confirmed=True)
            assert set(result) == {'version', 'epoch', 'enabled'}
        else:
            store.now = lambda: note['expires_at']
            assert store.cleanup() == {'chung': 1}
    assert not path.exists()


@pytest.mark.parametrize('confirmed,epoch_delta,error', [(False, 0, 'confirmation_required'), (True, -1, 'stale_epoch')])
def test_confirmation_and_epoch_still_required(legacy, confirmed, epoch_delta, error):
    store, note, path = legacy
    state = store.state('chung'); before = path.read_bytes()
    with pytest.raises(MemoryError, match=error):
        store.delete('chung', [note['id']], epoch=state['epoch']+epoch_delta, confirmed=confirmed)
    assert path.read_bytes() == before
    assert store.state('chung') == state


@pytest.mark.parametrize('attack', ['symlink', 'hardlink', 'permissions', 'oversize', 'wrong_profile', 'version', 'scope', 'expiry'])
def test_removal_retains_filesystem_and_metadata_guards(legacy, tmp_path, attack):
    store, note, path = legacy
    if attack == 'symlink':
        outside = tmp_path/'outside'; outside.write_bytes(path.read_bytes())
        path.unlink(); path.symlink_to(outside)
    elif attack == 'hardlink': os.link(path, tmp_path/'outside')
    elif attack == 'permissions': path.chmod(0o644)
    elif attack == 'oversize': path.write_bytes(b'x'*(store.policy.max_file_bytes+1))
    else:
        key, value = {'wrong_profile': ('profile_id', 'code'), 'version': ('version', 2),
                      'scope': ('scope', {}), 'expiry': ('expires_at', note['created_at'])}[attack]
        note[key] = value
        path.write_text(json.dumps(note), encoding='utf-8')
    state = store.state('chung'); before = path.read_bytes()
    with pytest.raises((MemoryError, OSError)):
        store.delete('chung', [note['id']], epoch=state['epoch'], confirmed=True)
    store.now = lambda: 10000+31*86400
    assert store.cleanup() == {}
    assert path.read_bytes() == before
    assert store.state('chung') == state

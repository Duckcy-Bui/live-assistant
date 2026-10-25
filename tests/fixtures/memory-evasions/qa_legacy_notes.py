"""Chỉ kho tạm giả; kiểm tác động PC khi nâng safe_text, không mở note thật."""
import hashlib
import json
from pathlib import Path
import subprocess
import types
import unicodedata

import pytest
from server.brain.memory_schema import safe_text, MemoryError
from server.brain.memory_store import MemoryStore
from server.brain.test_memory_store import save

BASE='d383dd72'
ROWS=[('E01_literal',r'mật kh\u200bẩu là VN_FIXTURE_ONLY'),
      ('E01_real','mật kh\u200bẩu là VN_FIXTURE_ONLY'),
      ('E02','mật khẩu của em là VN_FIXTURE_ONLY'),
      ('E03','CCCD: ０００００００００００１'),
      ('E04_literal',r'mật kh\nẩu là VN_FIXTURE_ONLY'),
      ('E04_real','mật kh\nẩu là VN_FIXTURE_ONLY')]


def legacy_schema():
    source=subprocess.check_output(['git','show',BASE+':server/brain/memory_schema.py'],text=True)
    module=types.ModuleType('qa_legacy_schema')
    exec(compile(source,'<tracked legacy memory_schema>','exec'),module.__dict__)
    return module


@pytest.mark.parametrize('case,source',ROWS,ids=[x[0] for x in ROWS])
def test_old_valid_note_hidden_without_changing_file_or_permissions(tmp_path,case,source):
    old=legacy_schema()
    assert old.safe_text(source)==source
    store=MemoryStore(tmp_path/'memory',now=lambda:10000)
    note=save(store)
    path=store.root/'chung'/(note['id']+'.json')
    record=json.loads(path.read_text())
    record['content']['goal']=source
    # Cả content chứ không chỉ chuỗi goal phải hợp lệ dưới validator lịch sử.
    record['content']=old.content(record['content'],store.policy)
    path.write_text(json.dumps(record,ensure_ascii=False))
    before=path.read_bytes();mode=path.stat().st_mode&0o777
    epoch=store.state('chung')['epoch']
    for _ in range(2):
        rows=store.list('chung')
        assert rows['notes']==[] and rows['warnings']==['invalid_file']
        assert rows['state']['epoch']==epoch
        with pytest.raises(MemoryError,match='^unsafe_content$'):
            store.get('chung',note['id'])
        assert path.is_file() and path.read_bytes()==before
        assert path.stat().st_mode&0o777==mode==0o600
    (tmp_path/'qa-result.json').write_text(json.dumps(dict(case=case,legacy_content_valid=True,
        current_list_hidden=True,get_reason='unsafe_content',file_kept=True,
        content_sha256=hashlib.sha256(before).hexdigest(),mode=oct(mode),epoch_unchanged=True)))


@pytest.mark.parametrize('source',[
    'Số đơn １２３４５６','Chữ\u200b an toàn 🌱.',r'Đây là\n trong tài liệu.',
    'Mật khẩu của em cần đổi định kỳ.','CCCD đang chờ xác minh',
    unicodedata.normalize('NFD','Tiếng Việt an toàn.')])
def test_safe_output_is_old_nfc_strip_not_detection_view(source):
    assert safe_text(source)==legacy_schema().safe_text(source)

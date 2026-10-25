"""M1: vector schema ghi chú PC v1 bằng fixture; không đọc kho thật, key, model hay mạng."""
import argparse
import copy
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from server.brain.memory_policy import MemoryPolicy
from server.brain.memory_schema import MemoryError
from server.brain.memory_store import MemoryStore

TARGET = ROOT / 'android/app/src/test/resources/brain/memory-note-v1.json'
SOURCE = ['server/brain/memory_schema.py', 'server/brain/memory_store.py', 'server/brain/memory_policy.py',
          'android/tools/sinh_mau_memory_note.py']
BASE = dict(version=1, id='1'*32, session_id='fixture-session', profile_id='chung', revision=1,
            created_at=1800000000, updated_at=1800000000, expires_at=1802592000, confirmed=True,
            content=dict(title='Việc đang làm', goal='Kiểm kho ghi chú', done=[dict(text='Đã mở dự án', source='user_reported')],
                         pending=['Chưa kiểm xong'], next_step='Chạy kiểm thử', uncertain=['Chưa rõ thiết bị']),
            scope=dict(kind='manual', start_ms=10, end_ms=20, message_count=2, interrupted_count=0, missing_ack_count=0))


def build():
    cases = []
    def case(name, mutate):
        item = copy.deepcopy(BASE); mutate(item)
        original = json.dumps(item, ensure_ascii=False, separators=(',', ':'))
        # Gọi validator PC thật; _read được inject fixture RAM, không constructor/kho đĩa.
        store = object.__new__(MemoryStore); store.policy = MemoryPolicy(); store._read = lambda _: copy.deepcopy(item)
        try:
            result = store._record(Path(item['id']+'.json'), item['profile_id'])
            expected = json.dumps(result, ensure_ascii=False, separators=(',', ':')); valid = True
        except (MemoryError, TypeError, ValueError):
            expected = None; valid = False
        cases.append(dict(name=name, input_json=original, valid=valid, normalized_json=expected))
    case('base', lambda _: None)
    for profile in ('code', 'nestwidget', 'viet-tai-lieu'):
        case(profile, lambda r, p=profile: r.update(profile_id=p))
    for name, field, value in [
        ('nfd_strip', 'title', '  Việc đã làm  '), ('emoji_80_points', 'title', '🌱'*80),
        ('emoji_81_points', 'title', '🌱'*81), ('title_9_words', 'title', 'một '*9),
        ('next_160', 'next_step', 'đ'*160), ('next_161', 'next_step', 'đ'*161),
        ('content_large', 'goal', 'đ '*750), ('content_emoji', 'goal', '🌱 '*500),
        ('private_key', 'goal', 'sk-fixtureonly12345678'), ('password', 'goal', 'mật khẩu: gia-lap'),
        ('bearer', 'goal', 'Bearer fixture'), ('html', 'goal', '<script>x</script>'),
        ('fence', 'goal', '```text'), ('transcript', 'goal', 'user: fixture'),
        ('audio', 'goal', 'data:audio/wav,fixture'), ('nul', 'goal', 'a\0b'),
        ('empty_title', 'title', ' \t '), ('pending_3', 'pending', ['a','b','c']),
        ('uncertain_3', 'uncertain', ['a','b','c']), ('pending_empty', 'pending', [' ']),
    ]:
        case(name, lambda r, f=field, v=value: r['content'].__setitem__(f, v))
    for source in ('assistant_said','user_confirmed','invented'):
        case(source, lambda r,s=source:r['content']['done'][0].update(source=s))
    case('unknown_content_key', lambda r:r['content'].update(extra='fixture'))
    case('unknown_record_key', lambda r:r.update(extra='fixture'))
    case('false_confirmed', lambda r:r.update(confirmed=False))
    case('bool_revision', lambda r:r.update(revision=True))
    case('scope_wrong_order', lambda r:r['scope'].update(end_ms=1))
    case('scope_bool', lambda r:r['scope'].update(message_count=True))
    return dict(schema=1, scope='PC note schema fixture; no disk/runtime', sources={
        p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in SOURCE}, cases=cases)


def main():
    p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');args=p.parse_args()
    value=build(); b=(json.dumps(value,ensure_ascii=False,indent=2)+'\n').encode()
    if args.check:
        if TARGET.read_bytes()!=b: raise SystemExit('VECTOR_MISMATCH')
    else:
        TARGET.parent.mkdir(parents=True,exist_ok=True);TARGET.write_bytes(b)
    print(f'ORACLE_MATCH cases={len(value["cases"])} sha256={hashlib.sha256(b).hexdigest()}')

if __name__=='__main__':main()

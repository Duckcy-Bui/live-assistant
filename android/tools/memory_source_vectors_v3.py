"""M2 v3: PC thật và Kotlin cùng chặn E01–E04; artifact cũ chỉ đọc."""
import argparse
import hashlib
import json
import unicodedata as U
import memory_source_vectors_v2 as V2
from server.brain.memory_schema import safe_text, MemoryError
from server.brain.memory_secret_labels import secret_labels

ROOT=V2.ROOT
HISTORICAL={name: sha for name,sha in (
 ('memory-source-v1.json','dc76780bf3a643aee928919e0aa66fa00a00a373bce9ee8d3c537d3304fca137'),
)}
# v2/mark artifact được ghim ở commit cha; không tái sinh với PC mới.

def history():
    base=ROOT/'android/app/src/test/resources/brain'
    pins=json.loads((base/'memory-source-history-pins.json').read_text())
    for name,sha in pins.items():
        assert hashlib.sha256((base/name).read_bytes()).hexdigest()==sha,name
    assert pins['memory-source-v1.json']==HISTORICAL['memory-source-v1.json']
    return pins


def extras():
    cases=[]
    for name, gap in [('zwb','\u200b'),('zwnj','\u200c'),('zwj','\u200d'),('bom','\ufeff'),
                     ('escape',r'\u200b'),('escape_upper',r'\U200B'),('lf','\n'),('lf_literal',r'\n')]:
        for label in ['mật kh{}ẩu là VN_FIXTURE_ONLY','CC{}CD: ０００００００００００１']:
            cases.append((name+str(len(cases)),label.format(gap),False))
    for s in ['mật khẩu của em là VN_FIXTURE_ONLY','khóa API của em: VN_FIXTURE_ONLY',
              'CCCD: ０００００００００００１','CMND của em là ００００００００１',
              'so can cuoc cua em: １２３','mật kh\nẩu của em là VN_FIXTURE_ONLY',
              'ma\U0001D165t khau cua em la VN_FIXTURE_ONLY']:
        cases.append(('label'+str(len(cases)),s,False))
    for i,s in enumerate(['Không ghi mật khẩu.','Mật khẩu của em cần đổi định kỳ.',
        'CCCD đang chờ xác minh','Số đơn １２３４５６','OTP hết hạn sau 30 giây',
        'Chữ\u200b an toàn 😀.','Đây là\\u200b trong tài liệu.',
        'Ghi chú dòng\\n tiếp theo.','mật kh\nác là tài liệu','Mật khẩu\nkhông có trong ghi chú.',
        'API không phải khóa.','CCCD không được chia sẻ.','Chữ 𝄞 an toàn.']):
        cases.append(('negative'+str(i),s,True))
    return cases


def row(name,text):
    e=V2.reference(text)
    if isinstance(text,str) and not any(r in e['reasons'] for r in ('TOO_LONG','INVALID_TEXT')):
        found=secret_labels(text)
        if found:e=dict(redacted=V2.V1.MASK,reasons=sorted(set(e['reasons'])|found),can_send=False,sendable=None)
    try: pc=dict(allowed=True,normalized=safe_text(text),reason=None)
    except MemoryError as ex: pc=dict(allowed=False,normalized=None,reason=str(ex))
    assert pc['allowed'] or not e['can_send'],name
    return dict(name=name,input=text,pc=pc,expected=e)


def artifact():
    history()
    old=json.loads((ROOT/'android/app/src/test/resources/brain/memory-source-v2.json').read_text())
    rows=[row(r['name'],r['input']) for r in old['cases']]
    messages=[]
    for name,text,allowed in extras():
        r=row('E_'+name,text)
        assert r['pc']['allowed']==allowed and r['expected']['can_send']==allowed,name
        rows.append(r)
        if not allowed:
            parts=text.split(' ');m=row(name,'\n'.join(parts));m['parts']=parts
            assert not m['pc']['allowed'] and not m['expected']['can_send']
            messages.append(m)
    pins=['server/brain/memory_schema.py','server/brain/memory_secret_labels.py',
          'android/tools/memory_source_vectors.py','android/tools/memory_source_vectors_v2.py',
          'android/tools/memory_source_vectors_v3.py']
    return dict(schema=3,fixture_only=True,policy='E01-E04-labels',historical=history(),
        source_sha256={p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in pins},cases=rows,messages=messages)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');a=p.parse_args()
    target=ROOT/'android/app/src/test/resources/brain/memory-source-v3.json'
    doc=artifact();raw=(json.dumps(doc,ensure_ascii=False,indent=2,sort_keys=True)+'\n').encode()
    if a.check:assert target.read_bytes()==raw,'VECTOR_MISMATCH'
    else:target.write_bytes(raw)
    print('ORACLE_MATCH',len(doc['cases']),'sources',len(doc['messages']),'messages; HISTORY_UNCHANGED')

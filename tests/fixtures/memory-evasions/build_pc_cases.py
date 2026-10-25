"""Oracle actual PC từ checkout ghim; tất cả là câu fixture tự đặt."""
import hashlib
import json
from pathlib import Path
import sys
import unicodedata

root,target=map(Path,sys.argv[1:]);sys.path.insert(0,str(root))
from server.brain.memory_schema import safe_text,MemoryError

gaps=['\u200b','\u200c','\u200d','\ufeff',r'\u200b',r'\U200C',r'\ufeff','\n',r'\n','\U0001d165']
templates=['mật kh{}ẩu là VN_FIXTURE_ONLY','khóa A{}PI của em: VN_FIXTURE_ONLY',
           'CC{}CD: ０００００００００００１','căn cư{}ớc của em là １２３']
rows=[]
for i,t in enumerate(templates):
    for j,g in enumerate(gaps):
        value=t.format(g)
        # Viết hoa nhãn, giữ escape LF hợp lệ \n; \N không thuộc chính sách E04.
        for k,s in enumerate([value,value.upper().replace(r'\N',r'\n'),unicodedata.normalize('NFD',value)]):
            try:safe_text(s);blocked=False
            except MemoryError:blocked=True
            assert blocked,(i,j,k)
            rows.append(dict(id=f'label{i}_gap{j}_form{k}',input=s,pc_blocked=blocked))
doc=dict(fixture_only=True,source_sha256={p:hashlib.sha256((root/p).read_bytes()).hexdigest()
    for p in ['server/brain/memory_schema.py','server/brain/memory_secret_labels.py']},cases=rows)
target.write_text(json.dumps(doc,ensure_ascii=False,indent=2)+'\n')
print('ACTUAL_PC_BLOCKED',len(rows))

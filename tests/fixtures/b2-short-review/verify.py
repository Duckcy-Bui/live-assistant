"""Chỉ Git + stdlib, không import loader/app hoặc ghi profiles."""
import hashlib,json,re,subprocess,tomllib
from pathlib import Path
REF='c3a2abb3642883f4505e55b2e20a648d5f89092a'
BASE='a608a36e7df4308d672c6f3acf41543c8bf8c4f6'
PO='fdd6421194873eacae79cd4f8a625d851c54b6aa'
def read(ref,path):return subprocess.check_output(['git','show',ref+':'+path])
def sha(b):return hashlib.sha256(b).hexdigest()
raw=read(REF,'docs/spec/prompt-b2-short-draft.md');doc=raw.decode()
shared=re.search(r'## 2\..*?```text\n(.*?)```',doc,re.S)[1].strip()
private=dict(re.findall(r'### `(profiles/[^`]+)`\s*```text\n(.*?)```',doc,re.S))
assert len(private)==4
manifest=tomllib.loads(read(BASE,'profiles/manifest.toml').decode())
loader=read(BASE,'server/brain/profiles.py').decode()
assert 'shared = read(data["shared_system_prompt"], 2400).strip()' in loader
assert 'private = read(entry["system_prompt"], 2400).strip()' in loader
assert 'system = shared + "\\n\\n" + private' in loader
assert 'len(system.encode("utf-8")) > 2400' in loader
po=read(PO,'docs/spec/prompt-b2-draft.md').decode()
full_blocks=re.findall(r'```text\n(.*?)```',po.split('## 6.',1)[1],re.S)
assert len(full_blocks)==3
assert private['profiles/code.md']==full_blocks[1]
assert private['profiles/viet-tai-lieu.md']==full_blocks[2]
for name in ('chung','nghien-cuu-nestwidget'):
    assert private['profiles/'+name+'.md'].encode()==read(BASE,'profiles/'+name+'.md')
shared_table=re.search(r'System sau strip: \*\*(\d+) byte\*\*, SHA256 `([a-f0-9]{64})`',doc)
assert int(shared_table[1])==len(shared.encode())
assert shared_table[2]==sha(shared.encode())
rows={}
for key,p in manifest['profiles'].items():
    text=private['profiles/'+p['system_prompt']].strip()
    joined=shared+'\n\n'+text;b=joined.encode()
    table=re.search(r'^\| `'+re.escape(key)+r'` \| (\d+) \| (\d+) \| (\d+) \| \*\*(\d+)\*\* \| (\d+) \| `([a-f0-9]{64})` \|$',doc,re.M)
    assert table
    measured=[len(shared.encode()),len(text.encode()),2,len(b),2400-len(b)]
    assert measured==[int(x) for x in table.groups()[:5]]
    assert sha(b)==table[6] and len(b)<=2400
    rows[key]={'shared_bytes':measured[0],'private_bytes':measured[1],'joined_bytes':len(b),'remaining':2400-len(b),'sha256':sha(b)}
value={'revision':REF,'base':BASE,'po_full':PO,'document_sha256':sha(raw),
       'loader_sha256':sha(loader.encode()),'shared_sha256':sha(shared.encode()),
       'recipe':'shared.strip() + two LF + private.strip(); UTF-8','profiles':rows,
       'no_profiles_written':True,'no_runtime_imported':True,'not_q11_payload':True}
dest=Path(__file__).resolve().parents[3]/'bench/results/b2-short-review/check.json'
dest.parent.mkdir(parents=True,exist_ok=True);dest.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(value,ensure_ascii=False,indent=2))

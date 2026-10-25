"""Review độc lập T6.5b; chỉ loader/generator byte, không runtime/key/network."""
import base64
import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import random
import shutil
import subprocess
import sys
import tempfile
import tomllib
import unittest
ROOT=Path(__file__).resolve().parents[3]
PIN='257526db447cdda434011720cfd1e525afdb534f'
BASE='24739b6c'
ART=ROOT/'server/brain/reviews/t65b-257526db'
BLOCKED=[]
PRIVATE=Path.home()/'.config/shopaikey'
def audit(event,args):
    if event=='open' and isinstance(args[0],(str,bytes,os.PathLike)):
        p=Path(os.path.abspath(os.fsdecode(args[0])))
        if p==PRIVATE or p.is_relative_to(PRIVATE):
            BLOCKED.append('key');raise AssertionError('key_forbidden')
    if event in {'socket.connect','socket.bind','socket.getaddrinfo','socket.sendto'}:
        BLOCKED.append(event);raise AssertionError('network_forbidden')
sys.addaudithook(audit)
def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec)
    sys.modules[name]=m;spec.loader.exec_module(m);return m
PC=module('t65b_pc_review',ROOT/'server/brain/profiles.py')
GEN=module('t65b_gen_review',ROOT/'android/tools/sinh_prompt_ho_so.py')
LEGACY=ROOT/'android/app/src/main/assets/profiles/catalog.json'
VECTOR=ROOT/'android/app/src/test/resources/caidat/prompt-pc-24739b6c.json'
sha=lambda raw:hashlib.sha256(raw).hexdigest()
def gitblob(rev,path):return subprocess.check_output(['git','-C',str(ROOT),'show',rev+':'+path])
EVIDENCE={}

class Review(unittest.TestCase):
    def test_four_pc_vectors_are_exact_git_pinned_bytes(self):
        v=json.loads(VECTOR.read_bytes());generated=GEN.catalog(ROOT/'profiles',LEGACY)
        pc=PC.load_profiles(ROOT/'profiles');rows=[]
        self.assertEqual(v['loader_sha256'],sha(gitblob(BASE,'server/brain/profiles.py')))
        self.assertEqual(v['sources_sha256'],generated['sources_sha256'])
        for name,h in v['sources_sha256'].items():self.assertEqual(h,sha(gitblob(BASE,'profiles/'+name)))
        self.assertEqual({r['id'] for r in v['cases']},set(pc.profiles))
        for r in v['cases']:
            raw=pc.get(r['id']).system_prompt.encode('utf-8');g=next(x for x in generated['items'] if x['id']==r['id'])
            self.assertEqual(raw,base64.b64decode(r['base64'],validate=True))
            self.assertEqual(raw,g['system_prompt'].encode('utf-8'))
            self.assertEqual(len(raw),r['bytes']);self.assertEqual(sha(raw),r['sha256']);self.assertLessEqual(len(raw),2400)
            rows.append({'id':r['id'],'bytes':len(raw),'sha256':sha(raw)})
        EVIDENCE['profiles']=rows
        old=json.loads(LEGACY.read_bytes());spec=next(s for s in old['specs'] if s['id']=='chung')
        self.assertEqual(pc.get('chung').system_prompt,(old['shared'].strip()+'\n\n'+old['files'][spec['system_prompt']].strip()))

    def test_unicode_crlf_properties_match_loader_on_32_variants(self):
        rng=random.Random(6502);manifest=tomllib.loads((ROOT/'profiles/manifest.toml').read_text())
        edges=['\u0085','\u00a0','\u001c','\u001f','\u2028','\u2029','\u3000','\t','\r\n',' ']
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'profiles';shutil.copytree(ROOT/'profiles',p)
            for n in range(32):
                raw=(rng.choice(edges)+'A e\u0301\r\n\ufeffB\rC'+rng.choice(edges)).encode()
                (p/'code.md').write_bytes(raw)
                expected=PC.load_profiles(p).get('code').system_prompt.encode()
                got=next(r['system_prompt'].encode() for r in GEN.catalog(p,LEGACY)['items'] if r['id']=='code')
                self.assertEqual(expected,got);self.assertIn(b'\r\n',got);self.assertIn('e\u0301'.encode(),got);self.assertIn('\ufeff'.encode(),got)
        EVIDENCE['unicode_variants']=32

    def test_exact_2400_and_raw_limit_before_strip(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'profiles';shutil.copytree(ROOT/'profiles',p)
            shared=(p/'system.md').read_bytes().decode().strip();remain=2400-len(shared.encode())-2
            (p/'code.md').write_bytes(b'x'*remain)
            self.assertEqual(len(PC.load_profiles(p).get('code').system_prompt.encode()),2400)
            self.assertEqual(next(r['system_bytes'] for r in GEN.catalog(p,LEGACY)['items'] if r['id']=='code'),2400)
            for raw in (b'x'*(remain+1),b' '*2401+b'A',b'\xff'):
                (p/'code.md').write_bytes(raw)
                with self.assertRaises(PC.ProfileError):PC.load_profiles(p)
                with self.assertRaises((ValueError,UnicodeError)):GEN.catalog(p,LEGACY)

    def test_runtime_non_prompt_sources_unchanged_and_flag_absent(self):
        changed=subprocess.check_output(['git','-C',str(ROOT),'diff','--name-only',BASE,PIN],text=True).splitlines()
        forbidden=['android/app/src/main/java/vn/live/assistant/brain/','android/app/src/main/java/vn/live/assistant/giong/',
                   'android/app/src/main/AndroidManifest.xml','android/app/src/main/java/vn/live/assistant/phien/CauHinhGo.kt',
                   'android/app/src/main/java/vn/live/assistant/phien/CauHinhTraLoi.kt']
        self.assertFalse([p for p in changed if any(p.startswith(f) for f in forbidden)])
        tracked=subprocess.check_output(['git','-C',str(ROOT),'ls-tree','-r','--name-only',PIN],text=True).splitlines()
        self.assertFalse([p for p in tracked if p.endswith('profile-prompt.json')])
        EVIDENCE['candidate_changed_paths']=changed

if __name__=='__main__':
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Review))
    EVIDENCE.update(pin=PIN,base=BASE,tests=result.testsRun,failures=len(result.failures),errors=len(result.errors),audit_blocked=BLOCKED,
                    scope='Python source/byte only; JVM/archive evidence reported separately')
    ART.mkdir(exist_ok=True);(ART/'python-review.json').write_text(json.dumps(EVIDENCE,ensure_ascii=False,indent=2)+'\n')
    raise SystemExit(not result.wasSuccessful())

"""Review rebase chỉ Git/text/XML: không build/test/thiết bị/model/API."""
from pathlib import Path
import subprocess
import re
import json
import hashlib
import gzip
import xml.etree.ElementTree as ET

ROOT=Path('/home/duckcy/work/live-assistant/.worktrees/la-qa')
TMP=ROOT/'.scratch/android-rebase-review-917c9e4f'
TARGET='917c9e4f9540cd5b6ee14cc059d6bef75724282c'
BASE='75750d199c28ec71122948b442a79319946c6bca'
ACT='android/app/src/main/java/vn/live/assistant/nho/GhiChuActivity.kt'

def git(*args):return subprocess.check_output(['git',*args],cwd=ROOT)
def blob(rev,path):return git('show',rev+':'+path)
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
    docs={key:blob(rev,ACT).decode() for key,rev in [('main',BASE),('common','15d710d1'),('ui','2e310d2a'),('target',TARGET)]}
    TMP.mkdir(parents=True,exist_ok=True)
    for key in ['main','common','ui']:(TMP/(key+'.kt')).write_text(docs[key])
    merged=subprocess.run(['git','merge-file','-p','-L','main-a11y','-L','common','-L','ui-approved',str(TMP/'main.kt'),str(TMP/'common.kt'),str(TMP/'ui.kt')],capture_output=True,text=True)
    assert merged.returncode==4
    conflicts=re.findall(r'^<<<<<<< main-a11y\n(.*?)^=======\n(.*?)^>>>>>>> ui-approved\n',merged.stdout,re.M|re.S)
    assert len(conflicts)==4
    resolutions=[]
    modifier='modifier = Modifier.fillMaxWidth().sizeIn(minWidth = 48.dp, minHeight = 48.dp), '
    targets=[('Button(enabled','Button('+modifier+'enabled'),('OutlinedButton(enabled','OutlinedButton('+modifier+'enabled'),('confirmButton = { TextButton(enabled','confirmButton = { TextButton('+modifier+'enabled'),('dismissButton = { TextButton(onClick','dismissButton = { TextButton('+modifier+'onClick')]
    actual=merged.stdout
    for n,((left,right),(old,new)) in enumerate(zip(conflicts,targets),1):
        assert right.count(old)==1,(n,old)
        resolved=right.replace(old,new,1)
        block='<<<<<<< main-a11y\n'+left+'=======\n'+right+'>>>>>>> ui-approved\n'
        assert actual.count(block)==1
        actual=actual.replace(block,resolved,1)
        resolutions.append(dict(hunk=n,main=left,ui=right,resolution=resolved))
    assert actual==docs['target'],'A change outside the four conflict resolutions remains'
    # Per-pick bytes: exclude ONLY Activity in the UI pick; every other changed path must match.
    mapping=[('a6041ff2','5d61ac87'),('113a2dd4','76766ea8'),('eed937a9','8faa8586'),('15d710d1','9e777527'),('2e310d2a','90e29f1c'),('3f764fa8','69fe85c5')]
    pairs=[]
    for old,new in mapping:
        files=git('diff-tree','--no-commit-id','--name-only','-r',old).decode().splitlines()
        matches={}
        for name in files:
            if old=='2e310d2a' and name==ACT:continue
            a,b=blob(old,name),blob(new,name);assert a==b,(old,new,name)
            matches[name]=sha(a)
        pairs.append(dict(original=old,rebased=new,matched=matches))
    # Unchanged files outside the cherry-pick delta retain the a11y main bytes.
    a11y=['MainActivity.kt','caidat/CaiDatActivity.kt','bimat/NutXoaKeyHaiBuoc.kt','chup/KhungNoi.kt','trogiup/MauTroNang.kt']
    for p in a11y:
        name='android/app/src/main/java/vn/live/assistant/'+p
        assert blob(BASE,name)==blob(TARGET,name)
    markers=['safeDrawingPadding().imePadding()','isTraversalGroup = true','Role.Switch','onCheckedChange = null','clearAndSetSemantics','heading()','LiveRegionMode.Polite','heightIn(min = 56.dp)']
    assert all(m in actual for m in markers)
    assert actual.count('minWidth = 48.dp, minHeight = 48.dp')==17
    assert docs['main'].count('minWidth = 48.dp, minHeight = 48.dp')==16
    evidence='android/evidence/unavailable-rebase-69fe85c5/'
    data=json.loads(gzip.decompress(blob(TARGET,evidence+'full-junit.json.gz')))
    trees=[ET.fromstring(value) for value in data.values()]
    counts={k:sum(int(t.get(k,'0')) for t in trees) for k in ('tests','failures','errors','skipped')}
    assert counts==dict(tests=487,failures=0,errors=0,skipped=0)
    q=ET.fromstring(blob(TARGET,evidence+'qa-post-revoke-junit.xml'))
    probes={k:int(q.get(k,'0')) for k in ('tests','failures','errors','skipped')}
    assert probes==dict(tests=3,failures=0,errors=0,skipped=0)
    original_probe=blob('c64fd6bb','tests/fixtures/android-retention-review/QaAndroidRetentionTest.kt')
    assert blob(TARGET,evidence+'QaAndroidRetentionTest.kt')==original_probe
    full_run=json.loads(blob(TARGET,evidence+'full-run.json'));qa_run=json.loads(blob(TARGET,evidence+'qa-post-revoke-run.json'))
    assert full_run['returncode']==qa_run['returncode']==0
    assert full_run['q11_state_at_start']=='FREEZE_BEFORE_GO'
    assert qa_run['q11_state_at_start']=='REVOKED_BY_LEAD_MAIN_D78023AF'
    assert full_run['load_start'][0]<4 and qa_run['load_start'][0]<4
    return dict(verdict='PASS_SOURCE_ONLY_REBASE',target=TARGET,base=BASE,conflicts=4,exact_merge_composition_equal=True,
        resolutions=resolutions,per_commit_byte_matches=pairs,a11y_other_files_equal=a11y,a11y_markers=markers,
        modifiers_48dp=dict(base=16,merged=17),activity_sha256=sha(actual.encode()),
        frontend_report_jvm=counts,frontend_post_revoke_probes=probes,qa_probe_source_byte_equal=True,
        frontend_full_run=full_run,frontend_post_revoke_run=qa_run,qa_runtime_tests_rerun=False,
        no_build_gradle_adb_api_gpu=True)
if __name__=='__main__':print(json.dumps(main(),ensure_ascii=False,indent=2))

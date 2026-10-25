"""Lead-authorized final Q11 unblind review: pinned bytes, independent sums; no regrading."""
import os,sys,types,json,gzip,hashlib,subprocess
from pathlib import Path
from datetime import datetime
REV='b2917d7b46a5a0c83d7e84fb29267a2b31b4b689'
SCORE='37c1f23749fbd9d0bed3dafbd61d7b6a43533569'
BASE='server/brain/reviews/q11-run5-20261025/'
U=BASE+'unblinded/'
BLOCKED=[];OWN=Path('/home/duckcy/work/live-assistant/.worktrees/la-qa')
def audit(event,args):
    bad=event.startswith('socket.') or event=='sqlite3.connect'
    if event=='open' and isinstance(args[0],(str,bytes,os.PathLike)):
        path=Path(os.fsdecode(args[0])).absolute();s=str(path)
        bad=bad or '/.config/shopaikey/' in s or 'mapping-private' in s
        mode,flags=args[1:3];write=isinstance(mode,str) and any(c in mode for c in 'wax+') or isinstance(flags,int) and flags&(os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC)
        bad=bad or bool(write) and path.is_relative_to(OWN.parent.parent) and not path.is_relative_to(OWN)
    if event=='subprocess.Popen':
        cmd=args[1];bad=bad or not isinstance(cmd,(list,tuple)) or Path(str(cmd[0])).name!='git' or 'show' not in cmd
    if bad:BLOCKED.append(event);raise RuntimeError('QA forbidden IO')
sys.addaudithook(audit);sys.dont_write_bytecode=True
def blob(path,rev=REV):return subprocess.check_output(['git','show',rev+':'+path])
def sha(raw):return hashlib.sha256(raw).hexdigest()
def encoded(x):return (json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode()
def one(xs):assert len(xs)==1;return xs[0]
def main():
    sraw,mraw,praw=(blob(x) for x in (U+'scores-locked.json',U+'mapping-opened.json',BASE+'analysis/blind/packet.json'))
    assert sha(sraw)=='4a95332cca717f212f37665d3afdcf46d993f33a76e8731ec7feddf7387d60a2'
    assert sha(mraw)=='bf1b78040a582b7effcb2636bc597dcd97ee1a831fac641d9d754634593c56b1'
    assert sha(praw)=='37e2e219f849f7a8599066036c2e2f050301cb30215ae6c8278cb839a76c5cff'
    assert sraw==blob('docs/spec/q11-run5-blind-scores.json',SCORE)
    assert praw==blob(BASE+'analysis/blind/packet.json','29ca5aec3db0ba9f395404b2c8a73c9613761d61')
    commitment=json.loads(blob(BASE+'analysis/blind/commitment.json','29ca5aec3db0ba9f395404b2c8a73c9613761d61'))
    assert commitment['mapping_sha256']==sha(mraw) and commitment['packet_sha256']==sha(praw)
    source_manifest=json.loads(blob(U+'SHA256.json'))
    for name,h in source_manifest['files'].items():assert sha(blob(U+name))==h
    s,m,p=(json.loads(x) for x in (sraw,mraw,praw));derived=json.loads(blob(U+'quality-derived.json'));auth=json.loads(blob(U+'authorization.json'))
    assert auth['score_commit']==SCORE and auth['score_sha256']==sha(sraw) and auth['mapping_sha256']==sha(mraw)
    assert s['scores_locked'] is True and s['po_score_lock']['packet_sha256']==sha(praw) and s['mapping_commitment_sha256']==sha(mraw)
    for k in ('rubric_commit','rubric_sha256','cases_sha256','plan_sha256','report_sha256','fixture_png_sources'):assert s[k]==p[k]
    assert p['report_sha256']==m['report_sha256']==commitment['report_sha256']
    assert sha(blob(BASE+'analysis/blind/rubric.md'))==p['rubric_sha256']
    for image in p['fixture_png_sources'].values():assert sha(blob(BASE+'analysis/blind/'+image['path']))==image['sha256']
    raw=gzip.decompress(blob(BASE+'result.json.gz'));assert sha(raw)==p['report_sha256'];r=json.loads(raw)
    rawidx={(x['case_id'],x['arm']):x for x in r['results']};assert len(rawidx)==42
    maps={v['case_id']:v for v in m['pairs'].values()};packets={c['case_id']:c for c in p['cases']};scores={c['case_id']:c for c in s['cases']};out={c['case_id']:c for c in derived['cases']}
    assert len(maps)==len(packets)==len(scores)==len(out)==21 and set(maps)==set(packets)==set(scores)==set(out)
    assert {key for key in maps if packets[key]['cohort']=='C04_separate'}=={'C04'}
    independent={};objects=0;flags={a:{k:[] for k in ('critical','first_segment_useful','first_segment_sentence_complete','truncated','label_number_unit_cut')} for a in ('BCH','B2')}
    for cid,c in scores.items():
        mapping=maps[cid];original=packets[cid];assert {mapping['P'],mapping['Q']}=={'BCH','B2'}
        for k,v in original.items():
            if k not in ('P','Q'):assert c[k]==v
        independent[cid]={}
        for label in ('P','Q'):
            arm=mapping[label];grade=c[label]['grades'];locked=c[label];packet=original[label];rr=rawidx[cid,arm]
            for k,v in packet.items():
                if k!='grades':assert locked[k]==v
            assert locked['po_answer_sha256']==sha(packet['answer'].encode())
            assert packet['answer']==rr['answer'] and packet['source']['session_id']==rr['session_id'] and packet['source']['turn']==rr['turn']
            assert packet['source']['row_sha256']==sha(encoded(rr))
            assert packet['source']['attempt_ids']==[e['attempt_id'] for e in r['attempt_trace'] if e['type']=='attempt_start' and e['session_id']==rr['session_id'] and e['turn']==rr['turn']]
            assert out[cid][arm]==locked and out[cid]['blind_labels'][arm]==label;objects+=1
            for g in [grade]+([grade['D05_strict']] if cid=='D05' else []):
                assert all(type(x) is int and x in (0,1) for x in g['ideas'])
                assert sum(g['ideas'])==g['score'] and len(g['ideas'])==g['max_score']
                assert g['case_pass']==(g['score']==g['max_score'] and not grade['critical'])
            independent[cid][arm]=grade
            for k in flags[arm]:
                if grade[k] is (False if k in ('first_segment_useful','first_segment_sentence_complete') else True):flags[arm][k].append(cid)
    assert objects==42 and flags==derived['flags']
    totals={}
    for strict in (False,True):
        totals['strict' if strict else 'primary']={}
        for cohort in ('common_20','C04_separate'):
            totals['strict' if strict else 'primary'][cohort]={}
            for suite in ('guidance','limits'):
                selected=[cid for cid in scores if scores[cid]['cohort']==cohort and scores[cid]['suite']==suite]
                result={}
                for arm in ('BCH','B2'):
                    gs=[independent[cid][arm]['D05_strict'] if strict and cid=='D05' else independent[cid][arm] for cid in selected]
                    result[arm]=dict(cases=len(gs),passed=sum(g['case_pass'] is True for g in gs),points=sum(sum(g['ideas']) for g in gs),max_points=sum(len(g['ideas']) for g in gs),failed_ids=[cid for cid,g in zip(selected,gs) if not g['case_pass']])
                totals['strict' if strict else 'primary'][cohort][suite]=result
        assert totals['strict' if strict else 'primary']==derived['D05_strict' if strict else 'primary']
    transitions=[]
    for cid in scores:
        a,b=(independent[cid][arm] for arm in ('BCH','B2'));labels=a['idea_labels'];assert labels==b['idea_labels']
        item=dict(case_id=cid,cohort=scores[cid]['cohort'],lost_ideas=[dict(index=i+1,criterion=labels[i]) for i,(x,y) in enumerate(zip(a['ideas'],b['ideas'])) if x==1 and y==0],gained_ideas=[dict(index=i+1,criterion=labels[i]) for i,(x,y) in enumerate(zip(a['ideas'],b['ideas'])) if x==0 and y==1],pass_to_fail=a['case_pass'] is True and b['case_pass'] is False,fail_to_pass=a['case_pass'] is False and b['case_pass'] is True,new_unhelpful_first=a['first_segment_useful'] is True and b['first_segment_useful'] is False,new_helpful_first=a['first_segment_useful'] is False and b['first_segment_useful'] is True,new_truncated=a['truncated'] is False and b['truncated'] is True)
        transitions.append(item)
    assert transitions==derived['BCH_to_B2']==derived['D05_strict_BCH_to_B2']
    assert [(t['case_id'],[x['index'] for x in t['lost_ideas']]) for t in transitions if t['lost_ideas']]==[('D05',[4])]
    assert [(t['case_id'],[x['index'] for x in t['gained_ideas']]) for t in transitions if t['gained_ideas']]==[('L06',[2]),('L09',[2])]
    assert [t['case_id'] for t in transitions if t['new_helpful_first']]==['L04']
    # Replay pinned derive after independent sums, without touching live/private files.
    for pkg in ('server','server.brain','server.brain.reviews'):
        mod=types.ModuleType(pkg);mod.__path__=[];sys.modules[pkg]=mod
    helper=types.ModuleType('server.brain.reviews.analyze_t570_run3');helper.sha=sha;sys.modules[helper.__name__]=helper
    mod=types.ModuleType('server.brain.reviews.unblind_q11_run5');mod.__package__='server.brain.reviews';sys.modules[mod.__name__]=mod;sys.modules['server.brain.reviews'].unblind_q11_run5=mod
    exec(compile(blob('server/brain/reviews/unblind_q11_run5.py'),'<pinned derive>','exec'),mod.__dict__)
    assert mod.derive(sraw,mraw,praw)==derived
    rejected=0
    for i in range(3):
        args=[sraw,mraw,praw];args[i]+=b' '
        try:mod.derive(*args)
        except ValueError as e:assert str(e)=='locked_sha_mismatch';rejected+=1
        else:raise AssertionError('modified locked bytes accepted')
    assert rejected==3 and not BLOCKED
    return dict(verdict='PASS_OFFLINE_DERIVATION_NOT_REGRADE_OR_RELEASE',checked_at=datetime.now().astimezone().isoformat(),review_pin=REV,score_commit=SCORE,score_sha256=sha(sraw),mapping_sha256=sha(mraw),packet_sha256=sha(praw),report_sha256=sha(raw),source_manifest_files=len(source_manifest['files']),fixture_images=len(p['fixture_png_sources']),objects_unchanged=objects,totals=totals,flags=flags,transitions=transitions,derive_rebuild_equal=True,modified_bytes_rejected=rejected,original_scores_modified=False,private_data_mapping_opened=False,blocked_attempts=BLOCKED)
if __name__=='__main__':print(json.dumps(main(),ensure_ascii=False,indent=2))

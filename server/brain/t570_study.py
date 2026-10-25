"""Manifest đóng L-63; không nhận tùy ý danh sách condition/cap từ CLI.

Không I/O ngoài đọc spec fixture đã ghim. Thiếu study giữ phép thử A/B cũ.
"""
from copy import deepcopy
import itertools
import json
from pathlib import Path
import random


def limits(study=None):
    if study is None:return 2000,1000,('A','B')
    if study=='q7':return 932,468,('A','B')
    if study=='q8':return 3000,1000,('B','BC','BCH')
    if study=='q11':return 2500,1250,('BCH','B2')
    raise ValueError('study_invalid')


def definition(study):
    _,_,names=limits(study)
    if study is None:raise ValueError('study_required')
    if study=='q11':
        from .t581_candidate import PO_COMMIT,B2_HASHES
        return dict(schema=1,id=study,conditions={
            'BCH':dict(prompt='B',cache_system_prompt=True,stt_hint_ms=250,max_output_tokens=240),
            'B2':dict(prompt='B2',cache_system_prompt=True,stt_hint_ms=250,max_output_tokens=320)},
            shared_lock=False,order_seed=58111,payload_count=50,po_commit=PO_COMMIT,
            b2_text_sha256=dict(B2_HASHES),common_case_count=20,separate_case='C04')
    return dict(schema=1,id=study,conditions={n:dict(
        prompt='A' if n=='A' else 'B',cache_system_prompt=n in ('BC','BCH'),
        stt_hint_ms=250 if n=='BCH' else 0) for n in names},
        shared_lock=False,order_seed=6308 if study=='q8' else None,
        payload_count=4 if study=='q7' else 72)


def layout(study):
    spec=json.loads((Path(__file__).parent/'t5.70-plan.json').read_text())
    pairs=deepcopy(spec['pairs'])
    if study=='q7':
        p=next(p for p in pairs if p['case_id']=='L02')
        p['order']=['B','A']
        return [p],[]
    if study=='q11':
        selected=[p for p in pairs if p['mode']=='key']
        selected.append(dict(next(p for p in pairs if p['case_id']=='C04'),mode='key'))
        orders=[['BCH','B2'] if n%2==0 else ['B2','BCH'] for n in range(21)]
        random.Random(58111).shuffle(orders)
        for n,(p,order) in enumerate(zip(selected,orders)):
            p.update(pair=n,order=order,comparison='extra_C04' if p['case_id']=='C04' else 'common_Q8_20')
        w=next(p for p in pairs if p['case_id']=='D02')
        return selected,[{**deepcopy(w),'pair':-1-i,'mode':'key','prelude':False,
            'arm':arm,'scored':False} for i,arm in enumerate(('BCH','B2'))]
    if study!='q8':raise ValueError('study_invalid')
    pairs=[p for p in pairs if p['mode']=='key']
    orders=list(itertools.permutations(('B','BC','BCH')))
    balanced=[list(orders[i%6]) for i in range(20)]
    random.Random(6308).shuffle(balanced)
    for p,order in zip(pairs,balanced):p['order']=order
    w=next(p for p in spec['pairs'] if p['case_id']=='D02')
    return pairs,[{**deepcopy(w),'pair':-1-i,'mode':'key','prelude':False,
                   'arm':arm,'scored':False} for i,arm in enumerate(('B','BC','BCH'))]


def same(a,b):
    # So đúng kiểu bool/int; không chuẩn hoá dễ dãi manifest đã ghim SHA.
    return json.dumps(a,sort_keys=True,separators=(',',':'))==json.dumps(b,sort_keys=True,separators=(',',':'))


def validate_study(plan):
    if 'study' not in plan:
        if 'warmups' in plan:raise ValueError('study_missing')
        return None
    doc=plan['study']
    if not isinstance(doc,dict):raise ValueError('study_invalid')
    name=doc.get('id')
    expected=definition(name)
    pairs,ws=layout(name)
    if (not same(doc,expected) or not same(plan.get('pairs'),pairs) or
            plan.get('warmup') is not None or not same(plan.get('warmups'),ws)):
        raise ValueError('study_manifest_changed')
    run,arm,_=limits(name)
    if not same([plan.get('max_run_vnd'),plan.get('max_arm_vnd')],[run,arm]):
        raise ValueError('study_cap_changed')
    return name


def conditions(plan):
    name=validate_study(plan)
    return definition(name)['conditions'] if name else {
        a:dict(prompt=a,cache_system_prompt=False,stt_hint_ms=0) for a in ('A','B')}


def warmups(plan):
    if 'study' in plan:return plan['warmups']
    return [plan['warmup']] if plan.get('warmup') is not None else []


def apply_study(plan,catalogs,name,*,root=None):
    plan.update(study=definition(name),warmup=None)
    plan['pairs'],plan['warmups']=layout(name)
    plan['max_run_vnd'],plan['max_arm_vnd'],_=limits(name)
    settings=conditions(plan)
    if name=='q11':
        from .t581_candidate import candidate_catalogs
        from .t570_plan import digest
        if root is None:raise ValueError('q11_root_required')
        selected=candidate_catalogs(root)
        plan['catalogs']={n:{k:digest(p.system_prompt.encode()) for k,p in cat.profiles.items()} for n,cat in selected.items()}
    else:
        selected={n:catalogs[s['prompt']] for n,s in settings.items()}
        plan['catalogs']={n:deepcopy(plan['catalogs'][s['prompt']]) for n,s in settings.items()}
    return selected


def catalogs_for_plan(root,spec,plan):
    from .t570_plan import catalogs
    if validate_study(plan)=='q11':
        from .t581_candidate import candidate_catalogs
        return candidate_catalogs(root)
    base=catalogs(root,spec)
    return {n:base[s['prompt']] for n,s in conditions(plan).items()}

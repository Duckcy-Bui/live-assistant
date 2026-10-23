"""T5.81: đọc hội thoại0600, lập phiếu và áp kết quả chấm nghĩa của người duyệt. Không mạng."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import re
import stat

ROOT=Path(__file__).resolve().parents[1]
PROJECT=ROOT.parents[1] if ROOT.parent.name=='.worktrees' else ROOT
ID_PATTERN=r'[A-Za-z0-9_-]{1,64}'
AUXILIARY_IDS=('cursor_y','cursor_x_return','think_ky','think_ki','cancel')
REASONS={'missing_fact','wrong_number','wrong_label','unsupported_claim','wrong_guidance',
         'truncated','stt_error','setup_changed','no_evidence','other'}

def sha(data):return hashlib.sha256(data).hexdigest()

def private_read(path):
    """Không tự chmod, không symlink/FIFO/hardlink hoặc đọc ngoài project."""
    path=Path(path).absolute()
    if not path.resolve().is_relative_to(PROJECT.resolve()):raise ValueError('input_outside_project')
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    try:
        s=os.fstat(fd)
        if not stat.S_ISREG(s.st_mode) or stat.S_IMODE(s.st_mode)!=0o600 or s.st_uid!=os.getuid() or s.st_nlink!=1:
            raise ValueError('input_requires_owned_regular_0600')
        if s.st_size>2*1024*1024:raise ValueError('input_too_large')
        with os.fdopen(fd,'rb',closefd=False) as file:raw=file.read(2*1024*1024+1)
        if len(raw)>2*1024*1024:raise ValueError('input_too_large')
        return raw
    finally:os.close(fd)

def load_json(raw):
    def pairs(xs):
        out={}
        for k,v in xs:
            if k in out:raise ValueError('duplicate_json_key')
            out[k]=v
        return out
    def constant(_):raise ValueError('nonfinite_json')
    try:return json.loads(raw,object_pairs_hook=pairs,parse_constant=constant)
    except (ValueError,UnicodeError,RecursionError):raise ValueError('invalid_json') from None

def marker(value):
    if value is None:return None
    if not isinstance(value,dict) or any(not isinstance(value.get(k),str) or
            re.fullmatch(ID_PATTERN,value[k]) is None for k in ('run_id','card_attempt_id','marker_id')):
        raise ValueError('invalid_marker')
    kind=value.get('kind','card');card=value.get('card_id');aux=value.get('auxiliary_id')
    if kind=='card':
        if not isinstance(card,str) or re.fullmatch(ID_PATTERN,card) is None or aux is not None:raise ValueError('invalid_card_marker')
    elif kind=='auxiliary':
        if card is not None or aux not in AUXILIARY_IDS:raise ValueError('invalid_auxiliary_marker')
    else:raise ValueError('invalid_marker_kind')
    return dict(run_id=value['run_id'],kind=kind,card_id=card,auxiliary_id=aux,
                card_attempt_id=value['card_attempt_id'],marker_id=value['marker_id'])

def references():
    cards=list(csv.DictReader((ROOT/'tests/fixtures/g2/owner-turns.csv').open()))
    cases=load_json((ROOT/'tests/fixtures/g2/cases.json').read_bytes())
    all_cases=cases.get('guidance',[])+cases.get('observation_limits',[])
    out={}
    for card in cards:
        related=[c for c in all_cases if c.get('image')==card['image']]
        out[card['id']]=dict(expected=card['expected'],setup=card['setup'],image=card['image'],
            previous_image=card['previous_image'] or None,real_cursor_required=card['real_cursor_required']=='True',
            related_cases=[dict(id=c['id'],expected=c['expected'],must_include=c.get('must_include',[]),
                                critical_errors=c.get('critical_errors',[])) for c in related])
    return out

def parse_conversation(raw):
    try:text=raw.decode('utf-8-sig')
    except UnicodeError:raise ValueError('invalid_encoding') from None
    if text.lstrip().startswith(('{','[')):
        doc=load_json(raw)
        if not isinstance(doc,dict) or type(doc.get('schema_version')) is not int or doc['schema_version']!=1 or not isinstance(doc.get('messages'),list):
            raise ValueError('invalid_conversation_schema')
        grouped={}
        for index,m in enumerate(doc['messages'],1):
            if not isinstance(m,dict) or m.get('role') not in ('user','assistant') or not isinstance(m.get('text'),str):
                raise ValueError('invalid_message')
            sid,turn=m.get('session_id'),m.get('turn')
            if not isinstance(sid,str) or not sid or type(turn) is not int or turn<=0:raise ValueError('invalid_message_identity')
            row=grouped.setdefault((sid,turn),dict(session_id=sid,turn=turn,acceptance=None,question=None,answer=None,
                source_messages=[],issues=[],warnings=[],_markers=[]))
            slot='question' if m['role']=='user' else 'answer'
            if row[slot] is not None:row['issues'].append('duplicate_role')
            else:row[slot]=m['text']
            row['source_messages'].append(index);row['_markers'].append(marker(m.get('acceptance')))
        rows=list(grouped.values())
        for row in rows:
            marks=row.pop('_markers');row['acceptance']=marks[0]
            if any(m!=marks[0] for m in marks):row['issues'].append('conflicting_message_markers')
        return rows,'json'
    # Chữ chép thuần không có metadata: chỉ tách vai, không suy mã thẻ/thứ tự.
    roles=[];active=None
    for n,line in enumerate(text.splitlines(),1):
        match=re.fullmatch(r'(Bạn|Người dùng|Trợ lý)(?::[ \t]*(.*))?',line)
        if match:
            if active:roles.append(active)
            active=dict(role='assistant' if match[1]=='Trợ lý' else 'user',body=[match[2] or ''],start=n,end=n)
        elif active:active['body'].append(line);active['end']=n
    if active:roles.append(active)
    rows=[];current=None
    for item in roles:
        if item['role']=='user' or current is None or current['answer'] is not None:
            current=dict(session_id=None,turn=None,acceptance=None,question=None,answer=None,source_messages=[],
                         issues=[],warnings=['plain_role_boundaries_require_human_confirmation'])
            rows.append(current)
        slot='question' if item['role']=='user' else 'answer'
        current[slot]='\n'.join(item['body']).strip();current['source_messages'].append([item['start'],item['end']])
    if not rows:rows=[dict(session_id=None,turn=None,acceptance=None,question=None,answer=None,
                          source_messages=[],issues=['plain_without_role_markers'],warnings=[])]
    return rows,'plain'

def log_markers(raw,sid):
    found={};bad=[]
    for n,line in enumerate(raw.splitlines(keepends=True),1):
        try:
            e=load_json(line)
            if not line.endswith(b'\n') or not isinstance(e,dict) or type(e.get('v')) is not int or e['v']!=1:raise ValueError()
            if e.get('session_id')!=sid:continue
            turn=e.get('turn')
            if e.get('type')=='cost' and turn is None:continue
            if e.get('type') not in ('cost','assistant_done') or type(turn) is not int or turn<=0:raise ValueError()
            value=marker(e.get('acceptance'))
            row=found.setdefault(turn,dict(acceptance=value,conflict=False))
            if row['acceptance']!=value:row['conflict']=True
        except (ValueError,TypeError):bad.append(n)
    return found,bad

def bind_manual(rows,mapping,digest,sid):
    if not isinstance(mapping,dict) or mapping.get('source_sha256')!=digest or not isinstance(mapping.get('bindings'),list):
        raise ValueError('mapping_not_pinned')
    seen=set()
    for b in mapping['bindings']:
        if not isinstance(b,dict) or b.get('confirmed') is not True or type(b.get('exchange')) is not int or not 1<=b['exchange']<=len(rows):raise ValueError('invalid_binding')
        i=b['exchange']-1
        if i in seen or b.get('session_id')!=sid or type(b.get('turn')) is not int or b['turn']<=0:raise ValueError('invalid_binding')
        seen.add(i);row=rows[i];m=marker(b.get('acceptance'))
        if m is None:raise ValueError('invalid_binding')
        if row['session_id'] not in (None,sid) or row['turn'] not in (None,b['turn']) or row['acceptance'] not in (None,m):
            raise ValueError('binding_conflicts_with_source')
        row.update(session_id=sid,turn=b['turn'],acceptance=m,manual_binding=True)

def assess(raw,session_id,run_id,*,turn_raw=None,mapping=None,review=None):
    refs=references();digest=sha(raw);source,fmt=parse_conversation(raw)
    reference_sha={p.name:sha(p.read_bytes()) for p in (ROOT/'tests/fixtures/g2/owner-turns.csv',ROOT/'tests/fixtures/g2/cases.json')}
    if mapping is not None:bind_manual(source,mapping,digest,session_id)
    logs,bad=log_markers(turn_raw,session_id) if turn_raw is not None else ({},[])
    records=[];filtered=0
    for n,row in enumerate(source,1):
        if row['session_id'] not in (None,session_id):filtered+=1;continue
        m=row['acceptance'];issues=list(row['issues']);binding='unverified'
        if m is None:issues.append('UNMARKED')
        elif m['run_id']!=run_id:filtered+=1;continue
        elif m['kind']=='card' and m['card_id'] not in refs:issues.append('unknown_card')
        if m is not None:
            logged=logs.get(row['turn'])
            if logged and logged['conflict']:issues.append('log_marker_conflict')
            elif logged and logged['acceptance']==m:binding='turn_log'
            elif logged and logged['acceptance'] is not None:issues.append('marker_does_not_match_log')
            elif row.get('manual_binding'):binding='manual_confirmed'
            else:issues.append('marker_not_verified')
        if not row['question']:issues.append('missing_question')
        if not row['answer']:issues.append('missing_answer')
        if bad:issues.append('invalid_turn_log')
        answer_sha=sha(row['answer'].encode()) if row['answer'] is not None else None
        identity=dict(exchange=n,session_id=row['session_id'],turn=row['turn'],acceptance=m,answer_sha256=answer_sha)
        rid=sha(json.dumps(identity,sort_keys=True).encode())[:24]
        records.append(dict(record_id=rid,**identity,question_sha256=sha(row['question'].encode()) if row['question'] is not None else None,
            source_messages=row['source_messages'],mapping_source=binding,issues=sorted(set(issues)),warnings=row['warnings'],
            status='UNMARKED' if m is None else 'AUXILIARY_UNASSESSED' if m['kind']=='auxiliary' else 'NEEDS_REVIEW',reason_codes=[],
            reference=refs.get(m['card_id']) if m and m['kind']=='card' else None))
    counts={};turns={};attempts={}
    for r in records:
        if r['session_id'] is not None and r['turn'] is not None:
            turns.setdefault((r['session_id'],r['turn']),[]).append(r)
        if r['acceptance'] is not None:
            m=r['acceptance'];key=m['marker_id']
            counts.setdefault(key,[]).append(r)
            attempts.setdefault((m['run_id'],m['card_attempt_id']),[]).append(r)
    for grouped,code in ((counts,'marker_reused_across_records'),(turns,'duplicate_turn_identity'),
                         (attempts,'attempt_reused_across_records')):
        for same in grouped.values():
            if len(same)>1:
                for r in same:r['issues'].append(code)
    decisions={};selected={}
    if review is not None:
        if not isinstance(review,dict) or review.get('source_sha256')!=digest or review.get('reference_sha256')!=reference_sha or not isinstance(review.get('reviewer'),str) or not review['reviewer'].strip() or not isinstance(review.get('decisions'),list):
            raise ValueError('review_not_pinned')
        by_id={r['record_id']:r for r in records}
        selected=review.get('selected',{})
        if not isinstance(selected,dict):raise ValueError('invalid_selection')
        for card,rid in selected.items():
            if card not in refs or rid not in by_id or not by_id[rid]['acceptance'] or by_id[rid]['acceptance']['card_id']!=card:
                raise ValueError('invalid_selection')
        for d in review['decisions']:
            if not isinstance(d,dict) or d.get('record_id') not in by_id or d['record_id'] in decisions:raise ValueError('invalid_review_record')
            r=by_id[d['record_id']]
            if d.get('answer_sha256')!=r['answer_sha256'] or d.get('meaning') not in ('pass','fail','unassessed'):
                raise ValueError('review_answer_changed')
            codes=d.get('reason_codes',[])
            if not isinstance(codes,list) or any(not isinstance(c,str) or c not in REASONS for c in codes):raise ValueError('invalid_reason_code')
            if d['meaning']=='pass' and (codes or d.get('critical_error') is True):raise ValueError('contradictory_review')
            decisions[r['record_id']]=d;r['reason_codes']=codes
            if r['acceptance'] and r['acceptance']['kind']=='auxiliary':continue
            if r['issues']:continue
            if d.get('identity_confirmed') is not True:continue
            if d.get('setup_valid') is False:r['status']='INVALID_SETUP';continue
            if d.get('setup_valid') is not True:continue
            if d.get('answer_complete') is not True:continue
            if d['meaning']=='pass' and d.get('critical_error') is False:r['status']='PASS'
            elif d['meaning']=='fail' and codes:r['status']='FAIL'
    cards=[]
    for card,reference in refs.items():
        candidates=[r for r in records if r['acceptance'] and r['acceptance']['kind']=='card' and r['acceptance']['card_id']==card]
        picked=next((r for r in candidates if r['record_id']==selected.get(card)),None)
        if len(candidates)==1:picked=candidates[0]
        status=picked['status'] if picked else 'AMBIGUOUS' if candidates else 'UNRUN'
        cards.append(dict(card_id=card,status=status,selected_record_id=picked['record_id'] if picked else None,
                          record_ids=[r['record_id'] for r in candidates],reference=reference))
    template=dict(source_sha256=digest,reference_sha256=reference_sha,reviewer='',selected={},decisions=[dict(record_id=r['record_id'],answer_sha256=r['answer_sha256'],
        identity_confirmed=False,setup_valid=None,answer_complete=None,meaning='unassessed',critical_error=None,reason_codes=[])
        for r in records if not r['acceptance'] or r['acceptance']['kind']=='card'])
    return dict(schema_version=1,acceptance='unassessed',source_sha256=digest,source_format=fmt,
        turn_log_sha256=sha(turn_raw) if turn_raw is not None else None,session_id=session_id,run_id=run_id,
        filtered_exchanges=filtered,turn_log_bad_lines=bad,records=records,cards=cards,review_template=template,
        summary={s:sum(c['status']==s for c in cards) for s in ('PASS','FAIL','NEEDS_REVIEW','UNMARKED','INVALID_SETUP','AMBIGUOUS','UNRUN')},
        unmarked_exchanges=sum(r['acceptance'] is None for r in records),keyword_auto_pass=False,
        auxiliary_summary={aux:sum(r['acceptance'] is not None and r['acceptance']['kind']=='auxiliary' and
                                  r['acceptance']['auxiliary_id']==aux for r in records) for aux in AUXILIARY_IDS},
        reference_sha256=reference_sha,
        limitations=['Chấm nghĩa do người duyệt; keyword không tự PASS/FAIL.',
          'Rubric từng owner-turns, cases cùng ảnh chỉ liên quan, không thay đáp án thẻ.',
          'UNRUN nghĩa là chưa ghép được bằng chứng, không tự khẳng định chưa hỏi.',
          'Lượt phụ giữ riêng, không tự chấm bằng rubric 30 thẻ hoặc cộng đủ mẫu.',
          'Nhiều lần hỏi cùng thẻ cần người duyệt chọn record, giữ nguyên mọi lần khác.'])

def private_write(path,value):
    path=Path(path).absolute()
    if not path.parent.resolve().is_relative_to(PROJECT.resolve()):raise ValueError('output_outside_project')
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,'w') as file:json.dump(value,file,ensure_ascii=False,indent=2,allow_nan=False);file.write('\n')

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--conversation',type=Path,required=True);p.add_argument('--session-id',required=True)
    p.add_argument('--run-id',required=True);p.add_argument('--turn-log',type=Path)
    p.add_argument('--mapping',type=Path);p.add_argument('--review',type=Path);p.add_argument('--out',type=Path,required=True)
    args=p.parse_args()
    try:
        if any(re.fullmatch(ID_PATTERN,x) is None for x in (args.session_id,args.run_id)):raise ValueError('invalid_scope')
        raw=private_read(args.conversation)
        mapping_raw=private_read(args.mapping) if args.mapping else None
        review_raw=private_read(args.review) if args.review else None
        result=assess(raw,args.session_id,args.run_id,turn_raw=private_read(args.turn_log) if args.turn_log else None,
            mapping=load_json(mapping_raw) if mapping_raw is not None else None,
            review=load_json(review_raw) if review_raw is not None else None)
        result['mapping_sha256']=sha(mapping_raw) if mapping_raw is not None else None
        result['review_sha256']=sha(review_raw) if review_raw is not None else None
        private_write(args.out,result)
    except (ValueError,OSError,TypeError,KeyError):p.error('Không đọc/chấm được: kiểm schema, quyền0600, phạm vi và hash. Không in nội dung nguồn.')
    print(json.dumps(dict(source_sha256=result['source_sha256'],summary=result['summary'],acceptance='unassessed'),ensure_ascii=False))

if __name__=='__main__':main()

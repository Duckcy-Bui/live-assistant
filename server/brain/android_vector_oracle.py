"""Oracle OFFLINE Android: mở rộng hour gate đã chốt, không sửa RuntimeFactory PC."""
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from zoneinfo import ZoneInfo

from .ledger import BudgetLedger, TurnBudgetGate, money
from .costs import estimate
from .profiles import load_profiles
from .providers import Usage, request_body, ProviderError
from .usage_estimation import reserve_request


def decimal_text(value):
    return format(Decimal(str(value)).normalize(),'f')


class VectorClock:
    def __init__(self):
        self.wall_s=int(datetime(2026,10,23,23,59,tzinfo=ZoneInfo('Asia/Bangkok')).timestamp())
        self.mono_s=100000
    def wall(self):return self.wall_s
    def mono(self):return self.mono_s
    def day(self):return datetime.fromtimestamp(self.wall_s,ZoneInfo('Asia/Bangkok')).date().isoformat()


class AndroidOracleLedger(BudgetLedger):
    """Lead22:55: hour luôn bật, kể cả hai policy off; chỉ dùng để xuất vector."""
    def _admit_general(self,conn,amount,day):
        if not super()._admit_general(conn,amount,day):return False
        held=sum((Decimal(g['llm_hold'])+Decimal(g['tts_hold'])
                  for g in self._holds(conn)+self._memory_holds(conn)),Decimal(0))
        return self._rolling_amount(conn,3600)+held+amount<=Decimal(7000)


def ledger_state(ledger):
    with ledger._connect() as conn:
        rows=conn.execute('SELECT id,day,reserved,amount,status,bucket FROM requests ORDER BY id').fetchall()
        hour=ledger._rolling_amount(conn,3600)
    requests=[dict(request_id=r[0],day=r[1],reserved_vnd=decimal_text(r[2]),vnd=decimal_text(r[3]),
                   status=r[4],bucket=r[5]) for r in rows]
    return dict(day=ledger.day(),day_vnd=decimal_text(sum((money(r[3]) for r in rows if r[1]==ledger.day()),Decimal(0))),
                hour_vnd=decimal_text(hour),requests=requests)


async def ledger_vector(case, tmp):
    clock=VectorClock()
    ledger=AndroidOracleLedger(tmp/'ledger.sqlite3',5000,clock=clock,day=clock.day)
    gate=TurnBudgetGate(ledger,'fixture-sid:1:utt-1',40,speculative=case.get('speculative',False))
    events=[]
    for step in case['steps']:
        op=step['op']
        try:
            if op=='reserve':value=await gate.reserve(step['id'],step['vnd'])
            elif op=='hedge':value=await gate.reserve_hedge(step['id'],step['vnd'])
            elif op=='promote':gate.promote();value=True
            elif op=='settle':gate.settle(step['id'],step['vnd'],step['status']);value=True
            elif op=='unknown':gate.mark_unknown(step['id']);value=True
            elif op=='advance':clock.wall_s+=step['seconds'];clock.mono_s+=step['seconds'];value=True
            elif op=='rewind_wall':clock.wall_s-=step['seconds'];value=True
            elif op=='reboot':
                clock.mono_s=0
                ledger=AndroidOracleLedger(ledger.path,5000,clock=clock,day=clock.day)
                gate=TurnBudgetGate(ledger,gate.bucket,40,speculative=gate.speculative);value=True
            else:raise ValueError('vector_operation')
            events.append({'op':op,'result':value,'state':ledger_state(ledger)})
        except (ValueError,ArithmeticError):
            events.append({'op':op,'error':'invalid_operation','state':ledger_state(ledger)})
    return {'events':events,'final':ledger_state(ledger)}


def reconcile(case):
    """Tính delta giữ unknown; clean là cổng riêng, không dùng within10 thay drain."""
    before,after=case['before'],case['after']
    if (before['day']!=after['day'] or before['key_ref']!=after['key_ref'] or
            money(before['credit_to_vnd'])!=money(after['credit_to_vnd'])):
        return {'error':'scope_changed'}
    delta=money(after['total_vnd'])-money(before['total_vnd'])
    if delta<0:return {'error':'usage_decreased'}
    rows=case['requests']
    if len({r['id'] for r in rows})!=len(rows):return {'error':'duplicate_request'}
    if any(r['status'] not in {'reserved','estimated','final','unknown'} for r in rows):
        return {'error':'invalid_status'}
    total=sum((money(r['vnd']) for r in rows),Decimal(0))
    unresolved=sum((money(r['vnd']) for r in rows if r['status'] in {'reserved','unknown'}),Decimal(0))
    pending=case.get('pending_ids',[])
    clean=not pending and all(r['status']!='reserved' for r in rows)
    difference=total-delta
    return {'ledger_vnd':decimal_text(total),'shop_delta_vnd':decimal_text(delta),
            'difference_vnd':decimal_text(difference),'unknown_or_reserved_vnd':decimal_text(unresolved),
            'within10':abs(difference)<=delta*Decimal('.1') if delta else total==0,
            'drain_clean':clean,'ready_for_review':clean,
            'unknown_ids':[r['id'] for r in rows if r['status']=='unknown']}


def before_android_go(case):
    """Tính số hỗ trợ lead, không cấp GO hoặc thay slot/quyền chạy."""
    a,b=case['day_start'],case['before_go']
    try:
        rate_a,rate_b=money(a['credit_to_vnd']),money(b['credit_to_vnd'])
    except (KeyError,TypeError,ValueError,ArithmeticError):
        return {'error':'scope_changed'}
    if (a['day']!=b['day'] or a['key_ref']!=b['key_ref'] or
            rate_a<=0 or rate_b<=0 or rate_a!=rate_b):return {'error':'scope_changed'}
    spent=money(b['total_vnd'])-money(a['total_vnd'])
    if spent<0:return {'error':'usage_decreased'}
    run=money(case['run_cap_vnd']);local=money(case['android_day_vnd'])
    return {'team_day_vnd':decimal_text(spent),
            'headroom_ok':run>0 and spent+run<=20000 and local+run<=5000,
            'grants_go':False}


def prompt_vector(case,root):
    profile=load_profiles(root/'profiles').get(case.get('profile','chung'))
    system=profile.system_prompt
    image=bytes.fromhex(case['image_hex']) if case.get('image_hex') else None
    model=case.get('model','claude-haiku-5-5')
    body=request_body('anthropic',model,case['text'],system=system,
        image=image,max_tokens=240,model_requests={'claude-haiku-5-5':{'thinking':{'type':'disabled'}}},
        system_cache_prefix=profile.system_prompt if case.get('cache') else None)
    body['messages']=case.get('history',[])+body['messages']
    return {'body':body,'stt_initial_prompt':profile.initial_prompt,'system_utf8_bytes':len(system.encode('utf-8'))}


def price_vector(case):
    rate={k:(Decimal(str(v)) if k!='quotaType' and v is not None else v)
          for k,v in case['rate'].items()}
    if case.get('operation')=='reserve':
        value=reserve_request(rate,case['text'],case['system'],None,case.get('history',[]),240)
        return {'reserved_vnd':decimal_text(value)}
    result=estimate(Usage(**case['usage']),rate)
    return None if result is None else {**result,'vnd':decimal_text(result['vnd']),'credit_usd':decimal_text(result['credit_usd'])}


async def evaluate(case,root,tmp):
    family=case['family']
    try:
        if family=='ledger':return await ledger_vector(case,tmp)
        if family=='prompt':return prompt_vector(case,root)
        if family=='price':return price_vector(case)
        if family=='reconcile':return reconcile(case)
        if family=='before_go':return before_android_go(case)
        raise ValueError('unknown_family')
    except (ValueError,ArithmeticError,ProviderError):return {'error':'invalid_input'}

"""T4.96: đối soát H từ commit QA cố định, chỉ đọc git; không API/SQLite."""
import argparse
from collections import defaultdict
from decimal import Decimal
import hashlib
import json
import subprocess

from .costs import estimate
from .providers import Usage

H45 = 'claude-haiku-4-5-20251001'
H55 = 'claude-haiku-5-5'
D = lambda value: Decimal(str(value))


def reconcile(attempts, final_diff, old_rate, new_rate, pricing_version, exchange=3250):
    seen=set(); before=defaultdict(Decimal); after=defaultdict(Decimal); counts=defaultdict(int); changed=[]; unsent=[]
    for event in attempts:
        rid=event['attempt_id'];model=event['model'];cost=event['cost']
        if rid in seen:raise ValueError('duplicate_attempt_id')
        seen.add(rid)
        if model not in (H45,H55):raise ValueError('unexpected_model')
        if event['pricing_version'] != pricing_version:raise ValueError('pricing_version_mismatch')
        if cost is None:
            if (event['outcome']!='cancelled_before_send' or event.get('sent_to_provider') is not False
                    or event.get('usage') is not None or event.get('header_ms') is not None):
                raise ValueError('missing_cost_without_unsent_evidence')
            unsent.append(rid)
            cost={'vnd':'0','status':'final'}  # Chưa gửi HTTP; tổng vẫn phải đối chiếu ledger bên dưới.
        amount=D(cost['vnd'])
        if cost['status'] not in ('estimated','final') or not amount.is_finite() or amount<0:
            raise ValueError('unsettled_or_invalid_cost')
        counts[model]+=1;before[model]+=amount
        revised=amount
        if model==H45 and event['outcome']!='cancelled_before_send':
            if event['outcome']!='complete':raise ValueError('no_complete_usage_for_h45')
            usage=Usage(**event['usage'])
            for value in vars(usage).values():
                if type(value) is not int or value<0:raise ValueError('invalid_usage')
            old=estimate(usage,old_rate,credit_to_vnd=exchange)
            new=estimate(usage,new_rate,credit_to_vnd=exchange)
            if old is None or new is None:raise ValueError('missing_usage_price')
            if D(old['vnd'])!=amount:raise ValueError('old_price_does_not_reproduce_trace')
            revised=D(new['vnd'])
            changed.append({'attempt_id':rid,'model':model,'source':event['source'],
                'case_id':event.get('case_id'),'scope':event.get('scope'),'usage':event['usage'],
                'before_vnd':str(amount),'after_vnd':str(revised),'reduction_vnd':str(amount-revised)})
        elif event['outcome']=='cancelled_before_send' and amount!=0:
            raise ValueError('unsent_attempt_not_zero')
        after[model]+=revised
    original=D(final_diff['ledger_delta_vnd']);shop=D(final_diff['shop_delta_vnd'])
    trace=sum(before.values(),Decimal(0))
    # Snapshot ledger của QA làm tròn4chữ số; chỉ chấp nhận sai số làm tròn.
    if abs(original-trace)>D('0.0002'):raise ValueError('trace_does_not_cover_ledger_delta')
    if D(final_diff['ledger_unknown_delta_vnd'])!=0:raise ValueError('unknown_cost_remaining')
    if shop<=0:raise ValueError('shop_delta_not_positive')
    reduction=before[H45]-after[H45];projected=original-reduction
    return {'attempt_count':len(seen),'attempt_count_by_model':dict(counts),
        'original_by_model_vnd':{k:str(v) for k,v in before.items()},
        'projected_by_model_vnd':{k:str(v) for k,v in after.items()},
        'changed_attempts':changed,'unsent_without_cost_ids':unsent,'original_trace_vnd':str(trace),
        'trace_vs_ledger_rounding_vnd':str(trace-original),'shop_delta_vnd':str(shop),
        'original_ledger_vnd':str(original),'projected_ledger_vnd':str(projected),
        'reduction_vnd':str(reduction),'original_difference_pct':str((original-shop)/shop*100),
        'projected_difference_pct':str((projected-shop)/shop*100),
        'projected_within_10pct':abs(projected-shop)<=shop*D('.1')}


def git_bytes(ref,path):
    return subprocess.check_output(['git','show',f'{ref}:{path}'])


def build_report(source_commit,rate_commit='ce593675ec9263d7ba0a8b882075c278ab88c9db'):
    source_commit=subprocess.check_output(['git','rev-parse',source_commit+'^{commit}'],text=True).strip()
    inputs={}
    def read(ref,path):
        raw=git_bytes(ref,path);inputs[f'{ref}:{path}']=hashlib.sha256(raw).hexdigest()
        return json.loads(raw)
    old=read(rate_commit,'server/brain/t4.92-pricing-go0901-20261023.json')
    old_rate=next(m for g in old['groups'] if g['name']=='claude_code_max' for m in g['models'] if m['name']==H45)
    historical=read(rate_commit,'server/brain/t4.78-result.json')
    if historical['pricing_version']!=old['pricing_version'] or historical['group']!='claude_code':
        raise ValueError('rate_source_mismatch')
    result={'mode':'offline_counterfactual','source_commit':source_commit,'rate_commit':rate_commit,
        'pricing_version':old['pricing_version'],'credit_to_vnd':3250,'adjustment':1,
        'changed_model':H45,'old_group':'claude_code_max','new_group':'claude_code',
        'old_rate':old_rate,'new_rate':historical['rate'],'runs':{},'input_sha256':inputs,
        'limitations':['Không sửa ledger hoặc artifact QA; đây là tính lại offline.',
            'Shop là tổng theo key sau shutdown, không phải hóa đơn từng attempt.',
            'Tổng trace phải khớp delta ledger trong sai số làm tròn; không bỏ hedge/hủy.']}
    for run in ('guidance','limits'):
        prefix=f'bench/results/t4.94-H-{run}-20261023'
        attempts=read(source_commit,prefix+'-attempts.json')['attempts']
        trace_raw=git_bytes(source_commit,prefix+'-trace.jsonl')
        inputs[f'{source_commit}:{prefix}-trace.jsonl']=hashlib.sha256(trace_raw).hexdigest()
        ends=[json.loads(line) for line in trace_raw.splitlines() if json.loads(line).get('type')=='attempt_end']
        indexed={row['attempt_id']:row for row in attempts}
        if (len(indexed)!=len(attempts) or len(ends)!=len(attempts)
                or {row['attempt_id'] for row in ends}!=set(indexed)):
            raise ValueError('trace_attempt_count_mismatch')
        for row in ends:
            if any(indexed[row['attempt_id']].get(k)!=v for k,v in row.items()):
                raise ValueError('trace_attempt_content_mismatch')
        result['runs'][run]=reconcile(attempts,read(source_commit,prefix+'-usage-final-diff.json'),
                                      old_rate,historical['rate'],old['pricing_version'])
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-commit',required=True)
    args=parser.parse_args()
    print(json.dumps(build_report(args.source_commit),ensure_ascii=False,indent=2))

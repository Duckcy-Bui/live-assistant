"""T4.25: dựng dự báo từ artifact cũ, chỉ đọc SQLite; không sửa ledger/bench gốc."""
import argparse
from decimal import Decimal
import json
from pathlib import Path
import re
import sqlite3


def recost(result, events, rows, rate, pricing_version, shop):
    d=Decimal
    exchange=d('3250')/d(1_000_000)
    begin=result['session_started_ms']
    end=max(r['case_finished_ms'] for r in result['results'])
    attempts={r['attempt_id']:r for r in events if r.get('type')=='attempt_end' and begin<=r['at_ms']<=end}
    # Công thức TTS của la-voice 34d9d42, giữ riêng để không nhận là phép đo mới.
    tts_scale=d(1410)/1250
    tts_cancel_scale=d(70)/180*tts_scale
    old_total=tts_adjusted=unknown_llm=projected_llm=d(0)
    cancelled=[]
    for _,rid,reserved,amount,status in rows:
        amount=d(amount);old_total+=amount
        if re.fullmatch('[0-9a-f]{32}',rid):
            tts_adjusted+=amount*(tts_scale if status=='estimated' else tts_cancel_scale if status=='unknown' else 1)
            continue
        tts_adjusted+=amount
        if status!='unknown': continue
        event=attempts[rid]
        if event['outcome']!='cancelled' or event['ttft_ms'] is not None:
            raise ValueError('Không đủ bằng chứng để dựng số output của request cũ')
        if event['pricing_version']!=pricing_version:
            raise ValueError('Bảng giá artifact không khớp trace')
        # Bản chạy này dùng max_output_tokens=160, adjustment=1; reserve dùng giá input lớn nhất.
        # Đảo đúng công thức admission cũ để lấy input_bound, KHÔNG coi là input usage thật.
        input_rate=d(str(max(rate['input'],rate.get('cacheWrite') or 0,rate.get('cacheRead') or 0)))
        bound=(d(reserved)/exchange-d(160)*d(str(rate['completion'])))/input_rate
        if bound!=bound.to_integral_value() or bound<0:
            raise ValueError('Không khôi phục được input bound nguyên từ reserve')
        projected=bound*d(str(rate['input']))*exchange
        case=next(c for c in result['results'] if c['case_started_ms']<=event['at_ms']<=c['case_finished_ms'])
        unknown_llm+=amount;projected_llm+=projected
        cancelled.append({'attempt_id':rid,'case_id':case['id'],'turn':case['turn'],
            'old_reserved_vnd':float(amount),'input_usage':None,'output_bytes_observed':0,
            'input_bound_recovered':int(bound),'fallback_estimated_vnd':float(projected),
            'basis':'request_bound; no received text per ttft_ms=null; no historical usage retained'})
    projected_total=tts_adjusted-unknown_llm+projected_llm
    pct=lambda value:float((value-shop)/shop*100)
    return {'mode':'offline_counterfactual','acceptance':'UNASSESSED',
        'shop_delta_vnd':float(shop),'original_total_vnd':float(old_total),
        'tts_repriced_total_vnd':float(tts_adjusted),'tts_repriced_diff_pct':pct(tts_adjusted),
        'old_unknown_llm_vnd':float(unknown_llm),'cancelled_llm':cancelled,
        'fallback_llm_estimated_vnd':float(projected_llm),'projected_total_vnd':float(projected_total),
        'projected_diff_pct':pct(projected_total),'projected_within_10pct':abs(pct(projected_total))<=10,
        'limitations':['Log cũ không có message_start usage; dự báo giả sử cả 4 request thiếu usage đầu.',
            'Input bound bảo thủ từ request, output nhận được 0; server có thể đã sinh token chưa gửi tới client.',
            'TTS theo phép quy đổi offline 34d9d42; không phải hóa đơn từng request.',
            'Không sửa ledger thật, không sửa bench gốc; cần lượt được cho phép sau này để nghiệm thu G2-03.']}


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('result',type=Path)
    ap.add_argument('--ledger',required=True,type=Path)
    ap.add_argument('--trace',required=True,type=Path)
    ap.add_argument('--pricing-artifact',type=Path,default=Path(__file__).with_name('bench-20261022.json'))
    ap.add_argument('--shop-delta',type=Decimal,required=True)
    args=ap.parse_args()
    result=json.loads(args.result.read_text())
    events=[json.loads(line) for line in args.trace.read_text().splitlines()]
    pricing=json.loads(args.pricing_artifact.read_text())
    rate=next(r['rate'] for r in pricing['results'] if r['model']=='claude-haiku-4-5-20251001')
    conn=sqlite3.connect(args.ledger.resolve().as_uri()+'?mode=ro',uri=True)
    try:
        rows=conn.execute('SELECT rowid,id,reserved,amount,status FROM requests WHERE day=? ORDER BY rowid',
            (result['ledger_before']['day'],)).fetchall()
    finally: conn.close()
    rows=rows[result['ledger_before']['requests']:result['ledger_after']['requests']]
    report=recost(result,events,rows,rate,pricing['pricing_version'],args.shop_delta)
    report.update(source_result=args.result.name,pricing_version=pricing['pricing_version'])
    print(json.dumps(report,ensure_ascii=False,indent=2))


if __name__=='__main__': main()

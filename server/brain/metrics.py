"""Tổng hợp log vận hành theo model/giờ; không cần nội dung hội thoại."""
from collections import defaultdict
import math


def summarize(events):
    groups = defaultdict(list)
    for event in events:
        if event.get('type') == 'attempt_end':
            groups[(event.get('hour'), event.get('model'))].append(event)
    result = []
    for (hour, model), rows in sorted(groups.items(), key=lambda item: str(item[0])):
        errors = [r for r in rows if r['outcome'] not in {'complete', 'cancelled', 'budget_denied'} or 'timeout' in (r.get('discard_reason') or '')]
        times = sorted(r['ttft_ms'] for r in rows if r.get('ttft_ms') is not None)
        def pct(p): return times[max(0, math.ceil(len(times)*p)-1)] if times else None
        result.append({'hour':hour,'model':model,'attempts':len(rows),'errors':len(errors),
                       'error_rate':len(errors)/len(rows),
                       'timeouts':sum('timeout' in r['outcome'] or 'timeout' in (r.get('discard_reason') or '') for r in rows),
                       'timeout_rate':sum('timeout' in r['outcome'] or 'timeout' in (r.get('discard_reason') or '') for r in rows)/len(rows),
                       'cancelled':sum(r['outcome']=='cancelled' or bool(r.get('discard_reason')) for r in rows),
                       'budget_denied':sum(r['outcome']=='budget_denied' for r in rows),
                       'hedges':sum(r.get('source')=='hedge' for r in rows),
                       'ttft_observed_n':len(times),'ttft_missing_n':len(rows)-len(times),
                       'conditional_ttft_ms':{'p50':pct(.5),'p90':pct(.9),'max':max(times) if times else None}})
    return result

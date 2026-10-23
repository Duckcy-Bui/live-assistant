"""T5.66: đọc artifact H/I, tính độ trễ offline bằng stdlib; không import runtime/model."""
import csv
import hashlib
import json
import math
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).parent
RUNS = {'H': ('t4.94-H', 'ce593675ec9263d7ba0a8b882075c278ab88c9db'),
        'I': ('t4.99-I', 'f0794e8bfd88455c83243fcb62b7e8f5c72565bb')}
MODEL = 'claude-haiku-5-5'


def stats(values):
    available = sorted(v for v in values if v is not None)
    return {'n': len(available), 'missing': len(values)-len(available),
            'p50_ms': median(available) if available else None,
            'p90_ms': available[math.ceil(.9*len(available))-1] if available else None,
            'max_ms': max(available) if available else None,
            'min_ms': min(available) if available else None}


def difference(later, earlier): return None if later is None or earlier is None else later-earlier


def calculate():
    inputs, rows, attempts, excluded = {}, [], [], []
    for run, (prefix, revision) in RUNS.items():
        for suite in ('guidance', 'limits'):
            name = f'{prefix}-{suite}-20261023'
            def read(suffix, lines=False):
                p = ROOT/'bench/results'/(name+suffix); raw = p.read_bytes()
                inputs[str(p.relative_to(ROOT))] = hashlib.sha256(raw).hexdigest()
                return [json.loads(line) for line in raw.splitlines()] if lines else json.loads(raw)
            raw, mapped, trace = read('.json'), read('-attempts.json')['attempts'], read('-trace.jsonl', True)
            assert revision.startswith(raw['server_revision_declared'])
            assert raw['playback_simulated'] is True and raw['device_roundtrip_ms'] is None
            by_id = {}
            for event in trace:
                if event.get('attempt_id'): by_id.setdefault(event['attempt_id'], []).append(event)
            for result in raw['prelude_results']:
                excluded.append({'run':run, 'suite':suite, 'id':result['id'], 'mode':result['mode'], 'why':'prelude'})
            for result in raw['results']:
                if result.get('model') != MODEL or result['mode'] == 'think':
                    excluded.append({'run':run, 'suite':suite, 'id':result['id'], 'mode':result['mode'], 'why':'heavy'})
                    continue
                assert result['scored']
                matched = [a for a in mapped if a['scope']=='scored' and
                           a['session_id']==result['session_id'] and a['turn']==result['turn']]
                selected = [a for a in matched if a['selected'] and a['sent_to_provider']]
                assert len(selected)==1, (run, suite, result['id'], selected)
                winner = selected[0]
                sent = [a for a in matched if a['sent_to_provider']]
                assert all(a['matching_case_windows']==1 for a in matched)
                for a in matched:
                    events = by_id[a['attempt_id']]
                    ends = [e for e in events if e['type']=='attempt_end']
                    assert len(ends)==1 and ends[0]['ttft_ms']==a['ttft_ms']
                    starts = [e for e in events if e['type']=='attempt_start']
                    assert len(starts)==int(a['sent_to_provider'])
                    if starts: assert starts[0]['at_ms']==a['started_at_ms']
                    selected_events = [e for e in events if e['type']=='attempt_selected']
                    assert bool(selected_events)==a['selected']
                    attempts.append({'run':run,'suite':suite,'case_id':result['id'],'mode':result['mode'],
                        **{k:a.get(k) for k in ('attempt_id','source','model','selected','sent_to_provider','outcome',
                                              'ttft_ms','header_ms','usage','discard_reason')}})
                t = result['timing']; start = winner['started_at_ms']
                first_start = min(a['started_at_ms'] for a in sent)
                header = None if winner['header_ms'] is None else start+winner['header_ms']
                marker = t.get('tts_first_byte_ms')
                item = {'run':run, 'suite':suite, 'case_id':result['id'], 'mode':result['mode'],
                    'session_id':result['session_id'], 'turn':result['turn'], 'server_revision':revision,
                    'winner_attempt_id':winner['attempt_id'], 'winner_source':winner['source'],
                    'sent_attempts':len(sent), 'unsent_attempts':len(matched)-len(sent),
                    'with_frame':result.get('with_frame'), 'frame_requests':result.get('frame_requests'),
                    'turn_final_ms':t.get('turn_final_ms'), 'first_request_ms':first_start,
                    'winner_request_ms':start, 'header_ms_derived':header,
                    'llm_first_text_ms':t.get('llm_first_text_ms'),
                    'first_sentence_ready_ms':t.get('first_sentence_ready_ms'),
                    'tts_out_marker_ms':marker, 'tts_request_ms':t.get('tts_request_ms'),
                    'tts_api_first_byte_ms':t.get('tts_api_first_byte_ms'), 'stt_done_ms':t.get('stt_done_ms'),
                    'simulated_playback_start_ms':t.get('playback_start_ms')}
                item.update({
                    'final_to_first_request':difference(first_start,t.get('turn_final_ms')),
                    'first_to_winner_request':difference(start,first_start),
                    'request_to_header':winner['header_ms'],
                    'header_to_first_text_derived':difference(t.get('llm_first_text_ms'),header),
                    'first_text_to_sentence':difference(t.get('first_sentence_ready_ms'),t.get('llm_first_text_ms')),
                    'sentence_to_tts_out':difference(marker,t.get('first_sentence_ready_ms')),
                    'final_to_tts_out':difference(marker,t.get('turn_final_ms')),
                    'final_to_stt_done':difference(t.get('stt_done_ms'),t.get('turn_final_ms')),
                    'stt_done_to_first_request':difference(first_start,t.get('stt_done_ms')),
                    'sentence_to_tts_request':difference(t.get('tts_request_ms'),t.get('first_sentence_ready_ms')),
                    'tts_request_to_api_byte':difference(t.get('tts_api_first_byte_ms'),t.get('tts_request_ms')),
                    'api_byte_to_tts_out':difference(marker,t.get('tts_api_first_byte_ms')),
                    'out_marker_to_ack':difference(t.get('playback_start_ms'),marker),
                    'final_to_first_text':difference(t.get('llm_first_text_ms'),t.get('turn_final_ms'))})
                chain=('final_to_first_request','first_to_winner_request','request_to_header',
                       'header_to_first_text_derived','first_text_to_sentence','sentence_to_tts_out')
                if all(item[k] is not None for k in chain):
                    assert abs(sum(item[k] for k in chain)-item['final_to_tts_out']) < .001
                assert item['first_text_to_sentence'] is None or item['first_text_to_sentence'] >= -.1
                assert item['final_to_tts_out'] is None or item['final_to_tts_out'] >= 0
                rows.append(item)
    assert len(rows)==60 and len(excluded)==12
    segments=('final_to_first_request','first_to_winner_request','request_to_header','header_to_first_text_derived',
              'first_text_to_sentence','sentence_to_tts_out','final_to_tts_out','final_to_stt_done',
              'stt_done_to_first_request','sentence_to_tts_request','tts_request_to_api_byte','api_byte_to_tts_out',
              'out_marker_to_ack','final_to_first_text')
    groups = {}
    for run in ('H','I','pooled'):
        for mode in ('key','silence'):
            for suite in ('guidance','limits','all'):
                selected=[r for r in rows if (run=='pooled' or r['run']==run) and r['mode']==mode and
                          (suite=='all' or r['suite']==suite)]
                if not selected: continue
                groups[f'{run}/{suite}/{mode}'] = {'n':len(selected),
                    'segments':{k:stats([r[k] for r in selected]) for k in segments},
                    'within_3500ms':sum(r['final_to_tts_out'] is not None and r['final_to_tts_out']<=3500 for r in selected),
                    'hedge_winners':sum(r['winner_source']=='hedge' for r in selected),
                    'sentence_before_final':sum(r['first_sentence_ready_ms']<r['turn_final_ms'] for r in selected),
                    'audio_prefetched_before_final':sum(r['tts_api_first_byte_ms']<r['turn_final_ms'] for r in selected)}
    scenarios={}
    for run in ('H','I','pooled'):
        selected=[r for r in rows if (run=='pooled' or r['run']==run) and r['mode']=='key']
        scenarios[run]={}
        definitions = {
            'baseline':lambda r:0,
            'header_minus_200ms':lambda r:min(200,r['request_to_header']),
            'header_minus_400ms':lambda r:min(400,r['request_to_header']),
            'sentence_wait_halved':lambda r:.5*max(0,r['first_text_to_sentence']),
            'sentence_wait_removed_upper_bound':lambda r:max(0,r['first_text_to_sentence']),
            'post_stt_to_send_removed_upper_bound':lambda r:max(0,r['stt_done_to_first_request']),
            'header_minus_400ms_and_sentence_wait_halved':lambda r:min(400,r['request_to_header'])+.5*max(0,r['first_text_to_sentence'])}
        for label, saving in definitions.items():
            values=[r['final_to_tts_out']-saving(r) for r in selected]
            scenarios[run][label]={**stats(values), 'within_3500ms':sum(v<=3500 for v in values),
                                  'saving':stats([saving(r) for r in selected])}
    cache_audit={}
    for run in RUNS:
        sent=[a for a in attempts if a['run']==run and a['sent_to_provider']]
        def cache_class(a):
            u=a['usage']
            return ('unknown' if u is None else 'read_positive' if u['cache_read_tokens']>0 else
                    'write_without_read' if u['cache_write_tokens']>0 else 'plain_input')
        cache_audit[run]={'sent':len(sent),'not_sent':sum(a['run']==run and not a['sent_to_provider'] for a in attempts),
            'groups':{kind:{'n':len(subset), 'ttft':stats([a['ttft_ms'] for a in subset]),
                'selected':sum(a['selected'] for a in subset),
                'cache_read_tokens':sum((a['usage'] or {}).get('cache_read_tokens',0) for a in subset),
                'cache_write_tokens':sum((a['usage'] or {}).get('cache_write_tokens',0) for a in subset)}
                for kind in ('read_positive','write_without_read','plain_input','unknown')
                for subset in [[a for a in sent if cache_class(a)==kind]]}}
    return {'inputs_sha256':inputs,'source_revisions':RUNS,'method':{'p50':'median','p90':'nearest-rank',
            'header_anchor':'attempt_start + provider header_ms; provider_start wall timestamp absent',
            'tts_out':'speaker tts_first_byte_ms marker before send_audio; not physical speaker onset',
            'missing':'null, not zero','scenario':'sensitivity only; no measured cache/prompt/comma intervention'},
            'turns':rows,'attempts':attempts,'excluded':excluded,'groups':groups,'scenarios':scenarios,
            'cache_audit':cache_audit}


def main():
    data=calculate()
    path=OUT/'t5.66-latency.json';path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
    with (OUT/'t5.66-turns.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(data['turns'][0]));writer.writeheader();writer.writerows(data['turns'])
    print('PASS:',len(data['turns']),'lượt; 12 artifact hash, đối chiếu trace/attempt, tổng các đoạn khớp; offline stdlib')
    for name in ('H/all/key','I/all/key','pooled/all/key','H/all/silence','I/all/silence'):
        group=data['groups'][name];print(name,'n',group['n'],'<=3.5',group['within_3500ms'])
        print({k:(round(v['p50_ms'],2),round(v['p90_ms'],2),v['n'],v['missing']) for k,v in group['segments'].items()})


if __name__=='__main__':main()

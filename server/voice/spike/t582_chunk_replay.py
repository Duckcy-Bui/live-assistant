"""T5.82: replay đúng delta/thời điểm Q8/run3; không model/API/GPU/runtime mutation."""
from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import json
from pathlib import Path
import re
from statistics import median
import subprocess

from server.brain.reviews.analyze_t570_run3 import join, dist
from server.voice.config import TtsConfig
from server.voice.spike.first_clause_replay import deltas_from_telemetry
from server.voice.textnorm import SentenceSplitter, for_tts

SOURCES = {
    'run3': ('2532f11f6f6ba4259c9d251ab61885a7c5dccf1c',
             'server/brain/reviews/t570-run3-20261025/result.json.gz',
             '59b864b1a5c56e70dbcbf426747021ec2ef8c97e3308ef12a853513979d24361'),
    'q8': ('2d6e1dfd', 'server/brain/reviews/q8-20261025/result.json.gz',
           '729c94e1c66acb003a16e893bb90997cac686149521f45cc82c062b7b426f36d')}
ARMS = ('comma25','comma20','comma15','phrase')


def sha(value):
    return hashlib.sha256(value).hexdigest()


class PhraseSplitter(SentenceSplitter):
    """Ứng viên tĩnh: trước liên từ hoàn chỉnh, tối thiểu4từ/18ký tự + động từ.

    Không cắt trong code/backtick/URL hay sau từ nối. Chỉ thử, không hiểu nghĩa.
    """
    def _natural_cut(self):
        natural = super()._natural_cut()
        reason = self._why
        if self.emitted:
            return natural
        for m in re.finditer(r'\s+(?:rồi|sau đó|để|nhưng|vì|còn)\s+', self.buf, re.I):
            head = self.buf[:m.start()].strip()
            if (len(head) < 18 or len(head.split()) < 4 or head.count('`') % 2
                    or re.search(r'https?://|\b\w+[./](?=\w)', head)
                    or re.search(r'\b(?:của|là|và|hoặc|với|từ|trong|bằng|để|do|không)$', head, re.I)):
                continue
            if not re.search(r'\b(?:mở|chọn|bấm|kiểm tra|cài|tạo|dùng|chạy|đổi|sửa|tắt|bật|nhập|xem|so sánh|là)\b', head, re.I):
                continue
            if natural is None or m.start() < natural:
                return self._cut(m.start(), 'phrase_boundary')
        return self._cut(natural, reason)


def replay(deltas, end, arm, first_max=60, any_comma=False):
    cuts=[]
    cls=PhraseSplitter if arm=='phrase' else SentenceSplitter
    minimum=25 if arm=='phrase' else int(arm.removeprefix('comma'))
    sp=cls(minimum,first_max_chars=first_max,any_comma=any_comma,
           on_cut=lambda seg,reason,info:cuts.append((seg,reason)))
    for d in deltas:
        before=len(cuts);sp.feed(d['text'])
        for raw,reason in cuts[before:]:
            say=for_tts(raw)
            if say:return {'raw':raw,'say':say,'reason':reason,'ready_ms':d['t_ms']}
    before=len(cuts);sp.flush()
    for raw,reason in cuts[before:]:
        say=for_tts(raw)
        if say:return {'raw':raw,'say':say,'reason':reason,'ready_ms':end}
    raise ValueError('no_spoken_segment')


def summarize(rows):
    groups={}
    for source,provider_arm,mode in sorted({(r['source'],r['provider_arm'],r['mode']) for r in rows}):
        original=[r for r in rows if (r['source'],r['provider_arm'],r['mode'])==(source,provider_arm,mode)]
        groups['/'.join((source,provider_arm,mode))]={arm:{
            'n':len(rs),'observed_text_to_segment_ms':dist([r['observed_text_to_segment_ms'] for r in rs]),
            'estimated_text_to_segment_ms':dist([r['estimated_text_to_segment_ms'] for r in rs]),
            'paired_saved_ms':dist([r['saved_ms'] for r in rs]),
            'faster_cases':sum(r['saved_ms']>1 for r in rs),'changed_prefixes':sum(r['changed_prefix'] for r in rs),
            'first_chars':dist([r['chars'] for r in rs]),'first_words':dist([r['words'] for r in rs]),
            'estimated_final_to_tts_ms':dist([r['estimated_final_to_tts_ms'] for r in rs]),
            'estimated_le3500':sum(r['estimated_final_to_tts_ms']<=3500 for r in rs)}
            for arm in ARMS if (rs:=[r for r in original if r['splitter_arm']==arm])}
    return groups


def build():
    rows=[];sources={};excluded=[];max_error=0;corpus={}
    for source,(ref,path,expected) in SOURCES.items():
        zipped=subprocess.check_output(['git','show',ref+':'+path]);raw=gzip.decompress(zipped)
        if sha(raw)!=expected:raise ValueError('source_sha_mismatch')
        report=json.loads(raw);head=report['plan']['measurement_revision']
        # Pin splitter source of runtime; baseline replay below independently verifies behaviour.
        runtime_splitter=subprocess.check_output(['git','show',head+':server/voice/textnorm.py'])
        if runtime_splitter!=Path(__file__).parents[1].joinpath('textnorm.py').read_bytes():
            raise ValueError('runtime_splitter_changed')
        minimum=report['plan']['first_clause_min_chars'];any_comma=report['plan']['first_clause_any_comma']
        if minimum!=25:raise ValueError('not_baseline25')
        first_max=TtsConfig().first_segment_max_chars
        sources[source]={'report_commit':ref,'runtime_head':head,'raw_sha256':expected,
                         'splitter_sha256':sha(runtime_splitter),'first_min':minimum,'first_max':first_max,
                         'any_comma':any_comma}
        for row in report['results']:
            if row['status']!='DONE':
                excluded.append({'source':source,'case_id':row['case_id'],'provider_arm':row['arm'],'status':row['status']});continue
            j=join(row,report);first=j['first']
            events=[e for b in report['telemetry'] for e in b['events']
                    if e.get('session_id')==row['session_id'] and e.get('turn_id')==row['turn']]
            deltas,end=deltas_from_telemetry(events,first['stream_id'])
            if any(a['t_ms']>b['t_ms'] for a,b in zip(deltas,deltas[1:])):raise ValueError('time_reversal')
            base=replay(deltas,end,'comma25',first_max,any_comma)
            error=abs(base['ready_ms']-first['t_ms']);max_error=max(max_error,error)
            if base['raw']!=first['raw'] or base['say']!=first['say'] or error>=1:
                raise ValueError('baseline_mismatch')
            for arm in ARMS:
                got=replay(deltas,end,arm,first_max,any_comma)
                saved=base['ready_ms']-got['ready_ms']
                text=got['say'];sid=sha(text.encode())[:16]
                corpus[sid]={'id':sid,'text':text,'sha256':sha(text.encode()),'chars':len(text),'words':len(text.split())}
                rows.append({'source':source,'case_id':row['case_id'],'provider_arm':row['arm'],'profile':row['profile'],
                    'mode':row['mode'],'splitter_arm':arm,'session_id':row['session_id'],'turn':row['turn'],
                    'winner_attempt_id':first['winner_attempt_id'],'stream_id':first['stream_id'],
                    'reason':got['reason'],'say':text,'raw_sha256':sha(got['raw'].encode()),'segment_id':sid,
                    'chars':len(text),'words':len(text.split()),'saved_ms':saved,
                    'changed_prefix':text!=base['say'],'baseline_ready_error_ms':error,
                    'observed_text_to_segment_ms':j['metrics']['text_to_segment_ms'],
                    'estimated_text_to_segment_ms':j['metrics']['text_to_segment_ms']-saved,
                    'observed_final_to_tts_ms':j['metrics']['final_to_tts_ms'],
                    'estimated_final_to_tts_ms':j['metrics']['final_to_tts_ms']-saved})
    changed_keys={(r['source'],r['provider_arm'],r['case_id']) for r in rows if r['changed_prefix']}
    selected={r['segment_id'] for r in rows if (r['source'],r['provider_arm'],r['case_id']) in changed_keys}
    # All changed-prefix cases plus their paired original; no selection by WER observed later.
    quality=[corpus[k] for k in sorted(selected)]
    return {'source_pins':sources,'baseline_replayed_cases':len(rows)//4,'baseline_max_error_ms':max_error,
            'excluded':excluded,'rows':rows,'summary':summarize(rows),'quality_corpus':quality,
            'quality_selection':'all unique first segments from every case changed by any candidate + paired baseline',
            'prediction_assumption':'fixed token timestamps/header/STT/TTS delay; speech latency and usefulness unmeasured',
            'runtime_changed':False,'gpu_measured':False}


def main(argv=None):
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--out',type=Path,required=True)
    args=ap.parse_args(argv);data=build();args.out.mkdir(parents=True,exist_ok=False)
    (args.out/'replay.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
    with (args.out/'per-case.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(data['rows'][0]));writer.writeheader();writer.writerows(data['rows'])
    print(json.dumps({'baseline_cases':data['baseline_replayed_cases'],'rows':len(data['rows']),
                      'quality_segments':len(data['quality_corpus']),'baseline_max_error_ms':data['baseline_max_error_ms']}))
    return 0


if __name__=='__main__':raise SystemExit(main())

"""T5.80: deterministic offline extraction from pinned Git artifacts; no live data."""
import csv,gzip,hashlib,json,math,subprocess
from collections import defaultdict
from datetime import datetime,timezone,timedelta
from io import BytesIO
from pathlib import Path
from statistics import mean
from PIL import Image
from server.brain.reviews.analyze_t570_run3 import join,dist

SOURCES={
 'run3':('2532f11f6f6ba4259c9d251ab61885a7c5dccf1c','server/brain/reviews/t570-run3-20261025/result.json.gz','59b864b1a5c56e70dbcbf426747021ec2ef8c97e3308ef12a853513979d24361'),
 'q7':('80c90cfa85de7bffb760f9a93edb941109fab55c','server/brain/reviews/q7-20261025/result.json.gz','e212c3c68ee7c57cd065ad4869926dd680ab355c6645cca1fa6c746f07be3314'),
 'q8':('2d6e1dfd','server/brain/reviews/q8-20261025/result.json.gz','729c94e1c66acb003a16e893bb90997cac686149521f45cc82c062b7b426f36d')}

def sha(b):return hashlib.sha256(b).hexdigest()
def git(ref,path):return subprocess.check_output(['git','show',ref+':'+path])
def canonical(v):return json.dumps(v,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()
def ranks(xs):
    ordered=sorted(set(xs));return [1+sum(v<x for v in xs)+(sum(v==x for v in xs)-1)/2 for x in xs]
def corr(xs,ys):
    if len(xs)<3:return None
    a=[v-mean(xs) for v in xs];b=[v-mean(ys) for v in ys];den=math.sqrt(sum(v*v for v in a)*sum(v*v for v in b))
    return sum(x*y for x,y in zip(a,b))/den if den else None

def extract():
    allrows=[];excluded=[];provenance={};failures=[]
    for run,(ref,path,expected) in SOURCES.items():
        zipped=git(ref,path);raw=gzip.decompress(zipped)
        if sha(raw)!=expected:raise ValueError('source_sha_mismatch')
        r=json.loads(raw);head=r['plan']['measurement_revision'];provenance[run]={'report_commit':ref,'path':path,'raw_sha256':expected,'runtime_head':head}
        profiles={k:git(head,k) for k in r['plan']['pins'] if k.startswith('profiles/')}
        for k,b in profiles.items():
            if sha(b)!=r['plan']['pins'][k]:raise ValueError('profile_pin_mismatch')
        spec=json.loads(git(head,'server/brain/t5.70-plan.json'))
        shared=profiles['profiles/system.md'].decode().strip()
        import tomllib
        manifest=tomllib.loads(profiles['profiles/manifest.toml'].decode())
        systems={}
        for a in ('A','B','BC','BCH'):
            s=shared if a=='A' else shared.replace(spec['prompt_A_replace_exact'],spec['prompt_B_replacement'],1)
            for name,v in manifest['profiles'].items():systems[a,name]=s+'\n\n'+profiles['profiles/'+v['system_prompt']].decode().strip()
        images={}
        for p,h in r['plan']['jpeg_pins'].items():
            original=git(head,p)
            if sha(original)!=r['plan']['pins'][p]:raise ValueError('image_source_mismatch')
            im=Image.open(BytesIO(original)).convert('RGB');out=BytesIO();im.save(out,'JPEG',quality=90);b=out.getvalue()
            if sha(b)!=h:raise ValueError('image_jpeg_mismatch')
            images[h]={'image_bytes':len(b),'image_w':im.width,'image_h':im.height,'image_name':Path(p).name}
        starts={e['attempt_id']:e for e in r['attempt_trace'] if e['type']=='attempt_start'}
        ends={e['attempt_id']:e for e in r['attempt_trace'] if e['type']=='attempt_end'}
        rows=r['results']+r['prelude_results']+r['warmup_results']
        firststart=min(e['at_ms'] for e in starts.values())
        for p in r['request_payloads']:
            rid=p['attempt_id'];end=ends[rid];start=starts[rid];u=end.get('usage')
            matched=[x for x in rows if x.get('session_id')==p['session_id'] and x.get('turn')==start.get('turn')]
            if len(matched)!=1:raise ValueError('row_join_missing')
            row=matched[0];kind='scored' if row in r['results'] else 'prelude' if row in r['prelude_results'] else 'warmup'
            a=p['arm'];system=systems[a,row['profile']];status=''
            if p['image_sha256'] is None:
                status=('Nhìn đang tạm dừng. ' if row['actual_setup']['controls']['vision']=='paused' else 'Nhìn đang tắt. ' if row['actual_setup']['controls']['vision']=='off' else '')+'Không có ảnh hiện tại.'
                # Detect exact suffix from finite validated state candidates; never guess hash.
                options=['Nhìn đang tạm dừng. Không có ảnh hiện tại.','Nhìn đang tắt. Không có ảnh hiện tại.','Không có ảnh hiện tại.']
                suffix=' Mô tả màn hình trong lịch sử chỉ thuộc lượt trước, không xác nhận màn hình hiện tại. Nếu câu hỏi cần nhìn màn hình, hãy nói rõ chưa thể xác nhận và đề nghị người dùng tiếp tục nhìn hoặc mô tả nội dung; không suy đoán từ màn hình cũ.'
                choices=[system+'\n\n'+s+suffix for s in options]
                system=next((v for v in choices if sha(v.encode())==p['system_sha256']),None)
            if system is None or sha(system.encode())!=p['system_sha256']:raise ValueError('system_reconstruction_mismatch')
            previous=[x for x in r['prelude_results'] if x.get('session_id')==p['session_id'] and x.get('turn',0)<row['turn']]
            history=[]
            for prev in previous:
                history += [{'role':'user','content':prev['stt']},{'role':'assistant','content':prev['answer']}]
            history_verified=sha(canonical(history))==p['history_sha256']
            # Spoken text may differ from model text: do not label a reconstruction exact without SHA.
            histbytes=sum(len(x['content'].encode()) for x in history) if history_verified else None
            v={'run':run,'arm':a,'case_id':p['case_id'],'profile':row['profile'],'kind':kind,'mode':row.get('mode'),
                'attempt_id':rid,'status':row.get('status'),'outcome':end['outcome'],
                'request_at_ms':start['at_ms'],'local_time':datetime.fromtimestamp(start['at_ms']/1000,timezone(timedelta(hours=7))).isoformat(),
                'elapsed_run_min':(start['at_ms']-firststart)/60000,'header_ms':end.get('header_ms'),'ttft_ms':end.get('ttft_ms'),
                'input_total':sum(u[k] for k in ('input_tokens','cache_read_tokens','cache_write_tokens')) if u else None,
                'cache_read':u.get('cache_read_tokens') if u else None,'cache_write':u.get('cache_write_tokens') if u else None,
                'output_tokens':u.get('output_tokens') if u else None,'max_tokens':p['max_tokens'],
                'system_bytes':len(system.encode()),'system_tokens':None,'history_bytes':histbytes,'history_verified':history_verified,
                'has_history':p['history_sha256']!=sha(canonical([])),'image_bytes':0,'image_w':0,'image_h':0,'image_name':None,
                'provider_stop_reason':None,'stt':row.get('stt'),'answer_tail':row.get('answer','')[-180:]}
            if p['image_sha256'] is not None:v.update(images[p['image_sha256']])
            if kind=='scored' and row['status']=='DONE':
                j=join(row,r);t=row['timing'];v['total_ms']=t['tts_first_byte_ms']-t['turn_final_ms']
                v['final_to_request_ms']=start['at_ms']-t['turn_final_ms']
                v['header_to_text_ms']=end['ttft_ms']-end['header_ms']
                v['text_to_segment_ms']=t['first_sentence_ready_ms']-t['llm_first_text_ms']
                v['segment_to_audio_ms']=t['tts_first_byte_ms']-t['first_sentence_ready_ms']
                v['final_to_stt_ms']=t['stt_done_ms']-t['turn_final_ms']
                v['clock_residual_ms']=v['total_ms']-sum(v[k] for k in ('final_to_request_ms','header_ms','header_to_text_ms','text_to_segment_ms','segment_to_audio_ms'))
                v['header_fraction']=v['header_ms']/v['total_ms'] if row['mode']=='key' else None
                v['first_raw']=j['first']['raw'];v['first_say']=j['first']['say']
                cuts=[e for batch in r['telemetry'] for e in batch['events'] if e.get('session_id')==row['session_id'] and e.get('turn_id')==row['turn'] and e.get('ev')=='cut' and e.get('stream_id')==j['first']['stream_id'] and e.get('piece')==j['first']['piece']]
                v['first_cut_reason']=cuts[0]['reason'] if len(cuts)==1 else None
            elif kind=='scored':failures.append({k:v[k] for k in ('run','arm','case_id','status','outcome')})
            allrows.append(v)
        for row in r['results']:
            if row['status']!='DONE':excluded.append({k:row.get(k) for k in ('case_id','arm','status','reason')}|{'run':run})
    return allrows,provenance,excluded,failures

def analyze(rows):
    stages={};correlations={};strata={}
    for run in SOURCES:
        for arm in sorted({r['arm'] for r in rows if r['run']==run}):
            name=run+'/'+arm;rs=[r for r in rows if r['run']==run and r['arm']==arm]
            key=[r for r in rs if 'total_ms'in r and r['mode']=='key']
            stages[name]={'n':len(key),'metrics':{k:dist([r[k] for r in key]) for k in ('total_ms','final_to_request_ms','header_ms','header_to_text_ms','text_to_segment_ms','segment_to_audio_ms','final_to_stt_ms','header_fraction')},
                'mean_components':{k:mean(r[k] for r in key) if key else None for k in ('total_ms','final_to_request_ms','header_ms','header_to_text_ms','text_to_segment_ms','segment_to_audio_ms')},
                'residual_max_abs_ms':max((abs(r['clock_residual_ms']) for r in key),default=None)}
    groups={'all_requests':rows}
    for run in SOURCES:
        groups[run]=[r for r in rows if r['run']==run]
        groups[run+'/scored']=[r for r in rows if r['run']==run and r['kind']=='scored']
        groups[run+'/image_only']=[r for r in rows if r['run']==run and r['image_bytes']>0]
    for name in stages:groups[name]=[r for r in rows if r['run']+'/'+r['arm']==name]
    for group,rs in groups.items():
        correlations[group]={};strata[group]={}
        for feature in ('input_total','system_bytes','history_bytes','image_bytes','image_w','cache_read','cache_write','elapsed_run_min'):
            for target in ('header_ms','ttft_ms'):
                vs=[r for r in rs if r[feature] is not None and r[target] is not None]
                x=[r[feature] for r in vs];y=[r[target] for r in vs]
                correlations[group][feature+'/'+target]={'n':len(vs),'distinct_x':len(set(x)), 'pearson':corr(x,y),'spearman':corr(ranks(x),ranks(y)),
                    'x_min':min(x) if x else None,'x_max':max(x) if x else None}
        for feature,fn in [('image',lambda r:'yes' if r['image_bytes'] else 'no'),('history',lambda r:'yes' if r['has_history'] else 'no'),('cache_hit',lambda r:'missing' if r['cache_read'] is None else 'yes' if r['cache_read'] else 'no')]:
            strata[group][feature]={label:{'n':len(vs),'header':dist([r['header_ms'] for r in vs if r['header_ms'] is not None]),'ttft':dist([r['ttft_ms'] for r in vs if r['ttft_ms'] is not None])} for label in sorted({fn(r) for r in rs}) if (vs:=[r for r in rs if fn(r)==label])}
    return {'stages_key_only':stages,'correlations':correlations,'strata':strata}

if __name__=='__main__':
    out=Path('server/brain/reviews/l57-breakdown');out.mkdir(exist_ok=True)
    rows,p,e,f=extract();summary=analyze(rows)
    value={'sources':p,'requests':rows,'excluded_scored':e,'failed_requests':f,**summary}
    (out/'evidence.json').write_text(json.dumps(value,ensure_ascii=False,indent=2,sort_keys=True)+'\n')
    fields=sorted(set().union(*(r.keys() for r in rows)))
    with (out/'requests.csv').open('w',newline='') as s:
        w=csv.DictWriter(s,fieldnames=fields);w.writeheader();w.writerows(rows)
    print('requests',len(rows),'history_unverified',sum(not r['history_verified'] for r in rows),'excluded',e)

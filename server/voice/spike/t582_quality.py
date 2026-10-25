"""T5.82: hai phase GPU tuần tự, VieNeu23 đoạn rồi Whisper23 WAV. Không API/cổng/key.

Phase synth chạy venv VieNeu; phase stt chạy .venv chung sau phase synth thoát.
Chỉ đoạn chữ từ replay fixture Q8/run3; không âm owner. Cần GO + GPU rỗng.
"""
from __future__ import annotations
import argparse
import asyncio
from datetime import datetime
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import threading
import time
import wave


def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def gpu_clear():
    r=subprocess.run(['nvidia-smi','--query-compute-apps=pid','--format=csv,noheader,nounits'],
                     capture_output=True,text=True,check=True,timeout=5)
    if r.stdout.strip():raise RuntimeError('gpu_busy')


def guard():
    os.environ['HF_HUB_OFFLINE']='1';os.environ['TRANSFORMERS_OFFLINE']='1'
    if os.getenv('LA_VIENEU_LEADIN_FRAMES') or os.getenv('LA_VIENEU_DECODE_FRAMES'):
        raise RuntimeError('scheduler_override')
    def audit(event,args):
        if event in ('socket.connect','socket.bind','socket.getaddrinfo'):
            raise RuntimeError('network_blocked')
        if event=='open' and isinstance(args[0],(str,bytes,os.PathLike)):
            p=os.fsdecode(args[0])
            if '/shopaikey/' in p or p.endswith('.key') or p.endswith('stt-usb.token'):
                raise RuntimeError('secret_blocked')
    sys.addaudithook(audit)


def save(path,data):
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_TRUNC|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,'w') as f:
        json.dump(data,f,ensure_ascii=False,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())


def synthesize(corpus,out,factory=None):
    import numpy as np
    if factory is None:
        path=Path(__file__).parents[1]/'vieneu_worker.py'
        spec=importlib.util.spec_from_file_location('t582_backend',path)
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        factory=module.RealBackend
    started=time.monotonic();backend=factory('cuda','Ngọc Huyền')
    data={'complete':False,'voice':'Ngọc Huyền','warmup_synths':0,'load_ms':(time.monotonic()-started)*1000,'rows':[]}
    for item in corpus:
        t0=time.monotonic();first=None;parts=[]
        for pcm in backend.synth(item['text'],'Ngọc Huyền',threading.Event()):
            if pcm:
                first=(time.monotonic()-t0)*1000 if first is None else first
                parts.append(pcm)
        pcm=b''.join(parts)
        if not pcm or len(pcm)%2:raise ValueError('invalid_pcm')
        path=out/(item['id']+'.wav')
        with wave.open(str(path),'wb') as w:
            w.setparams((1,2,24000,0,'NONE','not compressed'));w.writeframes(pcm)
        path.chmod(0o600)
        audio=np.frombuffer(pcm,'<i2').astype(np.float32)/32768
        data['rows'].append({'id':item['id'],'chars':item['chars'],'words':item['words'],
            'first_chunk_ms':first,'total_synth_ms':(time.monotonic()-t0)*1000,'audio_ms':len(audio)*1000/24000,
            'pcm_samples':len(audio),'sample_rate':24000,'peak':float(np.max(np.abs(audio))),
            'wav_sha256':sha(path),'cold_first':len(data['rows'])==0})
        save(out/'synth.json',data)
        print(json.dumps({'id':item['id'],'synth_done':len(data['rows'])}),flush=True)
    data['complete']=True;save(out/'synth.json',data)
    return data


async def recognize(corpus,out,factory=None):
    import numpy as np
    from server.voice.config import SttConfig
    from server.voice.wer import score
    if factory is None:
        from server.voice.stt import Stt
        factory=Stt
    generated=json.loads((out/'synth.json').read_text())
    if not generated['complete'] or {r['id'] for r in generated['rows']}!={r['id'] for r in corpus}:
        raise ValueError('synth_incomplete')
    engine=factory(SttConfig(local_files_only=True))
    data={'complete':False,'stt_prompt':None,'rows':[],'warmup_decodes':0}
    try:
        for item in corpus:
            path=out/(item['id']+'.wav');meta=next(r for r in generated['rows'] if r['id']==item['id'])
            if sha(path)!=meta['wav_sha256']:raise ValueError('wav_sha_mismatch')
            p=subprocess.run(['ffmpeg','-v','error','-i',str(path),'-f','f32le','-ac','1','-ar','16000','-'],
                             capture_output=True,check=True,timeout=20)
            result=await engine.transcribe(np.frombuffer(p.stdout,np.float32),None)
            accepted='' if result.rejected else result.text
            scored=score(item['text'],accepted)
            data['rows'].append({'id':item['id'],'n':scored.n,'s':scored.s,'d':scored.d,'i':scored.i,
                'errors':scored.errors,'wer':scored.wer,'rejected':result.rejected,'rule':result.reject_rule,
                'chars':item['chars'],'words':item['words'],'audio_ms':meta['audio_ms'],'stt_ms':result.stt_ms})
            save(out/'quality.json',data)
            print(json.dumps({'id':item['id'],'stt_done':len(data['rows'])}),flush=True)
    finally:engine.close()
    data['complete']=True
    for label,fn in [('all',lambda r:True),('short_le24',lambda r:r['chars']<=24),('long_gt24',lambda r:r['chars']>24)]:
        rows=[r for r in data['rows'] if fn(r)];n=sum(r['n'] for r in rows);errors=sum(r['errors'] for r in rows)
        data[label]={'samples':len(rows),'n':n,'errors':errors,'wer':errors/n if n else None,
                     'rejected':sum(bool(r['rejected']) for r in rows)}
    save(out/'quality.json',data)
    return data


def main(argv=None):
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--phase',choices=('synth','stt'),required=True)
    ap.add_argument('--replay',type=Path,required=True);ap.add_argument('--out',type=Path,required=True)
    ap.add_argument('--gpu',action='store_true');ap.add_argument('--go-ref',required=True)
    args=ap.parse_args(argv)
    corpus=json.loads(args.replay.read_text())['quality_corpus']
    if not args.gpu:
        print(json.dumps({'plan_only':True,'phase':args.phase,'n':len(corpus)}));return 0
    if len(corpus)!=23 or any(hashlib.sha256(r['text'].encode()).hexdigest()!=r['sha256'] for r in corpus):
        raise ValueError('corpus_pin')
    gpu_clear();guard()
    if args.phase=='synth':
        args.out.mkdir(mode=0o700,exist_ok=False)
        result=synthesize(corpus,args.out)
    else:result=asyncio.run(recognize(corpus,args.out))
    save(args.out/(args.phase+'-done.json'),{'complete':result['complete'],'replay_sha256':sha(args.replay),
        'go_ref':args.go_ref,'finished':datetime.now().astimezone().isoformat(),'pid':os.getpid()})
    return 0


if __name__=='__main__':raise SystemExit(main())

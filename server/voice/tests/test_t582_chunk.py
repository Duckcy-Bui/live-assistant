"""T5.82 CPU: Git fixture + splitter thật, backend/model giả, không GPU/API."""
import asyncio
import json
from pathlib import Path
from types import SimpleNamespace
import wave

import numpy as np
import pytest

from server.voice.spike import t582_chunk_replay as R
from server.voice.spike import t582_quality as Q
from server.voice.stt import SttResult


def stream(text):
    return [{'t_ms':100+i*10,'text':text[i:i+3]} for i in range(0,len(text),3)]


def test_pinned_runs_baseline_exact_and_no_missing_scored_cases():
    data=R.build()
    assert data['baseline_replayed_cases']==118 and len(data['rows'])==472
    assert data['baseline_max_error_ms']<1 and len(data['excluded'])==2
    assert all(r['saved_ms']==0 for r in data['rows'] if r['splitter_arm']=='comma25')
    assert all(r['estimated_text_to_segment_ms']>=0 for r in data['rows'])
    assert len(data['quality_corpus'])==23 and not data['runtime_changed'] and not data['gpu_measured']
    assert {r['source'] for r in data['rows']}=={'q8','run3'}
    assert any(r['saved_ms']>400 for r in data['rows'])
    for q in data['quality_corpus']:
        assert q['sha256']==R.sha(q['text'].encode())


def test_thresholds_are_not_interpolated_between_actual_deltas():
    ds=[{'t_ms':100,'text':'Đây là đoạn đủ dài, '},{'t_ms':500,'text':'và đây là ý kế tiếp. '}]
    a,b,c=(R.replay(ds,500,arm) for arm in ('comma25','comma20','comma15'))
    assert a['ready_ms']==b['ready_ms']==500 and c['ready_ms']==100
    assert c['reason']=='first_comma'


def test_phrase_cut_waits_for_complete_connector_and_keeps_code_intact():
    ds=[{'t_ms':100,'text':'Bạn mở phần cài đặt đ'},{'t_ms':200,'text':'ể đổi lại tên cửa sổ. '}]
    r=R.replay(ds,200,'phrase')
    assert r['reason']=='phrase_boundary' and r['ready_ms']==200 and r['raw']=='Bạn mở phần cài đặt'
    code='Bạn mở `phần cài đặt để đổi tên` rồi xem. '
    q=R.replay(stream(code),1000,'phrase')
    assert q['raw'].count('`')%2==0


def test_fake_synthesis_and_listenback_counts_rejected_and_no_transcript(tmp_path,monkeypatch):
    out=tmp_path/'audio';out.mkdir()
    corpus=[{'id':'a','text':'Câu thử ngắn.','chars':13,'words':3},
            {'id':'b','text':'Một câu khác cũng để thử.','chars':25,'words':6}]
    class Backend:
        def __init__(self,*a): pass
        def synth(self,*a): yield (np.ones(12000)*1000).astype('<i2').tobytes()
    generated=Q.synthesize(corpus,out,factory=Backend)
    assert generated['complete'] and len(generated['rows'])==2 and generated['warmup_synths']==0
    closed=[]
    class Model:
        def __init__(self,cfg): self.n=0
        async def transcribe(self,audio,prompt):
            assert prompt is None
            self.n+=1
            return SttResult(corpus[0]['text'] if self.n==1 else 'SECRET_NOT_LOGGED',500,1,-0.2,0,1,
                             None if self.n==1 else 'hallucination',reject_rule=None if self.n==1 else 'run')
        def close(self): closed.append(True)
    def ffmpeg(*a,**kw):return SimpleNamespace(stdout=np.zeros(8000,np.float32).tobytes())
    monkeypatch.setattr(Q.subprocess,'run',ffmpeg)
    result=asyncio.run(Q.recognize(corpus,out,factory=Model))
    assert closed==[True] and result['complete'] and result['all']['n']==9
    assert result['all']['errors']==6 and result['all']['rejected']==1
    assert 'SECRET_NOT_LOGGED' not in (out/'quality.json').read_text()


def test_gpu_busy_refuses_before_models(monkeypatch):
    monkeypatch.setattr(Q.subprocess,'run',lambda *a,**k:SimpleNamespace(stdout='123\n'))
    with pytest.raises(RuntimeError,match='gpu_busy'):Q.gpu_clear()

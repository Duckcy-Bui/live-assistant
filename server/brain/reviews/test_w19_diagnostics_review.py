"""Review W19: judge source cũ vs mới; không model, socket, key hoặc GPU."""
import ast
import asyncio
import json
import logging
import random
import subprocess
from dataclasses import replace
from types import SimpleNamespace

from server.voice import stt as S
from server.voice import usb_stt as U
from server.voice.config import SttConfig
from server.voice.spike import stt_profile_ab as B
from server.voice.wer import Item


def test_4000_cases_equal_five_tuple_before_diagnostics():
    old = subprocess.check_output(['git','show','74de9c6^:server/voice/stt.py'], text=True)
    node = next(n for n in ast.parse(old).body if isinstance(n, ast.FunctionDef) and n.name=='judge')
    namespace = dict(vars(S))
    exec(compile(ast.Module(body=[node], type_ignores=[]), 'judge_before_74de9c6', 'exec'), namespace)
    legacy = namespace['judge']
    rng = random.Random(1974)
    texts = ['', '...', 'Mở branch và PDF.', 'hãy đăng ký kênh', 'từ từ từ từ',
             'Markdown Word PDF DOCX Google Docs', 'một hai ba bốn năm sáu bảy tám',
             'NỘI_DUNG_KHÔNG_LOG_' + 'rịêng '*10]
    for _ in range(4000):
        cfg = replace(SttConfig(), min_audio_ms=rng.choice([200,300,500]),
                      avg_logprob_min=rng.choice([-1.,-.5]), max_words_per_s=rng.choice([7.,10.]))
        segs = [S.SegStat(rng.choice(texts),0,rng.choice([0.,.001,1.,3.]),
                  rng.choice([-1.001,-1.,-.999,-.5,0]),rng.choice([0.,.6,.601,1.]),
                  rng.choice([0.,2.4,2.401,4.])) for _ in range(rng.randrange(4))]
        ms=rng.choice([0,199,200,299,300,500,1000,3000]);prompt=rng.choice([None,'Markdown, Word, PDF, DOCX, Google Docs, heading.'])
        expected=legacy(segs,ms,cfg,prompt)
        assert S.judge(segs,ms,cfg,prompt)==expected
        assert S.judge_with_rule(segs,ms,cfg,prompt)[:5]==expected


def test_internal_diagnostics_log_only_codes_numbers_wire_unchanged(caplog):
    cfg=SttConfig();secret='NỘI_DUNG_RIÊNG_KHÔNG_ĐƯỢC_LOG'
    text,lp,ns,cr,reason,rule=S.judge_with_rule([S.SegStat(secret,0,3,-1.2,0,1)],3000,cfg,'PROMPT_RIÊNG')
    r=S.SttResult(text,3000,123,lp,ns,cr,reason,reject_rule=rule)
    event={'type':'user.utterance_rejected','turn':7,'reason':r.rejected,'audio_ms':r.audio_ms,
           'stt_ms':r.stt_ms,'stt_source':'full','commit_by':'silence',
           'stt_diagnostics':S.rejection_diagnostics(r,cfg),'text':secret,'prompt':'PROMPT_RIÊNG'}
    sent=[];p=U._Phien(None,None)
    async def gui(m):sent.append(m)
    p.gui=gui
    caplog.set_level(logging.INFO,logger=U.__name__)
    asyncio.run(p.emit(event))
    assert sent==[{'type':'rejected','turn':7,'reason':'low_confidence'}]
    records=[x for x in caplog.records if x.name==U.__name__ and x.getMessage().startswith('/stt rejected ')]
    assert len(records)==1
    data=json.loads(records[0].getMessage().removeprefix('/stt rejected '))
    codes={'reason':'low_confidence','rule':'avg_logprob','stt_source':'full','commit_by':'silence'}
    assert {k:data[k] for k in codes}==codes
    assert all(type(v) in (int,float) for k,v in data.items() if k not in codes)
    assert secret not in caplog.text and 'PROMPT_RIÊNG' not in caplog.text
    # Tắt logger không làm đổi wire hoặc kết quả judge.
    sent.clear();caplog.clear();caplog.set_level(logging.WARNING,logger=U.__name__)
    asyncio.run(p.emit(event))
    assert sent==[{'type':'rejected','turn':7,'reason':'low_confidence'}]
    assert not caplog.records


def test_harness_error_no_transcript_and_stops_after_first_decode_error(tmp_path,monkeypatch):
    calls=[]
    class Fake:
        def __init__(self,cfg):self.cfg=cfg
        async def transcribe(self,audio,prompt):
            calls.append('decode')
            if len(calls)>1:raise S.SttError('PRIVATE_TRANSCRIPT PRIVATE_PROMPT',kind='timeout')
            return S.SttResult('fixture',3000,1,0,0,1)
        def close(self):calls.append('close')
    monkeypatch.setattr(B,'Stt',Fake);monkeypatch.setattr(B,'decode',lambda _:None)
    path=tmp_path/'result.json'
    rc=asyncio.run(B.run({'current_prompts':{'code':'public-fixture'}},
                         [('g2',Item('W19','code','PRIVATE_REFERENCE'),None)],path,1))
    data=json.loads(path.read_text())
    assert rc==1 and data['complete'] is False and data['error']=='timeout'
    assert data['rows']==[] and calls==['decode','decode','close']
    assert 'PRIVATE_' not in path.read_text()

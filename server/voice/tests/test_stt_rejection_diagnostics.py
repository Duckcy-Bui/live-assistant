"""Luật từ chối: thứ tự/ngưỡng cũ, mã con và log không chứa chữ. CPU, model giả."""
import json
from types import SimpleNamespace

import numpy as np
import pytest

from server.voice.config import SttConfig
from server.voice.stt import SegStat, Stt, judge, judge_with_rule, rejection_diagnostics


def seg(text='Mở tài liệu này.', lp=-0.2, ns=0.0, cr=1.0):
    return SegStat(text, 0, 3, lp, ns, cr)


@pytest.mark.parametrize('segments,ms,prompt,reason,rule', [
    ([], 200, None, 'too_short', 'min_audio'),
    ([], 3000, None, 'empty', 'empty_segments'),
    ([seg()], 200, None, 'too_short', 'min_audio'),
    ([seg(' ... ')], 3000, None, 'empty', 'empty_text'),
    ([seg(lp=-1.1, ns=0.7, cr=3)], 3000, None, 'no_speech', 'no_speech_logprob'),
    ([seg('một hai ba bốn năm sáu bảy tám', cr=3)], 1000, None, 'hallucination', 'wps'),
    ([seg('Hãy đăng ký kênh', cr=3)], 3000, None, 'hallucination', 'cr'),
    ([seg('Hãy đăng ký kênh')], 3000, None, 'hallucination', 'phrase'),
    ([seg('từ từ từ từ')], 3000, 'từ từ từ từ từ', 'hallucination', 'run'),
    ([seg('Markdown Word PDF DOCX Google Docs')], 3000,
     'Markdown, Word, PDF, DOCX, Google Docs, heading.', 'hallucination', 'echo'),
    ([seg(lp=-1.001)], 3000, None, 'low_confidence', 'avg_logprob'),
    ([seg(lp=-1, ns=0.6, cr=2.4)], 3000, None, None, None),
    ([seg('một hai ba bốn năm sáu bảy')], 1000, None, None, None),
])
def test_rule_and_legacy_contract(segments, ms, prompt, reason, rule):
    detailed = judge_with_rule(segments, ms, SttConfig(), prompt)
    assert detailed[4:] == (reason, rule)
    assert judge(segments, ms, SttConfig(), prompt) == detailed[:5]


@pytest.mark.parametrize('ms,segments,expected', [(200, [], 'min_audio'),
    (3000, [seg('NỘI_DUNG_RIÊNG thử dữ liệu.', lp=-1.3)], 'avg_logprob')])
def test_transcribe_carries_rule_without_logging_text(ms, segments, expected, caplog):
    class Model:
        def transcribe(self, _audio, **_kw):
            return iter(SimpleNamespace(**vars(s)) for s in segments), None
    cfg = SttConfig()
    stt = Stt(cfg, model=Model())
    try:
        r = stt.transcribe_sync(np.zeros(ms * 16, np.float32), 'PROMPT_RIÊNG')
    finally:
        stt.close()
    assert r.reject_rule == expected
    d = rejection_diagnostics(r, cfg)
    assert d['rule'] == expected
    assert d['avg_logprob_min'] == -1 and d['max_words_per_s'] == 7
    assert all(isinstance(v, (int, float)) for k, v in d.items() if k != 'rule')
    assert 'NỘI_DUNG_RIÊNG' not in json.dumps(d, ensure_ascii=False) + caplog.text
    assert 'PROMPT_RIÊNG' not in json.dumps(d, ensure_ascii=False) + caplog.text

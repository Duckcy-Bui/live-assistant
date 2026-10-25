"""Ứng viên glossary: CPU, âm số tổng hợp + model giả, không âm owner/model/GPU/API."""
from dataclasses import replace
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from server.voice import stt as S
from server.voice.config import SttConfig
from server.voice.usb_stt import load_prompts
from server.voice.wer import load_tsv, normalize

ROOT = Path(__file__).resolve().parents[3]
CANDIDATE = ROOT / 'docs/spike/nestwidget-prompt-candidate-20261025.json'
EXPECTED = {'NestWidget','AI Generation','Brief','Brand Context','Shot','Canvas','Clip versions',
            'Merge','Enhance','Video workflow','UGC','Shopify','Widget shoppable','Instagram','Assistant','Outfy'}


def candidate():
    return json.loads(CANDIDATE.read_text())


def contains(text, term):
    words, sub = normalize(text), normalize(term)
    return any(words[i:i+len(sub)] == sub for i in range(len(words)-len(sub)+1))


def test_exact_public_glossary_case_bindings_and_input_pins():
    d = candidate()
    assert d['status'] == 'PROPOSAL_CPU_ONLY' and d['runtime_enabled'] is False
    assert d['owner_wer_measured'] is False and d['profile_id'] == 'nestwidget'
    assert len(d['glossary']) == 16 and {r['term'] for r in d['glossary']} == EXPECTED
    assert len({r['term_id'] for r in d['glossary']}) == 16
    items = load_tsv(ROOT / 'docs/spec/g2-wer-script.tsv')
    nest = [it for it in items if it.profile == 'nestwidget']
    assert len(items) == 30 and sum(len(normalize(it.reference)) for it in items) == 379
    assert len(nest) == 8 and sum(len(normalize(it.reference)) for it in nest) == 102
    for row in d['glossary']:
        assert row['reference_ids'] == [it.id for it in nest if contains(it.reference, row['term'])]
        assert row['reference_ids'] and contains(d['initial_prompt'], row['term'])
    assert d['initial_prompt'] == ', '.join(row['term'] for row in d['glossary']) + '.'
    for field, rel in [('reference_sha256','docs/spec/g2-wer-script.tsv'),
                       ('baseline_manifest_sha256','profiles/manifest.toml')]:
        assert d[field] == hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()


class Scripted:
    def __init__(self, text): self.text, self.calls = text, []
    def transcribe(self, audio, **kwargs):
        self.calls.append(kwargs)
        assert audio.shape == (64000,) and audio.dtype == np.float32
        return [SimpleNamespace(text=self.text, start=0.0, end=4.0, avg_logprob=-0.2,
                                no_speech_prob=0.0, compression_ratio=1.0)], None


@pytest.fixture(autouse=True)
def forbid_real_model(monkeypatch):
    def blocked(*a, **k): pytest.fail('Không được nạp Whisper/model thật')
    monkeypatch.setattr(S, 'get_model', blocked)


@pytest.mark.parametrize('arm', ['baseline','expanded_prompt','expanded_prompt_hotwords'])
def test_actual_stt_forwards_profile_prompt_and_hotwords_on_eight_synthetic_cases(arm):
    d = candidate()
    prompts, _ = load_prompts(ROOT / 'profiles/manifest.toml')
    prompt = prompts['nestwidget'] if arm == 'baseline' else d['initial_prompt']
    cfg = replace(SttConfig(), hotwords=arm == 'expanded_prompt_hotwords')
    for it in load_tsv(ROOT / 'docs/spec/g2-wer-script.tsv'):
        if it.profile != 'nestwidget': continue
        model = Scripted(it.reference)
        engine = S.Stt(cfg, model=model)
        try:
            result = engine.transcribe_sync(np.zeros(64000, np.float32), prompt)
        finally:
            engine.close()
        kw = model.calls[0]
        assert kw['initial_prompt'] == prompt and result.rejected is None
        assert kw['condition_on_previous_text'] is False and kw['temperature'] == (0.0,)
        assert kw['language'] == 'vi' and kw['beam_size'] == 5
        assert ('hotwords' in kw) == (arm == 'expanded_prompt_hotwords')
        if 'hotwords' in kw: assert kw['hotwords'] == d['initial_prompt']


@pytest.mark.parametrize('kind', ['echo','hallucination','low_confidence'])
def test_expansion_does_not_weaken_judge(kind):
    prompt = candidate()['initial_prompt']
    text = prompt if kind == 'echo' else 'Hãy đăng ký kênh.' if kind == 'hallucination' else 'Câu tổng hợp.'
    segment = S.SegStat(text, 0, 20, -1.2 if kind == 'low_confidence' else -0.2, 0, 1)
    result = S.judge_with_rule([segment], 20000, SttConfig(), prompt)
    assert result[4:] == {'echo': ('hallucination','echo'),
                          'hallucination': ('hallucination','phrase'),
                          'low_confidence': ('low_confidence','avg_logprob')}[kind]


def test_runtime_default_and_profiles_stay_at_baseline():
    prompts, _ = load_prompts(ROOT / 'profiles/manifest.toml')
    assert prompts['nestwidget'] == 'NestWidget, Brand Context, Outfy, Shot.'
    assert candidate()['initial_prompt'] != prompts['nestwidget']
    cfg = SttConfig()
    assert cfg.hotwords is False and cfg.shared_lock is False and cfg.local_files_only is True
    assert candidate()['fixed_for_next_measurement']['stt_hint_ms'] == 0

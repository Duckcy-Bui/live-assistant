"""A/B CPU: mẫu cố định, điểm rejected và không nạp model nếu chưa --gpu."""
import json

import pytest

from server.voice.spike import stt_profile_ab as B
from server.voice.stt import SttResult
from server.voice.wer import Item


def test_rejected_counts_all_missing_words_and_terms():
    item = Item('S01', 'code', 'Kiểm tra branch và WebSocket.')
    r = SttResult(item.reference, 3000, 500, -1.2, 0, 1, 'low_confidence', reject_rule='avg_logprob')
    row = B.measure(item, r)
    assert row['raw_errors'] == 0 and row['errors'] == row['d'] == row['n'] == 5
    assert row['missed'] == ['branch', 'websocket']
    assert item.reference not in json.dumps(row, ensure_ascii=False)
    summary = B.summarize([{'arm': 'current', **row}])['current']
    assert summary['wer'] == 1 and summary['raw_wer'] == 0
    assert summary['rejected'] == {'low_confidence/avg_logprob': 1}


def test_plan_pins_all_public_fixtures_and_prompt_arms():
    manifest, files = B.plan()
    assert len(files) == len(manifest['audio_sha256']) == 60
    assert {item.id for _, item, _ in files} == {f'W{i:02d}' for i in range(1, 31)}
    assert all(len(h) == 64 for h in manifest['audio_sha256'].values())
    for profile, prompt in manifest['current_prompts'].items():
        for arm in B.ARMS:
            cfg, got = B.arm_config(arm, profile, manifest['current_prompts'])
            assert cfg.local_files_only and cfg.beam_size == 5
            assert cfg.hotwords == arm.endswith('_hotwords')
            assert got == (B.SHORT.get(profile, prompt) if arm.startswith('short') else prompt)
    with pytest.raises(ValueError):
        B.arm_config('unknown', 'code', manifest['current_prompts'])


def test_plan_only_never_loads_model(monkeypatch, capsys):
    def blocked(*_a, **_kw):
        pytest.fail('GPU/model không được nạp khi chỉ in plan')
    monkeypatch.setattr(B, 'Stt', blocked)
    assert B.main([]) == 0
    assert json.loads(capsys.readouterr().out)['decodes'] == 240


def test_runner_fake_model_rotates_arms_keeps_score_and_completes(tmp_path, monkeypatch):
    import asyncio
    monkeypatch.setenv('HF_HUB_OFFLINE', '1')
    monkeypatch.setenv('TRANSFORMERS_OFFLINE', '1')
    calls = []
    class Fake:
        def __init__(self, cfg):
            self.cfg = cfg
        async def transcribe(self, _audio, prompt):
            calls.append((prompt, self.cfg.hotwords))
            return SttResult('Kiểm tra branch.', 3000, 500, -0.2, 0, 1)
        def close(self):
            calls.append('close')
    monkeypatch.setattr(B, 'Stt', Fake)
    monkeypatch.setattr(B, 'decode', lambda _: None)
    manifest = {'current_prompts': {'code': 'branch.'}}
    item = Item('S01', 'code', 'Kiểm tra branch.')
    out = tmp_path / 'out.json'
    assert asyncio.run(B.run(manifest, [('g2', item, None)], out, 2)) == 0
    d = json.loads(out.read_text())
    assert d['complete'] and len(d['rows']) == 8 and calls[-1] == 'close'
    assert d['expected_scored_decodes'] == d['scored_decodes'] == 8
    assert d['warmup_decodes'] == 1 and d['total_decodes'] == 9
    assert d['stratified_summary']['source']['g2']['current']['samples'] == 2
    assert d['stratified_summary']['profile']['code']['short']['wer'] == 0
    assert [r['arm'] for r in d['rows'][:4]] == list(B.ARMS)
    assert d['rows'][4]['arm'] == 'current_hotwords'
    assert all(s['wer'] == 0 and s['samples'] == 2 for s in d['summary'].values())
    assert item.reference not in out.read_text()

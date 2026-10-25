"""Q6 multiarm: CPU fake, chỉ âm tổng hợp trong tmp_path."""
import asyncio
import json

import numpy as np
import pytest

from server.voice.cap_audio import AudioStore, digest, settings
from server.voice.config import CableRecordingConfig, SttConfig
from server.voice.spike import q6_multi_replay as Q
from server.voice.stt import SttResult, SttError
from server.voice.wer import Item


@pytest.fixture
def setup(tmp_path):
    cfg = SttConfig()
    prompts = {'code': 'Python, branch.'}
    store = AudioStore(CableRecordingConfig(enabled=True, owner_q6_approved=True,
                        directory=str(tmp_path / 'audio')), create=True)
    items = [Item('W01', 'code', 'Python branch'), Item('W02', 'code', 'Python branch')]
    for it in items:
        store.save(np.ones(8000, np.float32) * 0.1,
                   {'case_id': it.id, 'profile': it.profile, 'stt_audio_ms': 400,
                    'stt_source': 'early', 'commit_by': 'key', 'reason': None,
                    'prompt_sha256': digest(prompts['code']), 'settings_sha256': digest(settings(cfg))})
    yield store, cfg, prompts, items, tmp_path / 'result.json'
    store.close()


def test_four_arms_checkpoint_before_delete_and_no_transcript(setup):
    store, cfg, prompts, items, out = setup
    calls = []
    closed = []
    class Engine:
        def __init__(self, cfg): self.cfg = cfg
        async def transcribe(self, audio, prompt):
            calls.append((self.cfg.hotwords, prompt))
            assert len(store.records()) == (2 if len(calls) <= 4 else 1)
            return SttResult('SECRET_OWNER_SENTINEL', 500, 1, -0.1, 0.0, 1.0)
        def close(self): closed.append(True)
    data = {'rows': [], 'audio_metrics': [], 'deleted_cases': []}
    real_delete = store.delete
    def delete(name):
        saved = json.loads(out.read_text())
        assert len(saved['rows']) in (4, 8)
        real_delete(name)
    store.delete = delete
    asyncio.run(Q.replay(store, cfg, prompts, items, ['Python', 'branch'], out, data, factory=Engine))
    assert closed == [True] and store.records() == []
    assert len(calls) == 8 and sum(h for h, p in calls) == 2
    assert sum(p is None for h, p in calls) == 2
    assert cfg.hotwords is False and data['deleted_cases'] == ['W01', 'W02']
    assert 'SECRET_OWNER_SENTINEL' not in out.read_text()
    assert {a: data['summary'][a]['overall']['n'] for a in Q.ARMS} == dict.fromkeys(Q.ARMS, 4)


def test_mid_case_failure_keeps_current_and_unprocessed_audio(setup):
    store, cfg, prompts, items, out = setup
    calls, closed = [], []
    class Engine:
        def __init__(self, cfg): self.cfg = cfg
        async def transcribe(self, audio, prompt):
            calls.append(True)
            if len(calls) == 6: raise SttError('fake failure', 'other')
            return SttResult('', 500, 1, -1, 1, 1, 'empty')
        def close(self): closed.append(True)
    data = {'rows': [], 'audio_metrics': [], 'deleted_cases': []}
    with pytest.raises(SttError):
        asyncio.run(Q.replay(store, cfg, prompts, items, [], out, data, factory=Engine))
    assert data['deleted_cases'] == ['W01'] and len(store.records()) == 1
    assert store.load(store.records()[0])[1]['case_id'] == 'W02'
    assert closed == [True] and len(data['rows']) == 5


def test_changed_prompt_blocks_before_factory_and_keeps_audio(setup):
    store, cfg, prompts, items, out = setup
    from server.voice.cap_audio import RecordingError
    def forbidden(cfg): raise AssertionError('must not load model')
    with pytest.raises(RecordingError):
        asyncio.run(Q.replay(store, cfg, {'code': 'changed'}, items, [], out,
                            {'rows': [], 'audio_metrics': [], 'deleted_cases': []}, factory=forbidden))
    assert len(store.records()) == 2 and not out.exists()


def test_rejected_counts_all_words_and_term_names_only_from_reference():
    item = Item('W19', 'code', 'Python branch')
    row = Q.measured(item, '', ['Python', 'branch', 'UNUSED_SENTINEL'])
    assert row['n'] == row['d'] == 2 and row['errors'] == 2
    assert 'UNUSED_SENTINEL' not in json.dumps(row)


def test_missing_gpu_go_fails_before_filesystem():
    with pytest.raises(SystemExit):
        Q.main(['--directory', '/no', '--config', '/no', '--manifest', '/no', '--reference', '/no',
                '--raw', '/no', '--audio-manifest', '/no', '--out', '/no'])

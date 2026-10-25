"""Q6: test kho WAV/cleanup/replay trong tmp_path, không âm owner/GPU/mạng."""
import asyncio
import json
import os
import stat
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
from server.voice.tests.wait_helpers import TEST_WAIT_S, completed

from server.voice.cap_audio import AudioStore, CableRecorder, RecordingError, digest, settings
from server.voice.config import CableRecordingConfig, SttConfig, VoiceConfig, VoiceConfigError
from server.voice.spike import cap_audio_replay as R
from server.voice.stt import SttResult

NOW = 1792850000.0
AUDIO = np.array([-1, -0.5, 0, 0.5, 32767 / 32768] * 1600, np.float32)
PROMPTS = {'code': 'Python, branch.'}


def config(tmp_path, **kw):
    return CableRecordingConfig(enabled=True, owner_q6_approved=True, directory=str(tmp_path / 'private'), **kw)


def meta(**kw):
    return {'case_id': 'W19', 'profile': 'code', 'turn': 19, 'stt_audio_ms': 300,
            'stt_source': 'early', 'commit_by': 'key', 'reason': 'hallucination',
            'prompt_sha256': digest(PROMPTS['code']), 'settings_sha256': digest(settings(SttConfig())),
            'text': 'OWNER_SENTINEL', 'prompt': 'PROMPT_SENTINEL', 'token': 'KEY_SENTINEL', **kw}


def test_default_and_partial_gate_do_not_touch_disk(tmp_path, monkeypatch):
    cfg = VoiceConfig.from_dict({})
    assert not cfg.cable_recording.active and cfg.cable_recording.directory == ''
    for flags in ({}, {'enabled': True}, {'owner_q6_approved': True}):
        rc = CableRecorder(CableRecordingConfig(directory=str(tmp_path / 'absent'), **flags))
        async def go():
            await rc.start()
            assert not await rc.save(AUDIO, meta())
            await rc.close()
        asyncio.run(go())
        assert not (tmp_path / 'absent').exists()


@pytest.mark.parametrize('kw', [{'retention_days': True}, {'retention_days': 0}, {'retention_days': 8},
    {'retention_days': 1.5}, {'enabled': 'false'}, {'owner_q6_approved': 1}, {'directory': 'relative'}])
def test_bad_config_fails_closed(kw):
    with pytest.raises(VoiceConfigError):
        CableRecordingConfig(**kw)


def test_config_nested_toml_flags_stay_off_until_q6(tmp_path):
    c = VoiceConfig.from_toml({'voice': {'cable_recording': {'enabled': True, 'directory': str(tmp_path / 'p')}}})
    assert c.cable_recording.enabled and not c.cable_recording.active
    with pytest.raises(VoiceConfigError):
        CableRecordingConfig(enabled=True, owner_q6_approved=True)


def test_pcm_exact_permissions_metadata_and_no_overwrite(tmp_path, monkeypatch):
    store = AudioStore(config(tmp_path), create=True, clock=lambda: NOW)
    try:
        stem = store.save(AUDIO, meta())
        assert stat.S_IMODE(os.stat(tmp_path / 'private').st_mode) == 0o700
        assert {stat.S_IMODE(p.stat().st_mode) for p in (tmp_path / 'private').iterdir()} == {0o600}
        audio, m = store.load(stem)
        assert np.array_equal(audio, AUDIO) and m['stt_audio_ms'] < len(audio) / 16
        assert m['reason'] == 'hallucination' and m['case_id'] == 'W19'
        raw = (tmp_path / 'private' / (stem + '.json')).read_text()
        assert all(x not in raw for x in ('OWNER_SENTINEL', 'PROMPT_SENTINEL', 'KEY_SENTINEL'))
        before = (tmp_path / 'private' / (stem + '.wav')).read_bytes()
        from server.voice import cap_audio as C
        monkeypatch.setattr(C.uuid, 'uuid4', lambda: SimpleNamespace(hex=stem.rsplit('-', 1)[-1]))
        with pytest.raises(RecordingError):
            store.save(AUDIO * 0, meta())
        assert (tmp_path / 'private' / (stem + '.wav')).read_bytes() == before
    finally:
        store.close()


@pytest.mark.parametrize('kind', ['symlink_dir', 'symlink_parent', 'loose_dir'])
def test_bad_directory_never_follows_or_chmods(tmp_path, kind):
    actual = tmp_path / 'actual';actual.mkdir(mode=0o700)
    link = tmp_path / 'link'
    if kind == 'loose_dir':
        actual.chmod(0o755); target=actual
    else:
        link.symlink_to(actual, target_is_directory=True)
        target=link if kind == 'symlink_dir' else link / 'child'
    with pytest.raises(RecordingError):
        AudioStore(CableRecordingConfig(directory=str(target)), create=True)
    assert not list(actual.iterdir())
    assert stat.S_IMODE(actual.stat().st_mode) == (0o755 if kind == 'loose_dir' else 0o700)


@pytest.mark.parametrize('kind', ['hardlink', 'symlink', 'loose', 'fifo'])
def test_bad_file_not_loaded_or_deleted(tmp_path, kind):
    now=[NOW]
    store=AudioStore(config(tmp_path, retention_days=1), create=True, clock=lambda: now[0])
    try:
        stem=store.save(AUDIO,meta()); path=tmp_path/'private'/(stem+'.wav')
        outside=tmp_path/'outside';outside.write_bytes(b'keep')
        if kind=='hardlink':
            os.link(path, tmp_path/'other')
        elif kind=='symlink':
            path.unlink();path.symlink_to(outside)
        elif kind=='loose':
            path.chmod(0o644)
        else:
            path.unlink();os.mkfifo(path,0o600)
        with pytest.raises(RecordingError):
            store.load(stem)
        now[0]+=86401;store.cleanup()
        assert path.exists() and outside.read_bytes()==b'keep'
    finally:store.close()


def test_retention_uses_fixed_deadline_not_mtime_or_later_config(tmp_path):
    now=[NOW];cfg=config(tmp_path,retention_days=1)
    store=AudioStore(cfg,create=True,clock=lambda:now[0]);stem=store.save(AUDIO,meta());store.close()
    root=tmp_path/'private';foreign=root/'unrelated.txt';foreign.write_text('keep')
    for p in root.glob('cap-*'):os.utime(p,(NOW+999999,NOW+999999))
    now[0]+=86401
    store=AudioStore(replace(cfg,enabled=False,retention_days=7),clock=lambda:now[0])
    try:
        assert store.records()==[] and list(root.iterdir())==[foreign]
    finally:store.close()


@pytest.mark.parametrize('audio', [np.zeros((2,2)), np.array([np.nan]), np.zeros(0), np.zeros(120*16000+1)])
def test_bad_or_oversize_audio_saves_nothing(tmp_path,audio):
    store=AudioStore(config(tmp_path),create=True)
    try:
        with pytest.raises(RecordingError):store.save(audio,meta())
        assert not list((tmp_path/'private').iterdir())
    finally:store.close()


def test_inventory_and_cleanup_never_load_model(tmp_path, monkeypatch, capsys):
    cfg=config(tmp_path);store=AudioStore(cfg,create=True);store.save(AUDIO,meta());store.close()
    async def nope(*a,**kw):pytest.fail('model forbidden')
    monkeypatch.setattr(R,'analyze',nope)
    assert R.main(['--directory',cfg.directory])==0
    assert json.loads(capsys.readouterr().out)=={'records':1,'model_loaded':False}
    assert R.main(['--directory',cfg.directory,'--cleanup-only'])==0
    with pytest.raises(SystemExit):R.main(['--directory',cfg.directory,'--analyze'])


def test_replay_success_deletes_audio_and_never_returns_text(tmp_path):
    store=AudioStore(config(tmp_path),create=True);store.save(AUDIO,meta())
    class Fake:
        def __init__(self,cfg):assert cfg.local_files_only
        async def transcribe(self,audio,prompt):
            assert np.array_equal(audio,AUDIO) and prompt==PROMPTS['code']
            return SttResult('OWNER_SENTINEL',500,25,-1.2,0,1,'low_confidence',reject_rule='avg_logprob')
        def close(self):pass
    try:
        rows=asyncio.run(R.analyze(store,PROMPTS,SttConfig(),factory=Fake))
        assert rows[0]['case_id']=='W19' and rows[0]['rejected']=='low_confidence'
        assert 'OWNER_SENTINEL' not in json.dumps(rows)
        assert not list((tmp_path/'private').iterdir())
    finally:store.close()


def test_replay_prompt_changed_blocks_before_model_and_keeps_files(tmp_path):
    store=AudioStore(config(tmp_path),create=True);store.save(AUDIO,meta())
    def forbidden(*a,**kw):pytest.fail('model before pin check')
    try:
        with pytest.raises(RecordingError,match='prompt_changed'):
            asyncio.run(R.analyze(store,{'code':'changed'},SttConfig(),factory=forbidden))
        assert len(list((tmp_path/'private').iterdir()))==2
    finally:store.close()


def test_periodic_cleanup_runs_with_recording_off_and_preserves_foreign(tmp_path,monkeypatch):
    from server.voice import cap_audio as C
    monkeypatch.setattr(C,'CLEANUP_INTERVAL_S',.01)
    async def go():
        cfg=config(tmp_path,retention_days=1);r=CableRecorder(cfg);await r.start()
        await r.save(AUDIO,meta());r.cfg.enabled=False
        r.store.clock=lambda: __import__('time').time()+86401
        foreign=tmp_path/'private'/'foreign';foreign.write_text('keep')
        cleaned=asyncio.Event();loop=asyncio.get_running_loop();original=r.store.cleanup
        def cleanup():
            original();loop.call_soon_threadsafe(cleaned.set)
        monkeypatch.setattr(r.store,'cleanup',cleanup)
        try:
            await completed(cleaned.wait())
            assert list((tmp_path/'private').iterdir())==[foreign]
        finally:await r.close()
    asyncio.run(go())


def test_write_metadata_failure_rolls_back_only_new_wav(tmp_path,monkeypatch):
    store=AudioStore(config(tmp_path),create=True)
    original=store._write_new
    def fail(name,data):
        if name.endswith('.json'):raise OSError('PRIVATE_ERROR')
        return original(name,data)
    monkeypatch.setattr(store,'_write_new',fail)
    try:
        with pytest.raises(RecordingError,match='write_failed'):
            store.save(AUDIO,meta())
        assert not list((tmp_path/'private').iterdir())
    finally:store.close()


def test_failed_replay_keeps_unprocessed_but_deletes_successful_cases(tmp_path):
    from server.voice.stt import SttError
    store=AudioStore(config(tmp_path),create=True)
    store.save(AUDIO,meta(case_id='W18'));store.save(AUDIO,meta())
    class Fake:
        def __init__(self,cfg):self.n=0
        async def transcribe(self,*a):
            self.n+=1
            if self.n==2:raise SttError('PRIVATE_ERROR','timeout')
            return SttResult('PRIVATE_TEXT',500,25,-.2,0,1)
        def close(self):pass
    try:
        with pytest.raises(SttError):asyncio.run(R.analyze(store,PROMPTS,SttConfig(),factory=Fake))
        assert len(store.records())==1 and len(list((tmp_path/'private').iterdir()))==2
    finally:store.close()


def test_cancel_start_closes_store_opened_in_thread(tmp_path,monkeypatch):
    import threading
    from server.voice import cap_audio as C
    began=threading.Event();release=threading.Event();closed=[]
    class FakeStore:
        def __init__(self,*a,**kw):began.set();release.wait(TEST_WAIT_S)
        def close(self):closed.append(True)
    monkeypatch.setattr(C,'AudioStore',FakeStore)
    async def go():
        recorder=CableRecorder(config(tmp_path));task=asyncio.create_task(recorder.start())
        assert await asyncio.to_thread(began.wait,TEST_WAIT_S)
        task.cancel();release.set()
        with pytest.raises(asyncio.CancelledError):await task
        assert closed==[True] and recorder.store is None
    asyncio.run(go())


def test_cancel_save_drains_thread_before_close_fd(tmp_path,monkeypatch):
    import threading
    import contextlib
    began=threading.Event();release=threading.Event()
    async def go():
        recorder=CableRecorder(config(tmp_path));await recorder.start();store=recorder.store
        original=store.save
        def slow(*a):
            began.set();release.wait(TEST_WAIT_S)
            assert store.fd is not None
            return original(*a)
        monkeypatch.setattr(store,'save',slow)
        task=asyncio.create_task(recorder.save(AUDIO,meta()))
        assert await asyncio.to_thread(began.wait,TEST_WAIT_S)
        task.cancel();closing=asyncio.create_task(recorder.close());await asyncio.sleep(0)
        assert not closing.done()
        release.set()
        with contextlib.suppress(asyncio.CancelledError):await task
        await closing
        assert store.fd is None and len(list((tmp_path/'private').iterdir()))==2
    asyncio.run(go())


def test_directory_permissions_changed_after_open_block_all_io(tmp_path):
    store=AudioStore(config(tmp_path),create=True);stem=store.save(AUDIO,meta())
    root=tmp_path/'private';original={p.name:p.read_bytes() for p in root.iterdir()}
    root.chmod(0o755)
    try:
        for op in (lambda:store.save(AUDIO,meta(case_id='W20')),lambda:store.load(stem),store.cleanup):
            with pytest.raises(RecordingError,match='directory_permissions'):op()
        assert {p.name:p.read_bytes() for p in root.iterdir()}==original
    finally:store.close()


def test_repeated_cancel_save_and_close_never_close_before_thread_finished(tmp_path,monkeypatch):
    import threading
    began=threading.Event();release=threading.Event();finished=threading.Event();events=[]
    async def go():
        rc=CableRecorder(config(tmp_path));await rc.start();store=rc.store
        original_save,original_close=store.save,store.close
        def slow(*a):
            began.set();assert release.wait(TEST_WAIT_S)
            try:
                events.append(('thread_resumed_open',store.fd is not None))
                return original_save(*a)
            finally:finished.set()
        def close():
            events.append(('close_before_thread_finished',not finished.is_set()))
            original_close()
        monkeypatch.setattr(store,'save',slow);monkeypatch.setattr(store,'close',close)
        task=asyncio.create_task(rc.save(AUDIO,meta()))
        assert await asyncio.to_thread(began.wait,TEST_WAIT_S)
        for _ in range(3):task.cancel();await asyncio.sleep(0)
        closing=asyncio.create_task(rc.close());await asyncio.sleep(0)
        for _ in range(2):closing.cancel();await asyncio.sleep(0)
        assert not task.done() and not closing.done() and store.fd is not None
        release.set()
        for t in (task,closing):
            with pytest.raises(asyncio.CancelledError):await t
        assert events==[('thread_resumed_open',True),('close_before_thread_finished',False)]
        assert store.fd is None
    asyncio.run(go())


def test_repeated_cancel_start_closes_late_result(tmp_path,monkeypatch):
    import threading
    from server.voice import cap_audio as C
    began=threading.Event();release=threading.Event();opened=[];closed=[]
    class Store:
        def __init__(self,*a,**kw):
            began.set();assert release.wait(TEST_WAIT_S);opened.append(self)
        def close(self):closed.append(self)
    monkeypatch.setattr(C,'AudioStore',Store)
    async def go():
        rc=CableRecorder(config(tmp_path));task=asyncio.create_task(rc.start())
        assert await asyncio.to_thread(began.wait,TEST_WAIT_S)
        for _ in range(3):task.cancel();await asyncio.sleep(0)
        assert not task.done()
        release.set()
        with pytest.raises(asyncio.CancelledError):await task
        assert len(opened)==len(closed)==1 and opened==closed and rc.store is None
    asyncio.run(go())

"""Regression after hook fixes on db9077e: CPU/fake, no socket/model/token IO."""
import asyncio
from unittest.mock import patch
import pytest
from fastapi.testclient import TestClient
from server.app.__main__ import usb_stt_khoi_dong
from server.app.fakes import fake_factories
from server.app.ws import AppConfig, create_app
from server.voice import usb_stt as U, stt
from server.voice.config import VoiceConfig


def app_with(start):
    return create_app(AppConfig(web_dir=None, fixtures_dir=None, usb_stt_start=start, usb_stt_port=8771), *fake_factories())


def test_disabled_does_not_call_voice_or_token():
    with patch.object(U, 'start_usb_stt', side_effect=AssertionError('must not start')):
        assert usb_stt_khoi_dong({}, 8770) is None
        assert usb_stt_khoi_dong({'app': {'usb_stt': {'enabled': False}}}, 8770) is None


def test_default_hook_to_actual_starter_binds_loopback_and_stops_same_task():
    import uvicorn
    seen=[]
    class Server:
        def __init__(self,cfg):
            seen.append(cfg);self.started=False;self.should_exit=False;self.ended=False
            seen.append(self)
        async def serve(self):
            self.started=True
            while not self.should_exit:await asyncio.sleep(0)
            self.ended=True
    async def run():
        fn,port=usb_stt_khoi_dong({'app': {'usb_stt': {'enabled': True, 'host':'0.0.0.0'}}},8770)
        assert port==8771
        with patch.object(U,'ensure_token',return_value='fixture-token-only-01234567890123456789'), patch.object(U,'load_prompts',return_value=({'chung':'fixture'},'chung')), patch.object(uvicorn,'Server',Server):
            app=app_with(fn)
            async with app.router.lifespan_context(app):
                assert app.state.hub.usb_stt_on
                assert seen[0].host=='127.0.0.1' and seen[0].port==8771
            assert seen[1].ended and not app.state.hub.usb_stt_on
    asyncio.run(run())


def test_stt_wrappers_reuse_process_model_cache_without_model_load():
    cfg=VoiceConfig();key=(cfg.stt.model,cfg.stt.device,cfg.stt.compute_type);sentinel=object()
    with patch.dict(stt._models,{key:sentinel},clear=True), patch.object(stt,'preload_cuda_libs',side_effect=AssertionError('no GPU')):
        normal=stt.Stt(cfg.stt)
        usb=U.UsbStt(cfg,token='fixture',prompts={}).stt_factory(cfg)
        try:assert normal.model is usb.model is sentinel
        finally:
            normal.pool.shutdown(wait=True);usb.pool.shutdown(wait=True)


def test_exception_text_never_reaches_log_or_health(caplog):
    secret='FIXTURE_SECRET_DO_NOT_LOG'
    for stage in ['start','stop']:
        async def start():
            if stage=='start':raise OSError(secret)
            async def stop():raise RuntimeError(secret)
            return stop
        app=app_with(start);events=[]
        with patch.object(app.state.hub,'health',side_effect=lambda *a,**kw:events.append((a,kw))):
            with TestClient(app) as client:
                response=client.get('/health').text
        assert secret not in repr(events)+caplog.text+response
        assert any(x[1].get('stage')==stage for x in events)


@pytest.mark.parametrize("error_type", [RuntimeError, asyncio.CancelledError])
def test_exceptional_lifespan_always_stops_usb(error_type):
    # Regression: cleanup must run even when the lifespan exits exceptionally.
    async def run():
        calls=[]
        async def start():
            async def stop():calls.append('stop')
            return stop
        app=app_with(start);tasks_before=asyncio.all_tasks()
        try:
            with pytest.raises(error_type,match='fixture shutdown error'):
                async with app.router.lifespan_context(app):
                    raise error_type('fixture shutdown error')
            assert calls==['stop'] and app.state.hub.usb_stt_on is False
        finally:
            tasks=asyncio.all_tasks()-tasks_before
            for t in tasks:t.cancel()
            await asyncio.gather(*tasks,return_exceptions=True)
    asyncio.run(run())

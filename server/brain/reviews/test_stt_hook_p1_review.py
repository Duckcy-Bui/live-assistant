"""Independent P2-1 regression a3f807e; CPU, no listener/model/token IO."""
import asyncio
from unittest.mock import AsyncMock, patch
import pytest
from server.app.ws import AppConfig,create_app
from server.app.fakes import fake_factories

@pytest.mark.parametrize('mode',['exception','task_cancel'])
@pytest.mark.parametrize('stop_fails',[False,True])
def test_actual_exit_stops_usb_hub_and_poller(mode,stop_fails):
    async def run():
        calls=[];entered=asyncio.Event();poll_started=asyncio.Event();poll_stopped=asyncio.Event()
        async def start():
            calls.append('start')
            async def stop():
                calls.append('stop')
                if stop_fails:raise RuntimeError('FIXTURE_SECRET_NOT_LOGGED')
            return stop
        app=create_app(AppConfig(web_dir=None,fixtures_dir=None,usb_stt_start=start),*fake_factories())
        hub=app.state.hub
        async def poll():
            poll_started.set()
            try:await asyncio.Event().wait()
            finally:poll_stopped.set()
        async def shutdown():calls.append('hub_shutdown')
        events=[]
        async def lifecycle():
            async with app.router.lifespan_context(app):
                await poll_started.wait()
                entered.set()
                if mode=='exception':raise ValueError('original_fixture_error')
                await asyncio.Event().wait()
        with patch.object(hub,'poll_health',poll),patch.object(hub,'shutdown',shutdown),patch.object(hub,'health',side_effect=lambda name,**kw:events.append((name,kw))):
            task=asyncio.create_task(lifecycle())
            await asyncio.wait_for(entered.wait(),1)
            if mode=='task_cancel':task.cancel()
            with pytest.raises(asyncio.CancelledError if mode=='task_cancel' else ValueError):
                await task
            await asyncio.wait_for(poll_stopped.wait(),1)
        assert calls==['start','stop','hub_shutdown']
        assert hub.usb_stt_on is False
        assert events[-1][0]=='server_stop'
        assert 'FIXTURE_SECRET_NOT_LOGGED' not in repr(events)
        if stop_fails:assert ('usb_stt_error',{'stage':'stop','error':'RuntimeError'}) in events
    asyncio.run(run())

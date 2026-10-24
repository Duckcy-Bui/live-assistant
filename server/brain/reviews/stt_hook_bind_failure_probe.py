"""Child CPU probe: real uvicorn startup, fake bind failure, no socket/token/model IO."""
import asyncio
from unittest.mock import AsyncMock, patch
from server.app.__main__ import usb_stt_khoi_dong
from server.app.ws import AppConfig, create_app
from server.app.fakes import fake_factories
from server.voice import usb_stt as U

async def run():
    start,_=usb_stt_khoi_dong({'app':{'usb_stt':{'enabled':True}}},8770)
    app=create_app(AppConfig(web_dir=None,fixtures_dir=None,usb_stt_start=start,usb_stt_port=8771),*fake_factories())
    loop=asyncio.get_running_loop()
    with patch.object(U,'ensure_token',return_value='fixture-not-secret-0123456789012345'), patch.object(U,'load_prompts',return_value=({'chung':'fixture'},'chung')), patch.object(loop,'create_server',AsyncMock(side_effect=OSError(98,'fixture port busy'))):
        async with app.router.lifespan_context(app):
            print('MAIN_LIFESPAN_READY',flush=True)
    print('MAIN_LIFESPAN_STOPPED',flush=True)

if __name__=='__main__':asyncio.run(run())

import asyncio,json,subprocess,types
from server.brain import test_late_headers as current_fixture
# Luôn nạp fixture cũ đã ghim; không dùng barrier mới cho probe lịch sử.
old = types.ModuleType('server.brain._late_header_probe_old')
old.__file__ = current_fixture.__file__
exec(compile(subprocess.check_output(['git', 'show',
    'f603d768ab1660cc5f319a9312c3ff6ac87a0cf4:server/brain/test_late_headers.py']),
    old.__file__, 'exec'), old.__dict__)
LateHeadersTests = old.LateHeadersTests
from server.brain.test_after_text_deadline import until

async def go():
    f=LateHeadersTests('test_no_header_at_thirty_keeps_full_unknown')
    await f.asyncSetUp()
    release=asyncio.Event(); entered=asyncio.Event(); original=f.clock.sleep
    async def delayed(seconds):
        if seconds==8:
            entered.set(); await release.wait()
        await original(seconds)
    f.clock.sleep=delayed
    task=f.generate()
    try:
        await until(lambda:len(f.calls)==1)
        await entered.wait()
        await f.step(8.01)
        release.set()
        for _ in range(10):await asyncio.sleep(0)
        done,pending=await asyncio.wait([task],timeout=.05)
        print(json.dumps({'request_visible_before_first_timer_armed':True,'clock':f.clock.now,
          'delivery_pending_at_8':bool(pending),'waiter_deadlines':[at for at,fut in f.clock.waiters if not fut.done()]}),flush=True)
    finally:
        release.set()
        await asyncio.wait_for(f.asyncTearDown(),5)
        await asyncio.to_thread(lambda:None)
asyncio.run(go())

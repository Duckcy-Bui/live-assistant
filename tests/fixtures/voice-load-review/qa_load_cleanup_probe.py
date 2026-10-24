"""HTTP/GPU không dùng; phiên giả phát lỗi feed để kiểm cleanup harness."""
import asyncio
import numpy as np
from server.voice.spike import tai_stt_chung as T

async def probe():
    closed=[]
    class FakeSession:
        def __init__(self,*a,**k): pass
        def set_stt_prompt(self,*a): pass
        async def feed_mic(self,*a): raise RuntimeError('fixture_feed_failure')
        async def close(self): closed.append(True)
    T.VoiceSession=FakeSession
    T.Stt=lambda *a,**k: object()
    try:
        await T.mot_phien('fixture',object(),[],0,[np.zeros(320,dtype=np.float32)],0,.8,0,100,None,[])
    except RuntimeError as e:
        assert str(e)=='fixture_feed_failure'
    else: raise AssertionError('fixture phải phát lỗi')
    return {'exception':'RuntimeError','session_close_called':bool(closed),'expected_close_called':True,
            'real_model':False,'gpu':False,'api':False}

if __name__=='__main__':
    import json
    print(json.dumps(asyncio.run(probe())))

async def peer_probe():
    entered=asyncio.Event(); held=asyncio.Event(); ended=[]
    async def fake(name,*a,**k):
        if name=='dt':
            entered.set()
            try: await held.wait()
            finally: ended.append(name)
        else:
            await entered.wait()
            raise RuntimeError('fixture_one_peer_failed')
    T.mot_phien=fake
    old=asyncio.current_task()
    try:
        await T.kich_ban(object(),0,1,[],[],.8,0,100,None)
    except RuntimeError: pass
    pending=[t for t in asyncio.all_tasks() if t is not old and not t.done()]
    result={'peer_still_pending_after_error':bool(pending),'expected_pending':False,'real_model':False,'gpu':False}
    for task in pending: task.cancel()
    await asyncio.gather(*pending,return_exceptions=True)
    result['qa_probe_cleanup_done']=all(t.done() for t in pending)
    return result

if __name__=='__main__':
    print(json.dumps(asyncio.run(peer_probe())))

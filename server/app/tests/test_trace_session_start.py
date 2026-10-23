"""T1.1 (lead 22:15): AppSession.mark_active báo voice ghi mốc session_start kèm session_id, đúng một lần mỗi lần phiên
bật; voice không có hook hoặc hook lỗi thì phiên vẫn chạy."""
from server.app.session import AppSession


class VoiceGia:
    def __init__(self, _hooks):
        self.goi = []

    def trace_session_start(self, sid, by):
        self.goi.append((sid, by))


class VoiceLoi(VoiceGia):
    def trace_session_start(self, sid, by):
        raise OSError('hỏng')


def test_mark_active_calls_voice_once_with_session_id():
    s = AppSession("s_t11", VoiceGia, lambda _ctx, _voice: object())
    s.mark_active("button")
    s.mark_active("hello")                     # đang bật: không ghi lại
    assert s.voice.goi == [("s_t11", "button")]
    s._active_since = None                     # như sau stop_session
    s.mark_active("hello")
    assert s.voice.goi == [("s_t11", "button"), ("s_t11", "hello")]


def test_voice_without_hook_or_failing_hook_does_not_break():
    class KhongHook:
        def __init__(self, _hooks):
            pass
    AppSession("s_a", KhongHook, lambda _ctx, _voice: object()).mark_active("button")
    s = AppSession("s_b", VoiceLoi, lambda _ctx, _voice: object())
    s.mark_active("button")
    assert s.active_seconds() is not None


def test_real_stop_session_then_start_logs_again():
    """Review la-frontend (thấp): đi qua stop_session thật rồi start_session thật, không gán tay _active_since."""
    import asyncio

    class VoiceDu(VoiceGia):
        def set_listening(self, on):
            pass

        async def on_client(self, msg):
            pass

    class BrainGia:
        async def on_client(self, msg):
            pass

    async def go():
        s = AppSession("s_t11b", VoiceDu, lambda _ctx, _voice: BrainGia())
        await s.start_session({"type": "session_start"}, by="button")
        await s.start_session({"type": "session_start"}, by="button")   # đang bật: không ghi lại
        await s.stop_session(by="button")
        await s.start_session({"type": "session_start"}, by="button")
        for t in list(s._tasks):
            t.cancel()
        return s.voice.goi
    assert asyncio.run(go()) == [("s_t11b", "button"), ("s_t11b", "button")]

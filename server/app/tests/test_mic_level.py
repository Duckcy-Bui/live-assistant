"""T5.49: lúc Bắt đầu phiên, tầng /ws đọc mức thu micro qua hook voice.capture_level() (wpctl ở voice, chỉ đọc)
và báo trang `mic_level`. Không mở cổng, không wpctl thật: FakeVoice/hook giả."""
import asyncio

from server.app.fakes import FakeVoice, fake_factories
from server.app.session import AppSession, mic_level_msg
from .waits import WAIT_S


class ConnGia:
    def __init__(self):
        self.gui = []

    def send_json(self, m):
        self.gui.append(m)


async def _bat_dau(s):
    s.conn = ConnGia()
    await s.start_session({"controls": {"vision": "off", "listen": "on"}})
    # Chờ chính task đọc mức thu, không suy hoàn tất từ100nhịp ngủ.
    await asyncio.wait_for(asyncio.gather(*tuple(s._tasks)), WAIT_S)
    return [m for m in s.conn.gui if m.get("type") == "mic_level"]


def _phien(muc):
    vf, bf = fake_factories()
    s = AppSession("s_t549", vf, bf)
    s.voice.MUC_THU_GIA = muc
    return s


def test_muc_100_bao_trang_chua_dung_muc():
    s = _phien({"volume": 1.0, "muted": False, "target": "@DEFAULT_AUDIO_SOURCE@", "expected": 0.5, "ok": False})
    assert asyncio.run(_bat_dau(s)) == [{"type": "mic_level", "volume": 1.0, "muted": False, "expected": 0.5, "ok": False}]


def test_muc_50_va_trong_nguong_la_dung():
    for v in (0.5, 0.52, 0.48):
        m = asyncio.run(_bat_dau(_phien({"volume": v, "muted": False})))
        assert m and m[0]["ok"] is True, v
    assert asyncio.run(_bat_dau(_phien({"volume": 0.53, "muted": False})))[0]["ok"] is False
    assert asyncio.run(_bat_dau(_phien({"volume": 0.5, "muted": True})))[0]["ok"] is False


def test_khong_doc_duoc_khong_hook_hoac_hook_loi_thi_khong_gui():
    assert asyncio.run(_bat_dau(_phien(None))) == []

    class KhongHook(FakeVoice):
        capture_level = None

    class HookLoi(FakeVoice):
        def capture_level(self):
            raise OSError("wpctl")

    for cls in (KhongHook, HookLoi):
        s = AppSession("s_t549", cls, fake_factories()[1])
        assert asyncio.run(_bat_dau(s)) == []


def test_ban_tin_loc_kieu():
    for r in (None, {}, {"volume": "1.0"}, {"volume": True}, {"volume": float("nan")}, {"volume": -1}, [1]):
        assert mic_level_msg(r) is None
    assert mic_level_msg({"volume": 1, "muted": "có"}) == {"type": "mic_level", "volume": 1.0, "muted": None,
                                                          "expected": 0.5, "ok": False}

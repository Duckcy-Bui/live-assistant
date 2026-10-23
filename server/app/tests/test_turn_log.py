"""T5.50: log từng lượt JSONL (data/logs/turns-<ngày>.jsonl) cho QA. FakeBrain/FakeVoice thật, không mở cổng,
không model. Không được có chữ hội thoại; ghi lỗi không làm hỏng tin gửi trang."""
import asyncio
import json
import stat

from server.app.fakes import fake_factories
from server.app.session import AppSession
from server.app.turn_log import TurnLog, turn_record

CAU_HOI = "câu hỏi bí mật số 9"


class ConnGia:
    def __init__(self):
        self.gui = []

    def send_json(self, m):
        self.gui.append(m)

    def send_tts(self, *_a):
        pass


def _phien(tmp_path):
    vf, bf = fake_factories(speed=20.0, think_s=0.01)
    s = AppSession("s_t550", vf, bf)
    s.conn = ConnGia()
    s.turn_log = TurnLog(tmp_path / "logs")
    return s


async def _mot_luot(s, cau=CAU_HOI):
    await s.brain.on_client({"type": "text_in", "text": cau})
    for _ in range(300):
        loai = [m.get("type") for m in s.conn.gui]
        if "assistant_done" in loai and sum(1 for m in s.conn.gui if m.get("type") == "cost") >= 2:
            return
        await asyncio.sleep(0.01)
    raise AssertionError(f"chưa xong lượt: {loai}")


def _dong(s):
    f = s.turn_log.path_for()
    return f, [json.loads(x) for x in f.read_text().splitlines()]


def test_luot_fakebrain_ghi_assistant_done_va_cost_khong_co_chu(tmp_path):
    s = _phien(tmp_path)
    s._mark(1, "tts_first_byte_ms", 123.0)          # mốc app có sẵn của lượt 1 phải vào turn_timing
    asyncio.run(_mot_luot(s))
    f, dong = _dong(s)
    assert stat.S_IMODE(f.stat().st_mode) == 0o600 and f.name.startswith("turns-") and f.suffix == ".jsonl"
    xong = [d for d in dong if d["type"] == "assistant_done"]
    cost = [d for d in dong if d["type"] == "cost"]
    assert len(xong) == 1 and len(cost) >= 2
    d = xong[0]
    assert d["v"] == 1 and d["session_id"] == "s_t550" and d["turn"] == 1 and isinstance(d["at_ms"], float)
    assert d["model"] == "fake" and d["with_frame"] is False and d["interrupted"] is False
    assert {"speech_end_ms", "turn_final_ms", "llm_first_text_ms", "playback_start_ms"} <= d["timing"].keys()
    assert d["turn_timing"]["tts_first_byte_ms"] == 123.0
    c = cost[-1]
    assert c["turn"] == 1 and c["cost"]["last"]["turn"] == 1 and c["cost"]["day_cap"] == 20000
    assert {"session", "today", "last", "currency"} <= c["cost"].keys() and "type" not in c["cost"]
    tho = f.read_text()
    assert CAU_HOI not in tho and "Mình nghe" not in tho and '"text"' not in tho   # không chữ hội thoại
    # tin gửi trang vẫn nguyên (có text) — log không đụng tới tin
    assert any(m.get("type") == "assistant_done" and m.get("text") for m in s.conn.gui)


def test_append_khong_ghi_de(tmp_path):
    s = _phien(tmp_path)
    asyncio.run(_mot_luot(s))
    n1 = len(_dong(s)[1])
    s.conn.gui.clear()
    asyncio.run(_mot_luot(s, "lượt hai"))
    dong = _dong(s)[1]
    assert len(dong) > n1 and [d["turn"] for d in dong if d["type"] == "assistant_done"] == [1, 2]


def test_ghi_loi_khong_lam_hong_tin_gui_trang(tmp_path):
    s = _phien(tmp_path)
    (tmp_path / "logs").write_text("không phải thư mục")     # mkdir/open sẽ lỗi
    asyncio.run(_mot_luot(s))
    assert any(m.get("type") == "assistant_done" for m in s.conn.gui)
    assert sum(1 for m in s.conn.gui if m.get("type") == "cost") >= 2


def test_ban_ghi_cost_bo_rows_dem_so_dong_nan_thanh_null():
    r = turn_record("s1", {"type": "cost", "session": 3.0, "today": float("nan"), "last": None,
                           "rows": [{"turn": 1}, {"turn": 2}]}, None, at_ms=1.0)
    assert r == {"v": 1, "at_ms": 1.0, "session_id": "s1", "type": "cost", "turn": None,
                 "cost": {"session": 3.0, "today": None, "last": None}, "cost_rows_n": 2, "turn_timing": None,
                 "acceptance": None}   # T5.83: khoá luôn có, null = UNMARKED
    assert turn_record("s1", {"type": "assistant_text", "delta": "x"}, None) is None
    # last không phải dict không làm lỗi
    assert turn_record("s1", {"type": "cost", "last": [1]}, None, at_ms=1.0)["turn"] is None

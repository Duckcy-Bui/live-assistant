"""T5.54: đầu-cuối log từng lượt T5.50 với parser QA (bench/owner_turns.py, la-qa 9130aae). AppSession thật với
FakeBrain/FakeVoice, TurnLog ghi file tạm, parser đọc lại. Không mở cổng, không GPU, không API."""
import asyncio

from bench.owner_turns import collect
from server.app.fakes import fake_factories
from server.app.session import AppSession
from server.app.turn_log import TurnLog
from .waits import Messages

SID = "s_t554"


class ConnGia:
    def __init__(self):
        self.gui = Messages()

    def send_json(self, m):
        self.gui.append(m)

    def send_tts(self, *_a):
        pass


async def _chay(s, cau):
    """Một lượt gõ; chờ assistant_done và bản cost cập nhật muộn (FakeBrain gửi sau 0,05 s)."""
    truoc = sum(1 for m in s.conn.gui if m.get("type") == "cost")
    await s.brain.on_client({"type": "text_in", "text": cau})
    await s.conn.gui.until(lambda: any(m.get("type") == "assistant_done" for m in s.conn.gui)
                           and sum(m.get("type") == "cost" for m in s.conn.gui) >= truoc + 2)
    return [m for m in s.conn.gui if m.get("type") == "assistant_done"][-1]["turn"]


def _ghi_log(tmp_path):
    vf, bf = fake_factories(speed=20.0, think_s=0.01)
    s = AppSession(SID, vf, bf)
    s.conn = ConnGia()
    s.turn_log = TurnLog(tmp_path / "logs")
    # Mốc tầng /ws đã có trước khi lượt xong (vd T5.48 client_*), phải đi vào turn_timing của dòng log.
    s._mark(1, "tts_first_byte_ms", 1000.0)
    s._mark(1, "client_stop_rx_ms", 1200.0)

    async def t():
        luot = [await _chay(s, "câu một"), await _chay(s, "giọng shop câu hai"), await _chay(s, "câu ba")]
        await s.brain.on_client({"type": "text_in", "text": "giả lập gần trần"})   # cost không có last
        await s.conn.gui.until(lambda: any(m.get("type") == "cost" and "last" in m and m["last"] is None for m in s.conn.gui))
        await s.send(s.brain._cost(None))                                         # cost tổng như lúc nối lại
        return luot
    luot = asyncio.run(t())
    return s, luot, s.turn_log.path_for().read_bytes()


def test_parser_qa_doc_du_log_turn_log_khong_diagnostics(tmp_path):
    s, luot, raw = _ghi_log(tmp_path)
    assert luot == [1, 2, 3]
    maps = [{"owner_id": o, "session_id": SID, "turn": t, "confirmed": True} for o, t in zip(("R1-A", "R1-B", "R1-C"), luot)]
    kq = collect(raw, maps)
    assert kq["diagnostics"] == []
    assert kq["unmapped_turns"] == []
    hang = {r["owner_id"]: r for r in kq["rows"]}
    for o, t in zip(("R1-A", "R1-B", "R1-C"), luot):
        r = hang[o]
        assert (r["status"], r["session_id"], r["turn"], r["model"], r["assistant_done"]) == ("OBSERVED", SID, t, "fake", True)
        # tiền và cờ lấy từ cost.last cuối của lượt (bản cập nhật muộn completed=True)
        assert (r["total_vnd"], r["llm_vnd"], r["tts_vnd"], r["input_tokens"], r["completed"], r["estimated"]) == (0.0, 0.0, 0.0, 0, True, True)
        assert len(r["source_lines"]) >= 3                       # assistant_done + cost chưa xong + cost cập nhật
    assert hang["R1-B"]["tts_text_sent"] is True and hang["R1-A"]["tts_text_sent"] is False
    # turn_timing của app vào đúng cột
    assert (hang["R1-A"]["tts_first_byte_ms"], hang["R1-A"]["client_stop_rx_ms"]) == (1000.0, 1200.0)
    # dòng chưa ánh xạ vẫn UNRUN; parser không tự ghép
    assert hang["R1-D"]["status"] == "UNRUN"


def test_khong_mapping_thi_luot_nam_o_unmapped(tmp_path):
    _s, luot, raw = _ghi_log(tmp_path)
    kq = collect(raw)
    assert kq["diagnostics"] == []
    assert sorted((r["session_id"], r["turn"]) for r in kq["unmapped_turns"]) == [(SID, t) for t in luot]
    assert all(r["status"] == "UNRUN" for r in kq["rows"])

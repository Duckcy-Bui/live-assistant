"""T5.83: đánh dấu thẻ G2 (card_mark → card_mark_result, chụp marker lúc user.speech_start, acceptance trong log lượt).
FakeBrain/FakeVoice, không model, không GPU; ca WS chạy máy chủ thật ở 127.0.0.1 cổng tạm."""
import asyncio
import csv
import json
from pathlib import Path

from server.app.card_mark import ACCEPTANCE_KEYS, AUXILIARY_IDS, CARD_IDS, CardMarks
from server.app.fakes import fake_factories
from server.app.session import AppSession
from server.app.turn_log import TurnLog

from .conftest import page
from .waits import wait_until

CSV_THE = Path(__file__).resolve().parents[3] / "tests" / "fixtures" / "g2" / "owner-turns.csv"


def _mark(rid="r-1", **kw):
    return {"type": "card_mark", "request_id": rid, "run_id": "g2-bu-20261023", "card_id": "R1-A",
            "card_attempt_id": "R1-A-1", **kw}


class ConnGia:
    def __init__(self):
        self.gui = []

    def send_json(self, m):
        self.gui.append(m)

    def send_tts(self, *_a):
        pass


def _phien(tmp_path=None):
    vf, bf = fake_factories()
    s = AppSession("s_t583", vf, bf)
    s.conn = ConnGia()
    if tmp_path is not None:
        s.turn_log = TurnLog(tmp_path / "logs")
    return s


def _cua(s, loai):
    return [m for m in s.conn.gui if m.get("type") == loai]


async def _noi(s, turn, utt=None):
    await s._on_voice_event({"type": "user.speech_start", "utt_id": utt or f"u{turn}", "turn": turn})


def test_ma_the_khop_owner_turns_csv():
    with CSV_THE.open(encoding="utf-8") as f:
        ids = [r["id"] for r in csv.DictReader(f)]
    assert list(CARD_IDS) == ids and len(ids) == 30
    assert AUXILIARY_IDS == ("cursor_y", "cursor_x_return", "think_ky", "think_ki", "cancel")


def test_ack_va_lap_request_id_khong_tao_marker_moi():
    c = CardMarks()
    kq = c.handle(_mark(), active=True)
    assert kq["ok"] is True and kq["code"] is None and kq["marker_id"].startswith("m_")
    assert c.armed == {"run_id": "g2-bu-20261023", "kind": "card", "card_id": "R1-A", "auxiliary_id": None,
                       "card_attempt_id": "R1-A-1", "marker_id": kq["marker_id"]}
    assert tuple(c.armed) == ACCEPTANCE_KEYS
    assert c.handle(_mark(), active=True) == kq                     # lặp y hệt khi vẫn arm: cùng kết quả, cùng marker
    assert c.armed["marker_id"] == kq["marker_id"]
    khac = c.handle(_mark(card_id="R1-B"), active=True)              # cùng request_id, nội dung khác
    assert khac == {"ok": False, "marker_id": None, "code": "duplicate_request"}
    assert c.armed["card_id"] == "R1-A"                              # không đổi trạng thái
    c.capture(1)                                                     # marker đã dùng: lặp lại không được báo ok
    assert c.handle(_mark(), active=True)["code"] == "duplicate_request" and c.armed is None
    k2 = c.handle(_mark("r-2", card_attempt_id="R1-A-2"), active=True)
    assert k2["ok"] and k2["marker_id"] != kq["marker_id"]


def test_loi_tung_truong_khong_arm():
    c = CardMarks()
    ca = [
        ({"action": "doi"}, "bad_action"),
        ({"kind": "phu"}, "bad_kind"),
        ({"card_id": "R4-A"}, "unknown_card"),
        ({"card_id": None}, "unknown_card"),
        ({"auxiliary_id": "think_ky"}, "unknown_auxiliary"),        # kind card không nhận auxiliary_id
        ({"kind": "auxiliary", "card_id": None, "auxiliary_id": "nghi"}, "unknown_auxiliary"),
        ({"kind": "auxiliary", "auxiliary_id": "cancel"}, "unknown_card"),   # auxiliary mà vẫn có card_id
        ({"run_id": ""}, "bad_run_id"),
        ({"run_id": "g2 bu"}, "bad_run_id"),
        ({"run_id": "x" * 65}, "bad_run_id"),
        ({"run_id": 5}, "bad_run_id"),
        ({"card_attempt_id": None}, "bad_attempt_id"),
        ({"card_attempt_id": "R1-A/1"}, "bad_attempt_id"),
    ]
    for i, (kw, code) in enumerate(ca):
        assert c.handle(_mark(f"r-{i}", **kw), active=True) == {"ok": False, "marker_id": None, "code": code}, kw
        assert c.armed is None
    assert c.handle(_mark("r-dung"), active=False)["code"] == "session_stopped" and c.armed is None
    for rid in (None, "", "có dấu", "x" * 65, 7, ["r"]):
        assert c.handle(_mark(rid), active=True) is None


def test_luot_phu_va_bo_nhan_co_ack():
    c = CardMarks()
    kq = c.handle(_mark(kind="auxiliary", card_id=None, auxiliary_id="cursor_y", card_attempt_id="cursor_y-1"),
                  active=True)
    assert kq["ok"] and c.armed["kind"] == "auxiliary" and c.armed["card_id"] is None
    assert c.armed["auxiliary_id"] == "cursor_y"
    bo = c.handle({"type": "card_mark", "request_id": "r-bo", "action": "clear"}, active=True)
    assert bo == {"ok": True, "marker_id": None, "code": None} and c.armed is None
    assert c.handle({"type": "card_mark", "request_id": "r-bo", "action": "clear"}, active=False) == bo   # lặp: như cũ


def test_chup_mot_lan_luc_speech_start_khong_thua_ke():
    s = _phien()

    async def t():
        assert await s.on_card_mark(_mark()) is True
        ack = _cua(s, "card_mark_result")[-1]
        assert ack["request_id"] == "r-1" and ack["ok"] is True
        await _noi(s, 1)
        ct = _cua(s, "card_turn")
        assert len(ct) == 1 and ct[0]["turn"] == 1 and ct[0]["acceptance"]["marker_id"] == ack["marker_id"]
        assert s.cards.armed is None                               # dùng một lần
        await _noi(s, 2)                                           # câu sau (vd nói chen) không thừa kế nhãn
        assert len(_cua(s, "card_turn")) == 1 and s.cards.acceptance_for(2) is None
        await s.on_card_mark(_mark("r-2", card_id="R1-B", card_attempt_id="R1-B-1"))
        await _noi(s, 1, utt="u1b")                                # speech_start lặp của lượt đã chụp: không ghi đè
        assert s.cards.acceptance_for(1)["card_id"] == "R1-A" and s.cards.armed["card_id"] == "R1-B"
        await _noi(s, 3)
        assert s.cards.acceptance_for(3)["card_id"] == "R1-B" and _cua(s, "card_turn")[-1]["turn"] == 3
    asyncio.run(t())


def test_card_mark_khong_toi_brain_va_request_id_sai():
    s = _phien()
    toi_brain = []

    async def ghi(m):
        toi_brain.append(m)
    s.brain.on_client = ghi

    async def t():
        assert await s.on_card_mark(_mark()) is True
        assert await s.on_card_mark(_mark(None)) is False          # tầng /ws báo bad_packet
    asyncio.run(t())
    assert toi_brain == [] and len(_cua(s, "card_mark_result")) == 1


def test_bo_arm_khi_dung_bat_dau_ket_noi_lai_mat_ket_noi():
    s = _phien()

    async def arm(rid):
        await s.on_card_mark(_mark(rid))
        assert s.cards.armed is not None, rid

    async def t():
        await arm("a1")
        await s.stop_session("button")
        assert s.cards.armed is None
        await s.on_card_mark(_mark("a2"))
        assert _cua(s, "card_mark_result")[-1]["code"] == "session_stopped"
        await s.start_session({}, "button")
        await arm("a3")
        await s.start_session({}, "button")                     # phiên mới (session_start) → bỏ arm
        assert s.cards.armed is None
        await arm("a4")
        c2 = ConnGia()
        await s.attach(c2, {"session": "active"})                # welcome mới
        assert s.cards.armed is None
        await arm("a5")
        await s.detach(c2)                                       # mất kết nối
        assert s.cards.armed is None
    asyncio.run(t())


def test_log_luot_co_acceptance_ca_cost_muon(tmp_path):
    s = _phien(tmp_path)

    async def t():
        await s.on_card_mark(_mark())
        m1 = _cua(s, "card_mark_result")[-1]["marker_id"]
        await _noi(s, 1)
        await s.on_card_mark(_mark("r-2", kind="auxiliary", card_id=None, auxiliary_id="think_ky",
                                   card_attempt_id="think_ky-1"))
        await s.send({"type": "assistant_done", "turn": 1, "with_frame": False})
        await _noi(s, 2)
        await s.send({"type": "cost", "last": {"turn": 1}, "session": 1.0})     # cost muộn của lượt 1
        await s.send({"type": "assistant_done", "turn": 2})
        await _noi(s, 3)                                                        # không arm
        await s.send({"type": "assistant_done", "turn": 3})
        await s.send({"type": "cost", "last": None, "session": 1.0})
        return m1
    m1 = asyncio.run(t())
    f = next((tmp_path / "logs").glob("turns-*.jsonl"))
    dong = [json.loads(x) for x in f.read_text().splitlines()]
    assert all("acceptance" in d for d in dong) and all(d["v"] == 1 for d in dong)
    theo = {(d["type"], d["turn"]): d["acceptance"] for d in dong}
    assert theo[("assistant_done", 1)] == theo[("cost", 1)]
    assert theo[("cost", 1)] == {"run_id": "g2-bu-20261023", "kind": "card", "card_id": "R1-A", "auxiliary_id": None,
                                 "card_attempt_id": "R1-A-1", "marker_id": m1}
    assert theo[("assistant_done", 2)]["kind"] == "auxiliary" and theo[("assistant_done", 2)]["auxiliary_id"] == "think_ky"
    assert theo[("assistant_done", 3)] is None and theo[("cost", None)] is None


def test_history_noi_lai_mang_acceptance():
    s = _phien()

    async def t():
        await s.on_card_mark(_mark())
        await _noi(s, 1)
    asyncio.run(t())
    h = s.history_with_acceptance({"type": "history", "items": [
        {"turn": 1, "role": "user", "text": "a"}, {"turn": 1, "role": "assistant", "text": "b", "interrupted": False},
        {"turn": 2, "role": "user", "text": "c"}]})
    assert [i["acceptance"]["card_id"] if i["acceptance"] else None for i in h["items"]] == ["R1-A", "R1-A", None]
    assert h["items"][1]["interrupted"] is False and h["items"][0]["text"] == "a"
    cost = {"type": "cost", "rows": []}
    assert s.history_with_acceptance(cost) is cost


def test_qua_ws_ack_chup_luot_va_ket_noi_lai(server):
    port, app = server

    async def t():
        async with page(port) as p1:
            w1 = await p1.hello()
            await p1.send({"type": "card_mark", "request_id": "x"})            # thiếu trường: ACK lỗi
            assert (await p1.until_type("card_mark_result", request_id="x"))["code"] == "unknown_card"
            await p1.send({"type": "card_mark", "run_id": "g2"})              # không có request_id
            assert (await p1.until_type("notice", code="bad_packet"))["level"] == "warn"
            await p1.send(_mark())
            ack = await p1.until_type("card_mark_result", request_id="r-1")
            assert ack["ok"] is True
            await p1.audio(400, True)
            ct = await p1.until_type("card_turn")
            turn = ct["turn"]
            assert ct["acceptance"]["marker_id"] == ack["marker_id"] and ct["acceptance"]["card_id"] == "R1-A"
            fr = await p1.until_type("frame_request")
            await p1.frame(reason=5, req_id=fr["id"])
            await p1.audio(800, False)
            await p1.until_type("assistant_done", turn=turn, timeout=10)
        await wait_until(lambda: app.state.hub.sessions[w1["session_id"]].conn is None, why="chưa detach")
        async with page(port) as p2:
            await p2.hello(resume={"session_id": w1["session_id"], "last_turn": turn})
            h = await p2.until_type("history")
            assert {i["role"]: i["acceptance"]["marker_id"] for i in h["items"] if i["turn"] == turn} == \
                {"user": ack["marker_id"], "assistant": ack["marker_id"]}
            await p2.send(_mark())                                           # lặp request_id sau khi đã bỏ arm
            assert (await p2.until_type("card_mark_result", request_id="r-1"))["code"] == "duplicate_request"
    asyncio.run(t())


def test_noi_chen_luc_tro_ly_dang_noi_nhan_vao_luot_moi(tmp_path):
    """Review la-voice thấp (c): người dùng nói chen khi trợ lý còn đang nói lượt 1. Nhãn arm lúc đó vào lượt chen;
    log của lượt 1 (kể cả assistant_done/cost đến sau khi bị ngắt) vẫn mang nhãn cũ."""
    s = _phien(tmp_path)

    async def t():
        await s.on_card_mark(_mark())
        await _noi(s, 1)
        await s.send({"type": "assistant_delta", "turn": 1, "text": "Đang trả lời"})
        await s.on_card_mark(_mark("r-2", card_id="R1-B", card_attempt_id="R1-B-1"))   # xác nhận khi trợ lý đang nói
        await _noi(s, 2)                                                                 # nói chen
        await s.send({"type": "assistant_done", "turn": 1, "interrupted": True})
        await s.send({"type": "cost", "last": {"turn": 1}, "session": 1.0})
        await s.send({"type": "assistant_done", "turn": 2})
    asyncio.run(t())
    assert [(m["turn"], m["acceptance"]["card_id"]) for m in _cua(s, "card_turn")] == [(1, "R1-A"), (2, "R1-B")]
    assert s.cards.armed is None
    dong = [json.loads(x) for x in next((tmp_path / "logs").glob("turns-*.jsonl")).read_text().splitlines()]
    theo = {(d["type"], d["turn"]): d["acceptance"]["card_id"] for d in dong}
    assert theo == {("assistant_done", 1): "R1-A", ("cost", 1): "R1-A", ("assistant_done", 2): "R1-B"}


def test_ban_soan_duoc_promote_giu_nhan_luc_speech_start(tmp_path):
    """Review la-voice thấp (c): brain soạn trước từ bản nghe tạm rồi promote sau câu chốt, không có speech_start mới.
    Lượt giữ nhãn chụp lúc speech_start; nhãn xác nhận giữa chừng (sau khi đã bắt đầu nói) để dành cho câu sau."""
    s = _phien(tmp_path)

    async def t():
        await s.on_card_mark(_mark())
        await _noi(s, 1)
        await s._on_voice_event({"type": "user.partial", "utt_id": "u1", "turn": 1, "text": "Nút lưu ở"})
        await s.on_card_mark(_mark("r-2", card_id="R1-B", card_attempt_id="R1-B-1"))   # xác nhận khi đang nói dở
        await s._on_voice_event({"type": "user.utterance", "utt_id": "u1", "turn": 1, "text": "Nút lưu ở đâu?"})
        await s.send({"type": "assistant_delta", "turn": 1, "text": "Ở góc phải."})          # bản soạn được promote
        await s.send({"type": "assistant_done", "turn": 1})
        await s.send({"type": "cost", "last": {"turn": 1}, "session": 1.0})
    asyncio.run(t())
    assert [(m["turn"], m["acceptance"]["card_id"]) for m in _cua(s, "card_turn")] == [(1, "R1-A")]
    assert s.cards.armed["card_id"] == "R1-B"                                            # chưa bị tiêu
    dong = [json.loads(x) for x in next((tmp_path / "logs").glob("turns-*.jsonl")).read_text().splitlines()]
    assert {(d["type"], d["turn"]): d["acceptance"]["card_id"] for d in dong} == {("assistant_done", 1): "R1-A",
                                                                                     ("cost", 1): "R1-A"}


def test_du_5_luot_phu_qua_phien_chup_dung_luot_va_log(tmp_path):
    """Đủ 5 lượt phụ (ui-copy 25): ACK ok, card_turn mang đúng auxiliary_id, log lượt có acceptance kind auxiliary."""
    s = _phien(tmp_path)

    async def t():
        for turn, aux in enumerate(AUXILIARY_IDS, start=1):
            await s.on_card_mark(_mark(f"r-{aux}", kind="auxiliary", card_id=None, auxiliary_id=aux,
                                       card_attempt_id=f"{aux}-1"))
            ack = _cua(s, "card_mark_result")[-1]
            assert ack["request_id"] == f"r-{aux}" and ack["ok"] is True and ack["marker_id"], aux
            await _noi(s, turn)
            ct = _cua(s, "card_turn")[-1]
            assert ct["turn"] == turn and ct["acceptance"]["marker_id"] == ack["marker_id"]
            assert (ct["acceptance"]["kind"], ct["acceptance"]["card_id"], ct["acceptance"]["auxiliary_id"]) == \
                ("auxiliary", None, aux)
            assert s.cards.armed is None
            await s.send({"type": "assistant_done", "turn": turn})
    asyncio.run(t())
    dong = [json.loads(x) for x in next((tmp_path / "logs").glob("turns-*.jsonl")).read_text().splitlines()]
    assert [(d["turn"], d["acceptance"]["auxiliary_id"], d["acceptance"]["card_attempt_id"]) for d in dong] == \
        [(i, aux, f"{aux}-1") for i, aux in enumerate(AUXILIARY_IDS, start=1)]

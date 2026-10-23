"""T5.48: tin tts_stop_timing của trang khi đo nói chen (?do_noi_chen=1). Không mở cổng, không model: AppSession với
voice/brain giả tối thiểu."""
import asyncio
import logging

from server.app.session import AppSession


class VoiceGia:
    def __init__(self, _hooks):
        self.nhan = []

    async def on_client(self, msg):
        self.nhan.append(msg)


def _phien():
    s = AppSession("s-t548", VoiceGia, lambda _ctx, _voice: object())
    s.clock.add({"offset_ms": 250.0, "rtt_ms": 4.0})       # máy chủ = trang + 250 ms
    return s


TIN = {"type": "tts_stop_timing", "turn": 7, "seg": 1, "reason": "barge_in", "server_t_ms": 9000.0,
       "playing_nodes_at_stop": 1, "rx_t_ms": 1000.0, "rx_perf_ms": 50.0, "stopped_sent_perf_ms": 50.2,
       "stopped_sent_t_ms": 1000.2, "silent_t_ms": 1012.5, "silent_perf_ms": 62.5, "silent_method": "onended",
       "ac_stop_s": 3.25, "output_latency_ms": 25.0, "base_latency_ms": 10.0, "audible_silent_t_ms": 1037.5}


def test_quy_doi_gio_may_chu_ghi_moc_log_va_chuyen_voice(caplog):
    s = _phien()
    with caplog.at_level(logging.INFO, logger="la.app"):
        assert asyncio.run(s.on_tts_stop_timing(dict(TIN)))
    v = s.voice.nhan[-1]
    assert v == {"type": "tts_stop_timing", "turn": 7, "seg": 1, "reason": "barge_in", "rx_ms": 1250.0,
                 "stopped_sent_ms": 1250.2, "silent_ms": 1262.5, "audible_silent_ms": 1287.5, "silent_method": "onended",
                 "output_latency_ms": 25.0, "playing_nodes_at_stop": 1, "clock_offset_ms": 250.0, "clock_rtt_ms": 4.0}
    t = s.turn_timing(7)
    assert (t["client_stop_rx_ms"], t["client_silent_ms"], t["client_audible_silent_ms"]) == (1250.0, 1262.5, 1287.5)
    dong = next(r.getMessage() for r in caplog.records if "tts_stop_timing" in r.getMessage())
    # *_perf_ms giữ đồng hồ trang (không cộng offset); log có session_id, offset/rtt để QA ghép
    assert '"session_id": "s-t548"' in dong and '"silent_perf_ms": 62.5' in dong and '"rx_perf_ms": 50.0' in dong
    assert '"clock_rtt_ms": 4.0' in dong
    # mốc lượt lấy cái đầu tiên
    asyncio.run(s.on_tts_stop_timing({**TIN, "rx_t_ms": 2000.0}))
    assert s.turn_timing(7)["client_stop_rx_ms"] == 1250.0


def test_timeout_va_thieu_latency_giu_null():
    s = _phien()
    tin = {**TIN, "silent_method": "timeout", "silent_t_ms": None, "silent_perf_ms": None, "audible_silent_t_ms": None,
           "output_latency_ms": None}
    assert asyncio.run(s.on_tts_stop_timing(tin))
    v = s.voice.nhan[-1]
    assert (v["silent_ms"], v["audible_silent_ms"], v["output_latency_ms"], v["silent_method"]) == (None, None, None, "timeout")
    t = s.turn_timing(7)
    assert "client_silent_ms" not in t and "client_audible_silent_ms" not in t and t["client_stop_rx_ms"] == 1250.0


def test_sai_dinh_dang_bi_tu_choi():
    s = _phien()
    for sai in ({**TIN, "turn": "7"}, {**TIN, "turn": True}, {**TIN, "silent_method": "doan"}, {k: v for k, v in TIN.items() if k != "silent_method"}):
        assert not asyncio.run(s.on_tts_stop_timing(sai))
    assert s.voice.nhan == [] and s.turn_timing(7) == {}
    # số không hữu hạn hoặc kiểu lạ → null, không làm hỏng tin
    assert asyncio.run(s.on_tts_stop_timing({**TIN, "silent_t_ms": float("nan"), "seg": "1", "reason": 3}))
    v = s.voice.nhan[-1]
    assert (v["silent_ms"], v["seg"], v["reason"]) == (None, None, None)

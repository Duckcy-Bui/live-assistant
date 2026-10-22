"""Kiểm công cụ live bằng dữ liệu giả; không mở WS/GPU/Piper/API."""
import sqlite3
import asyncio
import datetime

import pytest

from bench import live_selftest as live
from bench.live_selftest import Page, parse_plan, spent, summarize, case_pause_s
from server.app import protocol as P


def test_plan_rejects_nonfixture_and_unknown_mode_before_connect():
    assert parse_plan('C01:key,G01:silence') == [('C01', 'key'), ('G01', 'silence')]
    for value in ('../personal:key', 'C01:live', 'C01:key:extra', ''):
        with pytest.raises(ValueError):
            parse_plan(value)


def test_summary_8_each_mode_preserves_missing_timing_and_true_failed_segments():
    rows = []
    for mode in ('key', 'silence'):
        for i in range(8):
            rows.append({'mode': mode, 'answer': 'fixture', 'ms': {'final_to_tts_first_byte': (i+1)*100},
                         'sentences_total': 3, 'sentences_played': 1, 'failed_segs': [1] if i == 0 else [],
                         'seg_status': ['played', 'failed' if i == 0 else 'unacked', 'unacked'],
                         'deferred': 1, 'notices': [{'code': 'tts_fallback_local'}] if i == 0 else []})
    rows[-1]['ms']['final_to_tts_first_byte'] = None
    before = {'day': '2026-10-22', 'total_vnd': 327, 'unknown_vnd': 10}
    result = summarize(rows, before, {**before, 'total_vnd': 1000, 'unknown_vnd': 40})
    key, silence = result['by_mode']['key'], result['by_mode']['silence']
    assert key['p50_final_to_tts_first_byte_ms'] == 450
    assert key['p90_final_to_tts_first_byte_ms'] == 800
    assert silence['p50_final_to_tts_first_byte_ms'] == 400
    assert silence['p90_final_to_tts_first_byte_ms'] == 700
    assert silence['n_timing'] == 7 and silence['n_missing_or_invalid_timing'] == 1
    # total-played=2 không có nghĩa mất2câu; chỉ failed_segs[1] là bằng chứng.
    assert key['lost_sentences'] == 1 and key['fallback_count'] == 1
    assert key['deferred_sentences'] == 8
    assert result['ledger_delta_vnd'] == 673 and result['unknown_delta_vnd'] == 30


def test_cancelled_sentences_are_counted_but_missing_ack_is_separate():
    rows = [
        {'mode': 'key', 'answer': '', 'interrupted': True, 'sentences_total': 3, 'sentences_played': 0,
         'failed_segs': [], 'seg_status': ['cancelled'] * 3, 'reason': 'final_audio_timeout'},
        {'mode': 'key', 'answer': 'fixture', 'sentences_total': 2, 'sentences_played': 1,
         'failed_segs': [], 'seg_status': ['played', 'unacked']},
    ]
    snapshot = {'day': 'a', 'total_vnd': 10, 'unknown_vnd': 2}
    result = summarize(rows, snapshot, snapshot)['by_mode']['key']
    assert result['lost_sentences'] == 3 and result['tts_failed_sentences'] == 0
    assert result['unacked_sentences'] == 1 and result['unplayed_sentences'] == 4
    assert result['interrupted_turns'] == 1 and result['missing_turns'] == 1


def test_think_route_counts_only_observed_sonnet_and_pacing_preserves_time():
    snapshot = {'day': 'a', 'total_vnd': 10, 'unknown_vnd': 2}
    result = summarize([{'mode': 'think', 'model': 'claude-sonnet-5-5'},
                        {'mode': 'think', 'model': 'claude-haiku-4-5'}], snapshot, snapshot)
    assert result['by_mode']['think']['think_route_confirmed'] == 1
    assert case_pause_s(8, 20) == 12
    assert case_pause_s(30, 20) == 1.5


def test_missing_sentence_metadata_is_unknown_and_day_rollover_has_no_delta():
    row = {'mode': 'key', 'answer': 'fixture', 'ms': {'final_to_tts_first_byte': -1}}
    result = summarize([row], {'day': 'a', 'total_vnd': 10, 'unknown_vnd': 2},
                       {'day': 'b', 'total_vnd': 0, 'unknown_vnd': 0})
    assert result['by_mode']['key']['lost_sentences'] is None
    assert result['by_mode']['key']['sentence_loss_unknown_turns'] == 1
    assert result['by_mode']['key']['n_timing'] == 0
    assert result['ledger_delta_vnd'] is None


def test_missing_ledger_does_not_create_an_empty_database(tmp_path):
    path = tmp_path / 'missing.sqlite3'
    with pytest.raises(sqlite3.OperationalError):
        spent(path)
    assert not path.exists()


def test_playback_end_uses_segment_sample_rate():
    page = Page(None)
    page.rates[(1, 0)] = 16000
    page.seg_start[(1, 0)] = 1000
    scheduled = []
    page.later = lambda when, msg: scheduled.append((when, msg))
    page.on_tts_end({'turn': 1, 'seg': 0, 'samples': 1600})
    assert page.cursor == 1100
    assert scheduled[0][0] == 1100 and scheduled[0][1]['played_ms'] == 100


def test_client_counts_audio_samples_from_packets_without_saving_pcm():
    page = Page(None)
    scheduled = []
    page.later = lambda when, msg: scheduled.append(msg)
    packet = P.TtsOut(seq=0, t_ms=1000, turn=1, seg=0, rate=16000, pcm=b'\0' * 8)
    page.on_tts(packet)
    page.on_tts(packet)
    assert page.received_samples[(1, 0)] == 8
    assert len(scheduled) == 1


def test_l30_mic_waits_for_full_packet_and_timestamps_at_send(monkeypatch):
    clock, sent = [1000.0], []
    class StopMic(Exception):
        pass
    class Socket:
        async def send(self, packet):
            sent.append((clock[0], P.decode_binary(packet)))
            if len(sent) == 2:
                raise StopMic()
    async def sleep(seconds):
        clock[0] += seconds * 1000
    monkeypatch.setattr(P, 'now_ms', lambda: clock[0])
    monkeypatch.setattr(live.asyncio, 'sleep', sleep)
    with pytest.raises(StopMic):
        asyncio.run(Page(Socket()).mic())
    assert [t for t, _ in sent] == [1020, 1040]
    assert [packet.t_ms for _, packet in sent] == [1020, 1040]
    assert [packet.seq for _, packet in sent] == [0, 1]
    assert all(len(packet.pcm) == 640 for _, packet in sent)


def seed_ledger(path, amount):
    with sqlite3.connect(path) as conn:
        conn.execute('CREATE TABLE requests(day TEXT, amount TEXT, status TEXT)')
        conn.execute('INSERT INTO requests VALUES (?,?,?)', (datetime.date.today().isoformat(), str(amount), 'unknown'))


def test_daily_cap_stops_before_websocket_or_creating_report(tmp_path, monkeypatch):
    ledger, output = tmp_path / 'ledger.sqlite3', tmp_path / 'report.json'
    seed_ledger(ledger, 20000)
    def forbidden(*args, **kwargs):
        raise AssertionError('Không được nối WS khi đã chạm trần ngày')
    monkeypatch.setattr(live, 'connect', forbidden)
    with pytest.raises(RuntimeError, match='trần ngày'):
        asyncio.run(live.main(output, [('C01', 'key')], ledger=ledger))
    assert not output.exists()


def test_existing_report_is_not_overwritten_or_used_for_another_paid_run(tmp_path, monkeypatch):
    ledger, output = tmp_path / 'ledger.sqlite3', tmp_path / 'report.json'
    seed_ledger(ledger, 327)
    output.write_text('original evidence')
    monkeypatch.setattr(live, 'connect', lambda *a, **kw: pytest.fail('Không được nối WS'))
    with pytest.raises(FileExistsError):
        asyncio.run(live.main(output, [('C01', 'key')], ledger=ledger))
    assert output.read_text() == 'original evidence'

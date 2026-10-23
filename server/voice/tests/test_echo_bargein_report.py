"""T1.1: đếm nói chen giả do loa vọng từ trace/turn log giả (tests/fixtures/echo-bargein). Không audio, không chữ."""
import json

from server.voice.config import REPO_ROOT
from server.voice.spike import echo_bargein_report as E

FX = REPO_ROOT / 'tests/fixtures/echo-bargein'


def test_classify_by_mode_with_echo_tail_and_outcome():
    r = E.classify(E.load_marks(FX / 'trace-gia.jsonl'))
    assert set(r) == {'loa', 'tai_nghe'}
    loa, tn = r['loa'], r['tai_nghe']
    # loa: 1 trong đuôi vọng (STT từ chối) = giả; 2 lúc im không tính
    assert (loa['speech_start'], loa['dang_phat'], loa['duoi_vong'], loa['im']) == (3, 0, 1, 2)
    assert (loa['gia_duoi_vong'], loa['that_duoi_vong'], loa['ti_le_gia']) == (1, 0, 1.0)
    assert loa['loa_phat_s'] == 5.0 and loa['gia_moi_phut_loa'] == 12.0
    assert loa['ly_do_gia'] == {'hallucination': 1}
    # tai nghe: 3 nói chen lúc đang phát, 1 thật, 2 giả (không có utterance / quá ngắn)
    assert (tn['speech_start'], tn['dang_phat'], tn['barge_in_mark']) == (3, 3, 3)
    assert (tn['that_dang_phat'], tn['gia_dang_phat'], tn['ti_le_gia']) == (1, 2, 0.667)
    assert tn['ly_do_gia'] == {'khong_co_utterance': 1, 'too_short': 1}
    assert tn['loa_phat_s'] == 2.5 and tn['gia_moi_phut_loa'] == 48.0


def test_echo_tail_param_and_default_mode():
    marks = E.load_marks(FX / 'trace-gia.jsonl')
    r = E.classify(marks, echo_tail_ms=100)
    assert r['loa']['duoi_vong'] == 0 and r['loa']['im'] == 3 and r['loa']['ti_le_gia'] is None
    # trước mốc half_duplex đầu tiên là "chưa rõ"; đặt mặc định thì vẫn đổi theo mốc
    no_mark = [m for m in marks if m['mark'] != 'half_duplex']
    r = E.classify(no_mark, default_mode='loa')
    assert set(r) == {'loa'} and r['loa']['speech_start'] == 6


def test_turn_log_interrupts():
    assert E.turn_interrupts(FX / 'turns-gia.jsonl') == {'assistant_done': 3, 'bi_ngat': 2, 'ly_do': {'barge_in': 2}}


def test_never_outputs_text(capsys):
    """Fixture có trường text: không được lọt vào kết quả hay bản in."""
    marks = E.load_marks(FX / 'trace-gia.jsonl')
    assert not any('text' in m for m in marks)
    assert E.main([str(FX / 'trace-gia.jsonl'), '--turns', str(FX / 'turns-gia.jsonl'), '--json']) == 0
    out = capsys.readouterr().out
    assert 'CHỮ_KHÔNG_ĐƯỢC_IN' not in out
    d = json.loads(out)
    assert d['turn_log']['bi_ngat'] == 2 and d['theo_che_do']['tai_nghe']['gia_dang_phat'] == 2
    assert E.main([str(FX / 'trace-gia.jsonl')]) == 0
    assert 'CHỮ_KHÔNG_ĐƯỢC_IN' not in capsys.readouterr().out


def test_sessions_do_not_mix_turns_and_set_start_mode():
    """Nối lại = phiên mới, số lượt đếm lại từ 1: utterance của lượt 2 phiên 1 không được tính cho lượt 2 phiên 2.
    Mốc session_start đặt chế độ lúc đầu phiên."""
    marks = E.load_marks(FX / 'trace-2-phien.jsonl')
    r = E.classify(marks)
    assert E.dem_phien(marks) == 2 and 'so_phien' not in r
    assert (r['tai_nghe']['dang_phat'], r['tai_nghe']['that_dang_phat'], r['tai_nghe']['gia_dang_phat']) == (1, 1, 0)
    assert (r['loa']['duoi_vong'], r['loa']['gia_duoi_vong']) == (1, 1)
    assert r['loa']['ly_do_gia'] == {'khong_co_utterance': 1}


def test_voice_session_writes_session_start_and_creates_trace_dir(tmp_path):
    """Lead 22:15: tạo VoiceSession KHÔNG ghi session_start; chỉ khi phiên thật bật (trace_session_start, app gọi ở
    mark_active) mới ghi, kèm session_id và half_duplex. Thư mục trace chưa có thì tạo."""
    import asyncio
    from server.voice.tests.test_session import Rig
    path = tmp_path / 'chua' / 'co' / 'g2-retake.jsonl'

    async def go():
        r = Rig(half_duplex=True, vad_trace_path=str(path))
        s = r.make()
        s._trace.flush()
        truoc = path.read_text(encoding='utf-8')
        s.trace_session_start('s_abc-1', 'button')
        s.trace_session_start('../khong hop le', None)
        await s.close()
        return truoc
    truoc = asyncio.run(go())
    assert truoc == '', 'tạo VoiceSession không ghi mốc'
    lines = [json.loads(x) for x in path.read_text(encoding='utf-8').splitlines()]
    assert lines[0] == {'t_ms': lines[0]['t_ms'], 'mark': 'session_start', 'session_id': 's_abc-1', 'by': 'button',
                        'half_duplex': True}
    assert lines[1]['session_id'] is None, 'session_id sai dạng không ghi vào trace'
    marks = E.load_marks(path)
    assert E.dem_phien(marks) == 2 and E.classify(marks) == {}

def test_cli_text_and_json_on_two_session_trace(capsys):
    """Review la-qa P2: bản in chữ trên trace có session_start không được TypeError."""
    assert E.main([str(FX / 'trace-2-phien.jsonl')]) == 0
    out = capsys.readouterr().out
    assert 'số phiên (mốc session_start): 2' in out and 'tai_nghe:' in out and 'loa:' in out
    assert E.main([str(FX / 'trace-2-phien.jsonl'), '--json']) == 0
    d = json.loads(capsys.readouterr().out)
    assert d['so_phien'] == 2 and set(d['theo_che_do']) == {'tai_nghe', 'loa'}


def test_barge_in_while_thinking_without_audio_is_not_echo():
    """Review la-qa P2: voice đặt barge_in=true cả khi state thinking (chưa có tiếng). Không có tts đang phát thì không
    thể là tiếng loa vọng: tính 'im', không phải 'dang_phat'."""
    marks = [{'t_ms': 0.0, 'mark': 'session_start', 'half_duplex': False},
             {'t_ms': 100.0, 'mark': 'speech_start', 'barge_in': True, 'turn': 2}]
    r = E.classify(marks)['tai_nghe']
    assert (r['dang_phat'], r['im'], r['gia_dang_phat'], r['barge_in_mark'], r['loa_phat_s']) == (0, 1, 0, 1, 0.0)
    assert r['ti_le_gia'] is None


def test_existing_loose_trace_file_is_tightened(tmp_path):
    import os
    import stat
    from server.voice.session import _open_trace
    p = tmp_path / 't.jsonl'
    p.write_text('', encoding='utf-8')
    os.chmod(p, 0o644)
    f = _open_trace(str(p))
    f.write('{}\n')
    f.close()
    assert stat.S_IMODE(p.stat().st_mode) == 0o600


def test_play_time_is_union_split_at_mode_change():
    """Review la-qa R4: đổi chế độ giữa câu thì chia đúng phần trước/sau; hai câu chồng nhau tính hợp, không cộng đôi;
    câu không có end/stopped (mất kết nối) không tính."""
    m = [{'t_ms': 0.0, 'mark': 'session_start', 'half_duplex': True},
         {'t_ms': 100.0, 'mark': 'tts', 'state': 'start', 'turn': 1, 'seg': 0},
         {'t_ms': 600.0, 'mark': 'half_duplex', 'on': False},
         {'t_ms': 1100.0, 'mark': 'tts', 'state': 'end', 'turn': 1, 'seg': 0}]
    r = E.classify(m)
    assert (r['loa']['loa_phat_s'], r['tai_nghe']['loa_phat_s']) == (0.5, 0.5)
    chong = [{'t_ms': 0.0, 'mark': 'session_start', 'half_duplex': False},
             {'t_ms': 100.0, 'mark': 'tts', 'state': 'start', 'turn': 1, 'seg': 0},
             {'t_ms': 600.0, 'mark': 'tts', 'state': 'start', 'turn': 1, 'seg': 1},
             {'t_ms': 1100.0, 'mark': 'tts', 'state': 'end', 'turn': 1, 'seg': 0},
             {'t_ms': 1600.0, 'mark': 'tts', 'state': 'end', 'turn': 1, 'seg': 1}]
    assert E.classify(chong)['tai_nghe']['loa_phat_s'] == 1.5
    mo = chong[:3] + [{'t_ms': 5000.0, 'mark': 'session_start', 'half_duplex': False},
                      {'t_ms': 6000.0, 'mark': 'tts', 'state': 'start', 'turn': 1, 'seg': 0},
                      {'t_ms': 6400.0, 'mark': 'tts', 'state': 'stopped', 'turn': 1, 'seg': 0},
                      {'t_ms': 9000.0, 'mark': 'tts', 'state': 'start', 'turn': 2, 'seg': 0}]
    assert E.classify(mo)['tai_nghe']['loa_phat_s'] == 0.4, 'phần mở dở trước khi nối lại và cuối trace không tính'


def test_open_trace_rejects_symlink_hardlink_and_nonregular(tmp_path, caplog):
    """Review la-qa R5: không đi theo symlink, từ chối hard link / không phải file thường; đích không bị đổi quyền hay
    ghi thêm. VoiceSession gặp trace hỏng thì tắt trace, phiên vẫn chạy."""
    import asyncio
    import os
    import stat
    import pytest
    from server.voice.session import _open_trace
    from server.voice.tests.test_session import Rig
    dich = tmp_path / 'dich.txt'
    dich.write_text('x', encoding='utf-8')
    os.chmod(dich, 0o644)
    link = tmp_path / 'link.jsonl'
    link.symlink_to(dich)
    with pytest.raises(ValueError):
        _open_trace(str(link))
    cung = tmp_path / 'cung.jsonl'
    os.link(dich, cung)
    with pytest.raises(ValueError, match='hard link'):
        _open_trace(str(cung))
    with pytest.raises(ValueError):
        _open_trace(str(tmp_path))                      # thư mục, không phải file
    assert dich.read_text(encoding='utf-8') == 'x' and stat.S_IMODE(dich.stat().st_mode) == 0o644

    async def go():
        r = Rig(vad_trace_path=str(link))
        s = r.make()
        tr = s._trace
        await s.close()
        return tr
    assert asyncio.run(go()) is None
    assert any('tắt vad_trace' in m for m in caplog.messages)


def test_open_trace_new_parent_dirs_are_0700(tmp_path):
    import stat
    from server.voice.session import _open_trace
    import os
    os.chmod(tmp_path, 0o755)
    p = tmp_path / 'a' / 'b' / 'c' / 't.jsonl'
    _open_trace(str(p)).close()
    for d in (tmp_path / 'a', tmp_path / 'a' / 'b', tmp_path / 'a' / 'b' / 'c'):
        assert stat.S_IMODE(d.stat().st_mode) == 0o700, d
    assert stat.S_IMODE(tmp_path.stat().st_mode) == 0o755, 'thư mục có sẵn không bị đổi quyền'


def test_trace_io_errors_never_break_voice_session(tmp_path, monkeypatch, caplog):
    """Review la-qa (697609a): lỗi mkdir (PermissionError) và FIFO không có reader không được làm hỏng/treo phiên voice;
    log chỉ có loại lỗi, không có đường dẫn."""
    import asyncio
    import os
    import threading
    from pathlib import Path
    import pytest
    from server.voice.session import _open_trace
    from server.voice.tests.test_session import Rig
    # 1) mkdir lỗi quyền
    def cam(self, *a, **k):
        raise PermissionError('denied')
    monkeypatch.setattr(Path, 'mkdir', cam)
    p = tmp_path / 'moi' / 't.jsonl'
    with pytest.raises(ValueError, match='PermissionError'):
        _open_trace(str(p))

    async def go(path):
        r = Rig(vad_trace_path=str(path))
        s = r.make()
        tr = s._trace
        await s.close()
        return tr
    assert asyncio.run(go(p)) is None
    monkeypatch.undo()
    # 2) FIFO không có reader: báo lỗi ngay, không treo
    fifo = tmp_path / 'fifo.jsonl'
    os.mkfifo(fifo)
    kq = {}
    th = threading.Thread(target=lambda: kq.update(r=_try(_open_trace, str(fifo))), daemon=True)
    th.start()
    th.join(2)
    assert not th.is_alive(), 'mở FIFO bị treo'
    assert isinstance(kq['r'], ValueError)
    assert asyncio.run(go(fifo)) is None
    assert all(str(tmp_path) not in m for m in caplog.messages), 'log không chứa đường dẫn'
    assert sum('tắt vad_trace' in m for m in caplog.messages) >= 2


def _try(f, *a):
    try:
        return f(*a)
    except Exception as e:  # noqa: BLE001
        return e


def test_sessions_keyed_by_session_id():
    """Cùng session_id bật lại (dừng rồi Bắt đầu) giữ chung khoá lượt; session_id khác thì tách."""
    m = [{'t_ms': 0.0, 'mark': 'session_start', 'session_id': 'A', 'half_duplex': False},
         {'t_ms': 10.0, 'mark': 'utterance', 'turn': 3, 'rejected': None},
         {'t_ms': 20.0, 'mark': 'session_start', 'session_id': 'B', 'half_duplex': False},
         {'t_ms': 100.0, 'mark': 'tts', 'state': 'start', 'turn': 2, 'seg': 0},
         {'t_ms': 150.0, 'mark': 'speech_start', 'barge_in': True, 'turn': 3},
         {'t_ms': 151.0, 'mark': 'tts', 'state': 'stopped', 'turn': 2, 'seg': 0}]
    r = E.classify(m)['tai_nghe']
    assert (r['dang_phat'], r['gia_dang_phat'], r['that_dang_phat']) == (1, 1, 0), 'utterance lượt 3 của A không tính cho B'

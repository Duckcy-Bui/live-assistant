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

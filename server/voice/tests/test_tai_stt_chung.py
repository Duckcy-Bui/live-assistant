"""Test CPU harness server/voice/spike/tai_stt_chung.py (--mock): hai VoiceSession dùng chung một model giả có khoá
chung → lần Whisper chồng nhau phải chờ nhau; một phiên thì không. VAD thật, không GPU/cổng/API. Chạy nhanh (tăng tốc)."""
import json

from server.voice.spike import tai_stt_chung as T


def test_mock_hai_phien_chung_model_xep_hang(tmp_path):
    ra = tmp_path / 'tai.json'
    assert T.main(['--mock', '--he-so', '0.4', '--so-cau', '1', '--enter-s', '0.8', '--nghi-s', '0.6',
                   '--tang-toc', '4', '--hint', '0', '--lech', 'none', '0', '--ra', str(ra)]) == 0
    d = json.loads(ra.read_text())
    mot, hai = d['kich_ban']['hint0_mot_phien'], d['kich_ban']['hint0_hai_phien_lech0.0']
    assert mot['tom_tat']['co_utt'] == 1 and hai['tom_tat']['co_utt'] == 2
    don = 0.4 * 476
    assert all(g['ms'] < don * 1.6 for g in mot['goi']), 'một phiên: không chờ ai'
    # hai phiên cùng lúc: model giả chỉ chạy một lần một lúc → lần chạy sau dài hơn (gồm thời gian chờ)
    goi = sorted(hai['goi'], key=lambda g: g['t0'])
    assert {g['phien'] for g in goi} == {'pc', 'dt'}
    assert max(g['ms'] for g in goi) > don * 1.4
    assert all(set(c) >= {'phien', 'preview_ms', 'enter_ms', 'stt_source', 'co_utt'} for c in hai['cau'])
    assert 'Câu giả' not in json.dumps(d['kich_ban']['hint0_mot_phien']['tom_tat'], ensure_ascii=False)


def test_gpu_khong_cho_tang_toc(tmp_path, capsys):
    assert T.main(['--gpu', '--tang-toc', '2', '--ra', str(tmp_path / 'x.json')]) == 2


def test_mock_khoa_chung_lap_va_ghi_tung_kich_ban(tmp_path):
    ra = tmp_path / 'tai.json'
    assert T.main(['--mock', '--he-so', '0.3', '--so-cau', '1', '--enter-s', '0.8', '--nghi-s', '0.5', '--tang-toc', '4',
                   '--hint', '0', '--lech', '0', '--lap', '2', '--khoa-chung', '--ra', str(ra)]) == 0
    d = json.loads(ra.read_text())
    assert d['khoa_chung'] is True and set(d['kich_ban']) == {'hint0_hai_phien_lech0.0_lan1', 'hint0_hai_phien_lech0.0_lan2'}
    for k in d['kich_ban'].values():
        t = k['tom_tat']
        assert t['co_utt'] == 2 and t['stt_timeout'] == 0 and t['voice_error'] == 0
        assert all({'bat_dau', 'ket_thuc', 'ms'} <= set(g) for g in k['goi'])

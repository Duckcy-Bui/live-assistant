"""Test CPU android/tools/cap_wer.py và cap-thu.sh (QA review bbfc8dd, lead 11:44/11:45): run-as thay /sdcard, id trùng
/ id lạ / by-loai-mode ngoài danh sách thì không chấm và không in giá trị lạ, file chấm tạo mới O_EXCL 600 (có sẵn,
hardlink, symlink thì lỗi, không ghi đè). adb GIẢ, không máy thật, không cổng mạng.
Chạy: python -m pytest android/tools/tests"""
import csv
import json
import os
import stat
import subprocess
import sys
from pathlib import Path

import pytest

GOC = Path(__file__).resolve().parents[3]
TSV = GOC / 'docs/spec/g2-wer-script.tsv'
sys.path.insert(0, str(GOC / 'android/tools'))
sys.path.insert(0, str(GOC))
import cap_wer  # noqa: E402

CAU = list(csv.DictReader(open(TSV, encoding='utf-8'), delimiter='\t'))
BI_MAT = 'OWNER_TEXT_FIXTURE_DO_NOT_PRINT'


def ghi(p: Path, dong):
    p.write_text(''.join(json.dumps(d, ensure_ascii=False) + '\n' for d in dong), encoding='utf-8')
    return p


def dung(r, loai='final', by='silence'):
    return {'id': r['id'], 'profile': r['profile'], 'text': r['reference'], 'by': by, 'loai': loai,
            'co_tieng_ms': 1800, 'het_tieng_ms': 5000, 'chot_ms': 10200, 'gui_ngay_ms': None, 'mode': 'cap'}


def khong_cham(tmp_path, capsys, dong, ten):
    f = ghi(tmp_path / ten, dong)
    rc = cap_wer.main([str(f)])
    o = capsys.readouterr()
    assert rc == 2 and not f.with_suffix('.cham.json').exists()
    assert BI_MAT not in o.out + o.err, 'không in giá trị lạ'
    return o.err


def test_cham_dung_bo_30_cau_va_cau_khong_chu_van_tinh(tmp_path, capsys):
    f = ghi(tmp_path / 'cap-30-20261024-120000.jsonl', [dung(r) for r in CAU[:29]])
    assert cap_wer.main([str(f)]) == 0
    out = capsys.readouterr().out
    assert '30 câu, 379 từ' in out and "('W30', 'thieu')" in out
    for r in CAU:
        assert r['reference'] not in out, 'không in chữ'
    assert stat.S_IMODE(os.stat(f.with_suffix('.cham.json')).st_mode) == 0o600


def test_trung_id_id_la_va_truong_ngoai_danh_sach_khong_cham(tmp_path, capsys):
    d = [dung(r) for r in CAU]
    assert 'trùng id W04' in khong_cham(tmp_path, capsys, d + [dict(d[3], text='khác')], 'trung.jsonl')
    assert "['id']" in khong_cham(tmp_path, capsys, d + [dict(d[0], id=BI_MAT)], 'la.jsonl')
    assert "['by']" in khong_cham(tmp_path, capsys, [dict(d[0], by=BI_MAT)] + d[1:], 'by.jsonl')
    assert "['loai']" in khong_cham(tmp_path, capsys, [dict(d[0], loai=BI_MAT)] + d[1:], 'loai.jsonl')
    assert "['mode']" in khong_cham(tmp_path, capsys, [dict(d[0], mode='may')] + d[1:], 'mode.jsonl')
    assert "['chot_ms']" in khong_cham(tmp_path, capsys, [dict(d[0], chot_ms=True)] + d[1:], 'so.jsonl')
    f = tmp_path / 'hong.jsonl'
    f.write_text(BI_MAT + '\n')
    assert cap_wer.main([str(f)]) == 2
    o = capsys.readouterr()
    assert 'không phải JSON' in o.err and BI_MAT not in o.out + o.err


def test_file_cham_co_san_hardlink_symlink_thi_loi_khong_ghi_de(tmp_path):
    f = ghi(tmp_path / 'cap-30-20261024-120001.jsonl', [dung(r) for r in CAU])
    ra = f.with_suffix('.cham.json')
    ra.write_text('cũ')
    ra.chmod(0o644)
    assert cap_wer.main([str(f)]) == 2
    assert ra.read_text() == 'cũ' and stat.S_IMODE(os.stat(ra).st_mode) == 0o644, 'không truncate, không đổi'
    ra.unlink()
    goc = tmp_path / 'sentinel'
    goc.write_text('giữ nguyên')
    os.link(goc, ra)                                              # hardlink tới file khác
    assert cap_wer.main([str(f)]) == 2 and goc.read_text() == 'giữ nguyên'
    ra.unlink()
    ra.symlink_to(goc)
    assert cap_wer.main([str(f)]) == 2 and goc.read_text() == 'giữ nguyên'


def test_rejected_giu_ma_cau_ly_do_dem_va_van_tinh_wer(tmp_path, capsys):
    dong = [dung(r) for r in CAU]
    ma = ['empty', 'too_short', 'no_speech', 'low_confidence', 'hallucination', 'stt_error', 'unknown', 'hallucination']
    for i, ly_do in enumerate(ma):
        dong[i] = dict(dong[i], loai='rejected', text=BI_MAT, ly_do=ly_do)
    f = ghi(tmp_path / 'ly-do.jsonl', dong)
    assert cap_wer.main([str(f)]) == 0
    out = capsys.readouterr().out
    kq = json.loads(f.with_suffix('.cham.json').read_text())
    assert kq['rejected_theo_ly_do'] == {**dict.fromkeys(ma, 1), 'hallucination': 2}
    assert [(r['id'], r['ly_do']) for r in kq['khong_chu']] == [(CAU[i]['id'], m) for i, m in enumerate(ma)]
    assert [r['ly_do'] for r in kq['cau'][:len(ma)]] == ma
    assert kq['tong']['sentences'] == 30 and kq['tong']['words'] == 379
    assert kq['tong']['wer'] > 0 and kq['tong']['del'] > 0
    assert BI_MAT not in out + f.with_suffix('.cham.json').read_text()
    assert "('W05', 'hallucination')" in out and "'hallucination': 2" in out


def test_file_cu_thieu_ly_do_giu_null_khong_suy_ly_do(tmp_path, capsys):
    dong = [dung(r) for r in CAU]
    dong[18] = dict(dong[18], loai='rejected', text='')
    f = ghi(tmp_path / 'cu.jsonl', dong)
    kq = cap_wer.cham(f, TSV, GOC / 'profiles/manifest.toml')
    assert kq['khong_chu'] == [{'id': 'W19', 'loai': 'rejected', 'ly_do': None}]
    assert kq['cau'][18]['ly_do'] is None
    assert kq['rejected_theo_ly_do'] == {'khong_ghi_nhan': 1}
    # Thêm ly_do=null tường minh vẫn giữ nguyên điểm và trạng thái chưa biết.
    ghi(f, [dict(r, ly_do=None) for r in dong])
    assert cap_wer.cham(f, TSV, GOC / 'profiles/manifest.toml') == kq


@pytest.mark.parametrize('ly_do', [BI_MAT, 'hallucination\n' + BI_MAT, '', 123, True, [], {}])
def test_ly_do_khong_phai_ma_allowlist_khong_cham_khong_in(tmp_path, capsys, ly_do):
    d = dict(dung(CAU[0]), loai='rejected', ly_do=ly_do)
    assert "['ly_do']" in khong_cham(tmp_path, capsys, [d], 'ly-do-la.jsonl')


def test_ly_do_chi_duoc_co_tren_rejected(tmp_path, capsys):
    for loai in ('final', 'het_han', 'mat_cap', 'dung', 'mic_loi'):
        assert "['ly_do']" in khong_cham(tmp_path, capsys,
            [dict(dung(CAU[0]), loai=loai, ly_do='no_speech')], f'{loai}.jsonl')


ADB_GIA = r'''#!/bin/bash
echo "ARGS $*" >> "$ADB_LOG"
case "$1" in
  devices) printf 'List of devices attached\nR7AY70F3DPT\tdevice\n';;
  shell) if [[ "$2" == *"cat > files/a2/in/wer-30.tsv"* ]]; then cat > "$ADB_NHAN"; fi
         if [[ "$2" == *"ls -t files/a2/out"* ]]; then printf 'cap-30-20261024-120000.jsonl\r\nkhac.txt\r\n'; fi;;
  exec-out) cat "$ADB_FILE";;
esac
'''


def test_cap_thu_day_va_keo_qua_run_as(tmp_path):
    goc = tmp_path / 'goc'
    (goc / 'android/tools').mkdir(parents=True)
    (goc / 'docs/spec').mkdir(parents=True)
    for f in ('cap-thu.sh', 'cap_wer.py'):
        (goc / 'android/tools' / f).write_bytes((GOC / 'android/tools' / f).read_bytes())
    (goc / 'docs/spec/g2-wer-script.tsv').write_bytes(TSV.read_bytes())
    (goc / 'profiles').mkdir()
    (goc / 'profiles/manifest.toml').write_bytes((GOC / 'profiles/manifest.toml').read_bytes())
    (goc / 'server').symlink_to(GOC / 'server')
    sdk = tmp_path / 'sdk/platform-tools'
    sdk.mkdir(parents=True)
    (sdk / 'adb').write_text(ADB_GIA)
    (sdk / 'adb').chmod(0o755)
    log, nhan = tmp_path / 'adb.log', tmp_path / 'nhan.tsv'
    ket = ghi(tmp_path / 'tren-may.jsonl', [dung(r) for r in CAU])
    env = {**os.environ, 'ANDROID_HOME': str(tmp_path / 'sdk'), 'ADB_LOG': str(log), 'ADB_NHAN': str(nhan),
           'ADB_FILE': str(ket), 'PATH': f"{Path(sys.executable).parent}:{os.environ['PATH']}"}
    sh = goc / 'android/tools/cap-thu.sh'
    r = subprocess.run(['bash', str(sh), 'day'], env=env, capture_output=True, text=True, timeout=10)
    assert r.returncode == 0 and 'Đã đẩy 30 câu' in r.stdout
    assert nhan.read_bytes() == TSV.read_bytes(), 'bộ câu đi qua stdin của run-as'
    r = subprocess.run(['bash', str(sh), 'keo'], env=env, capture_output=True, text=True, timeout=20)
    assert r.returncode == 0, r.stdout + r.stderr
    assert 'WER 0.0' in r.stdout
    a = log.read_text()
    assert '/sdcard' not in a and 'pull' not in a
    assert 'exec-out run-as vn.live.assistant cat files/a2/out/cap-30-20261024-120000.jsonl' in a
    ra = goc / 'android/a2-ket-qua'
    assert stat.S_IMODE(os.stat(ra).st_mode) == 0o700
    assert stat.S_IMODE(os.stat(ra / 'cap-30-20261024-120000.jsonl').st_mode) == 0o600
    r = subprocess.run(['bash', str(sh), 'keo'], env=env, capture_output=True, text=True, timeout=20)
    assert r.returncode == 1 and 'không ghi đè' in r.stdout, 'kéo lại khi đã có file: lỗi'

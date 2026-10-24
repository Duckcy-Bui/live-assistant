"""L-61 bài thử đường cáp (docs/spike/android-stt-usb-thu.md): chấm a2/out/cap-30-*.jsonl của màn A2 nút 5 với bộ
WER dự án (docs/spec/g2-wer-script.tsv, 30 câu / 379 từ) bằng ĐÚNG server.voice.wer (score_row + summarize như
wer_session). Câu không có chữ (rejected / het_han / mat_cap / thiếu) vẫn tính với chữ rỗng, không bỏ câu.
Chỉ in số và mã câu, không in chữ nhận được. Kết quả chấm đầy đủ ghi cạnh file vào (*.cham.json, tạo mới quyền 600,
có sẵn thì lỗi). Trùng id hoặc id lạ thì không chấm (thoát 2).
ly_do chỉ nhận mã STT trong danh sách; rejected thiếu trường/null ở file cũ giữ null, đếm khong_ghi_nhan.
Cách dùng: python3 android/tools/cap_wer.py <cap-30-….jsonl> [--tsv docs/spec/g2-wer-script.tsv]
"""
import argparse
import json
import os
import sys
from collections import Counter
from pathlib import Path

GOC = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(GOC))
from server.voice.wer import load_profiles, load_tsv, score_row, summarize  # noqa: E402


def p(a, q):
    a = sorted(a)
    return a[min(len(a) - 1, int(q * len(a)))] if a else None


BY = {'silence', 'word', 'key', None}                       # giá trị hợp lệ của 'by' (giao thức /stt)
LOAI = {'final', 'rejected', 'het_han', 'mat_cap', 'dung', 'mic_loi'}
SO = ('co_tieng_ms', 'het_tieng_ms', 'chot_ms', 'gui_ngay_ms')
LY_DO = {'empty', 'too_short', 'no_speech', 'low_confidence', 'hallucination', 'stt_error', 'unknown'}


def doc_ket_qua(ket_qua: Path, id_hop_le: set[str]) -> dict:
    """Kiểm từng dòng (QA review bbfc8dd): id trùng / id lạ / by, loai, mode ngoài danh sách / kiểu sai → ValueError.
    Thông báo lỗi chỉ có số dòng và tên trường, không chép giá trị (có thể là chữ chủ dự án)."""
    theo_id, loi = {}, []
    for so, line in enumerate(ket_qua.read_text(encoding='utf-8').splitlines(), 1):
        if not line.strip():
            continue
        try:
            r = json.loads(line)
        except ValueError:
            loi.append(f'dòng {so}: không phải JSON'); continue
        if not isinstance(r, dict):
            loi.append(f'dòng {so}: không phải object'); continue
        sai = [k for k, ok in (('id', r.get('id') in id_hop_le), ('by', r.get('by') in BY),
                               ('loai', r.get('loai') in LOAI), ('mode', r.get('mode', 'cap') == 'cap'),
                               ('text', isinstance(r.get('text', ''), str)),
                               ('ly_do', r.get('ly_do') is None or
                                (r.get('loai') == 'rejected' and isinstance(r['ly_do'], str) and r['ly_do'] in LY_DO)),
                               *((k, r.get(k) is None or (type(r.get(k)) is int)) for k in SO)) if not ok]
        if sai:
            loi.append(f"dòng {so}: trường không hợp lệ {sai}"); continue
        if r['id'] in theo_id:
            loi.append(f"dòng {so}: trùng id {r['id']}"); continue     # id đã kiểm thuộc bộ câu (W01…): in được
        theo_id[r['id']] = r
    if loi:
        raise ValueError('; '.join(loi[:10]) + (f' (+{len(loi) - 10} lỗi)' if len(loi) > 10 else ''))
    return theo_id


def cham(ket_qua: Path, tsv: Path, manifest: Path) -> dict:
    items = load_tsv(tsv)
    profiles = load_profiles(manifest)
    theo_id = doc_ket_qua(ket_qua, {it.id for it in items})
    rows, khong_chu = [], []
    for it in items:
        r = theo_id.get(it.id)
        hyp = (r or {}).get('text') or ''
        if not r or r.get('loai') != 'final' or not hyp.strip():
            khong_chu.append({'id': it.id, 'loai': (r or {}).get('loai', 'thieu'), 'ly_do': (r or {}).get('ly_do')})
        row = score_row(it, hyp if r and r.get('loai') == 'final' else '', profiles.get(it.profile))
        row['by'] = (r or {}).get('by')
        row['ly_do'] = (r or {}).get('ly_do')
        rows.append(row)
    tom = summarize(rows)
    # độ trễ trên đồng hồ ĐIỆN THOẠI: chốt bằng im (L-17) tính từ lúc PC báo hết tiếng; bấm Gửi tính từ lúc bấm
    im = [r['chot_ms'] - r['het_tieng_ms'] for r in theo_id.values()
          if r.get('loai') == 'final' and r.get('by') == 'silence' and r.get('het_tieng_ms') is not None]
    gui = [r['chot_ms'] - r['gui_ngay_ms'] for r in theo_id.values()
           if r.get('loai') == 'final' and r.get('gui_ngay_ms') is not None and r.get('chot_ms') is not None]
    return {'file': ket_qua.name, 'tsv': str(tsv.relative_to(GOC)) if tsv.is_relative_to(GOC) else str(tsv),
            'tong': tom['overall'], 'theo_ho_so': tom['by_profile'], 'khong_chu': khong_chu,
            'rejected_theo_ly_do': dict(Counter(r.get('ly_do') or 'khong_ghi_nhan'
                                              for r in theo_id.values() if r['loai'] == 'rejected')),
            'by': {b: sum(1 for r in rows if r['by'] == b) for b in {r['by'] for r in rows}},
            'tre_im_ms': {'n': len(im), 'p50': p(im, .5), 'p90': p(im, .9)},
            'tre_gui_ngay_ms': {'n': len(gui), 'p50': p(gui, .5), 'p90': p(gui, .9)},
            'tu_nghe_sai': {k: v for k, v in tom['misheard_terms'].items()},
            'cau': rows}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('ket_qua', type=Path)
    ap.add_argument('--tsv', type=Path, default=GOC / 'docs/spec/g2-wer-script.tsv')
    ap.add_argument('--manifest', type=Path, default=GOC / 'profiles/manifest.toml')
    a = ap.parse_args(argv)
    try:
        kq = cham(a.ket_qua, a.tsv, a.manifest)
    except ValueError as e:
        print(f'Không chấm: {e}', file=sys.stderr)
        return 2
    ra = a.ket_qua.with_suffix('.cham.json')
    try:                            # tạo mới 600; có sẵn thì lỗi, không ghi đè giữ quyền cũ (QA review bbfc8dd, lead 11:44)
        fd = os.open(ra, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    except FileExistsError:
        print(f'Không chấm: đã có {ra.name}; xoá hoặc chuyển đi rồi chấm lại.', file=sys.stderr)
        return 2
    with os.fdopen(fd, 'w', encoding='utf-8') as f:
        json.dump(kq, f, ensure_ascii=False, indent=1)
    t = kq['tong']
    print(f"{kq['file']}: {t['sentences']} câu, {t['words']} từ; WER {t['wer']} "
          f"(thay {t['sub']} + bỏ {t['del']} + thêm {t['ins']})")
    for hs, v in kq['theo_ho_so'].items():
        print(f"  {hs}: {v['sentences']} câu, WER {v['wer']}")
    print(f"  không có chữ: {[(k['id'], k['loai']) for k in kq['khong_chu']]}; chốt: {kq['by']}")
    print(f"  rejected (mã câu, lý do): {[(k['id'], k['ly_do']) for k in kq['khong_chu'] if k['loai'] == 'rejected']}; "
          f"theo lý do: {kq['rejected_theo_ly_do']}")
    print(f"  trễ chốt bằng im (từ lúc PC báo hết tiếng) p50 {kq['tre_im_ms']['p50']} / p90 {kq['tre_im_ms']['p90']} ms "
          f"(n={kq['tre_im_ms']['n']}); bấm Gửi p50 {kq['tre_gui_ngay_ms']['p50']} / p90 {kq['tre_gui_ngay_ms']['p90']} ms "
          f"(n={kq['tre_gui_ngay_ms']['n']})")
    print(f"  chi tiết (có chữ, quyền 600, không commit): {ra}")
    return 0


if __name__ == '__main__':
    sys.exit(main())

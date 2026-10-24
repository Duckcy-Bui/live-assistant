"""A2 (L-58, la-voice): chấm WER kết quả nhận dạng trên điện thoại (bo-cau-*.jsonl) với câu gốc của bộ fixture tổng
hợp tests/fixtures/tts/manifest.json, bằng đúng server.voice.wer.score của bản máy tính. Chỉ in số + tên file.

    python3 android/tools/a2_wer.py <bo-cau.jsonl> tests/fixtures/tts/manifest.json [--json]
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from server.voice.wer import score  # noqa: E402


def cham(ket_qua: Path, manifest: Path) -> dict:
    ds = json.loads(manifest.read_text(encoding='utf-8'))
    goc = {Path(x['file']).stem: x['text'] for x in ds if x.get('file') and x.get('text')}
    theo_sid = {x['sid']: x['text'] for x in ds if x.get('sid') and x.get('text')}   # đọc trực tiếp: câu theo sid
    dong, n, loi, thieu, rong = [], 0, 0, [], 0
    nguon = {}
    for line in ket_qua.read_text(encoding='utf-8').splitlines():
        if not line.strip():
            continue
        r = json.loads(line)
        stem = Path(r.get('file', '')).stem
        ref = theo_sid.get(r['sid']) if r.get('sid') else goc.get(stem)
        if ref is None:
            thieu.append(stem)
            continue
        if not r.get('ok'):
            dong.append({'file': stem, 'ok': False, 'error': r.get('error')})
            continue
        # Từ 23:3x app ghi text_source (final/segments/partial/none). File cũ không có: text rỗng mà có partial_last
        # thì chấm trên partial_last (A06 23:28: onResults cuối rỗng, kết quả tạm đúng nội dung) và ghi nguồn rõ.
        hyp, src = (r.get('text') or '').strip(), r.get('text_source')
        if not hyp and (r.get('partial_last') or '').strip():
            hyp, src = r['partial_last'].strip(), 'partial'
        src = src or ('final' if hyp else 'none')
        nguon[src] = nguon.get(src, 0) + 1
        if not hyp:
            rong += 1
        s = score(ref, hyp)
        n += s.n
        loi += s.errors
        dong.append({'file': stem, 'ok': True, 'n': s.n, 'errors': s.errors, 'wer': round(s.wer, 3), 'nguon': src,
                     'ms_after_audio_end': r.get('ms_after_audio_end'), 'audio_s': r.get('audio_s'),
                     'nghe_thay_tieng': 'begin_speech_ms' in r, 'rms_max': r.get('rms_max'), 'partial_n': r.get('partial_n'),
                     'result_ms': r.get('result_ms')})
    tre = sorted(d['ms_after_audio_end'] for d in dong if d.get('ok') and d.get('ms_after_audio_end') is not None)
    p = lambda q: tre[min(len(tre) - 1, int(q * len(tre)))] if tre else None   # noqa: E731
    return {'cau': len(dong), 'ok': sum(d['ok'] for d in dong), 'ok_rong': rong, 'nguon_chu': nguon,
            'nghe_thay_tieng': sum(1 for d in dong if d.get('nghe_thay_tieng')),
            'wer_tong': round(loi / n, 4) if n else None,
            'tu': n, 'loi': loi, 'tre_ms_p50': p(0.5), 'tre_ms_p90': p(0.9), 'khong_co_cau_goc': thieu,
            'tung_cau': dong}


if __name__ == '__main__':
    kq = cham(Path(sys.argv[1]), Path(sys.argv[2]))
    if '--json' in sys.argv:
        print(json.dumps(kq, ensure_ascii=False, indent=1))
    else:
        print(f"Câu: {kq['cau']}, có kết quả: {kq['ok']} (rỗng {kq['ok_rong']}, nghe thấy tiếng {kq['nghe_thay_tieng']}, "
              f"nguồn chữ {kq['nguon_chu']}); "
              f"WER tổng {kq['wer_tong']} ({kq['loi']}/{kq['tu']} từ); "
              f"trễ sau hết âm p50 {kq['tre_ms_p50']} ms, p90 {kq['tre_ms_p90']} ms")
        for d in kq['tung_cau']:
            print(f"  {d['file']}: " + (f"WER {d['wer']} ({d['errors']}/{d['n']}), trễ {d['ms_after_audio_end']} ms, "
                                       f"tiếng {d['nghe_thay_tieng']}, rms_max {d['rms_max']}, partial {d['partial_n']}"
                                       if d['ok'] else f"lỗi {d['error']}"))

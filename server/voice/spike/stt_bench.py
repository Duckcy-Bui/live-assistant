"""T1.1: đo faster-whisper large-v3-turbo trên GPU với các mẫu TTS trong tests/fixtures/tts/.

Đo: thời gian nạp model, VRAM, thời gian nhận dạng mỗi câu, WER so với câu gốc
(có và không có initial_prompt chứa từ kỹ thuật). Không gọi API ngoài.

Chạy:  .venv/bin/python server/voice/spike/stt_bench.py [--compute float16] [--beam 1] [--json out.json]
"""
import argparse, json, os, re, subprocess, sys, time, unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
FIX = ROOT / 'tests/fixtures/tts'
MODELS = Path(os.environ.get('LA_MODELS_DIR', ROOT.parents[1] / 'models' if ROOT.parent.name == '.worktrees' else ROOT / 'models'))
TECH_PROMPT = ('Trợ lý lập trình. Từ hay gặp: README, npm install, node_modules, PATH, config, VS Code, handleSubmit, '
               'commit, push, branch, pull request, GitHub, Docker, container, crash, RAM, memory limit, API, JSON, '
               'parse, response, data.')


def ensure_cuda_libs():
    """ctranslate2 cần libcublas/libcudnn từ gói nvidia-* trong venv; nạp qua LD_LIBRARY_PATH rồi exec lại."""
    import importlib.util
    dirs = []
    for pkg in ('nvidia.cublas', 'nvidia.cudnn', 'nvidia.cuda_nvrtc'):
        spec = importlib.util.find_spec(pkg)
        if spec and spec.submodule_search_locations:
            dirs.append(str(Path(list(spec.submodule_search_locations)[0]) / 'lib'))
    cur = os.environ.get('LD_LIBRARY_PATH', '')
    if all(d in cur for d in dirs):
        return
    os.environ['LD_LIBRARY_PATH'] = ':'.join(dirs + ([cur] if cur else []))
    os.execv(sys.executable, [sys.executable] + sys.argv)


def gpu_used_mib():
    r = subprocess.run(['nvidia-smi', '--query-gpu=memory.used', '--format=csv,noheader,nounits'],
                       capture_output=True, text=True)
    return int(r.stdout.split()[0])


def load_pcm16k(path):
    import numpy as np
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(path), '-f', 'f32le', '-ac', '1', '-ar', '16000', '-'],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32)


def norm(s):
    s = unicodedata.normalize('NFC', s.lower())
    s = re.sub(r'[^\w\s]|_', ' ', s)
    s = re.sub(r'\b2\s?gb\b', 'hai gigabyte', s)  # TTS đọc "hai gigabyte", Whisper hay viết "2GB"
    return ' '.join(s.split())


def main():
    ensure_cuda_libs()
    from faster_whisper import WhisperModel
    import jiwer

    ap = argparse.ArgumentParser()
    ap.add_argument('--model', default='large-v3-turbo')
    ap.add_argument('--compute', default='float16')
    ap.add_argument('--beam', type=int, default=1)
    ap.add_argument('--json')
    a = ap.parse_args()

    manifest = [r for r in json.loads((FIX / 'manifest.json').read_text()) if 'error' not in r]
    MODELS.mkdir(parents=True, exist_ok=True)
    v0 = gpu_used_mib()
    t0 = time.monotonic()
    model = WhisperModel(a.model, device='cuda', compute_type=a.compute, download_root=str(MODELS), local_files_only=True)
    load_s = time.monotonic() - t0
    v_load = gpu_used_mib() - v0

    audio = {r['file']: load_pcm16k(FIX / r['file']) for r in manifest}
    # Làm nóng GPU, không tính giờ.
    list(model.transcribe(next(iter(audio.values())), language='vi', beam_size=a.beam)[0])

    rows = []; peak = v_load
    for r in manifest:
        for label, prompt in (('plain', None), ('prompt', TECH_PROMPT)):
            t = time.monotonic()
            segs, _ = model.transcribe(audio[r['file']], language='vi', beam_size=a.beam,
                                       initial_prompt=prompt, condition_on_previous_text=False)
            text = ' '.join(s.text.strip() for s in segs)
            dt = time.monotonic() - t
            peak = max(peak, gpu_used_mib() - v0)
            wer = jiwer.wer(norm(r['text']), norm(text))
            rows.append({'file': r['file'], 'mode': label, 'audio_s': r['audio_s'], 'stt_s': round(dt, 3),
                         'rtf': round(dt / r['audio_s'], 3), 'wer': round(wer, 3), 'hyp': text, 'ref': r['text']})
            print(f"{label:6} {dt:5.2f}s wer={wer:.2f} {r['file']}\n        -> {text}", flush=True)

    def summary(mode):
        xs = [x for x in rows if x['mode'] == mode]
        return {'n': len(xs), 'stt_s_mean': round(sum(x['stt_s'] for x in xs) / len(xs), 3),
                'stt_s_max': max(x['stt_s'] for x in xs),
                'wer_mean': round(sum(x['wer'] for x in xs) / len(xs), 3),
                'files_wer_le_0.1': sum(x['wer'] <= 0.1 for x in xs)}

    by_tts = {}
    for x in rows:
        if x['mode'] == 'prompt':
            by_tts.setdefault(x['file'].split('__')[0], []).append(x['wer'])
    by_tts = {k: round(sum(v) / len(v), 3) for k, v in by_tts.items()}

    res = {'model': a.model, 'compute': a.compute, 'beam': a.beam, 'load_s': round(load_s, 1),
           'vram_after_load_mib': v_load, 'vram_peak_mib': peak,
           'plain': summary('plain'), 'prompt': summary('prompt'),
           'wer_prompt_by_tts_model': by_tts, 'rows': rows}
    print(json.dumps({k: v for k, v in res.items() if k != 'rows'}, ensure_ascii=False, indent=1))
    if a.json:
        Path(a.json).write_text(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()

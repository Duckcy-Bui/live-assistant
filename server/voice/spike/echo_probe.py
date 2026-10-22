"""T1.1: đo tiếng vọng: phát 1 mẫu TTS ra loa/tai nghe mặc định, đồng thời thu micro mặc định.

Đo: mức tiếng lọt vào micro so với nền (dB), và Whisper có "nghe" ra câu trợ lý vừa nói không.
Bản thu chỉ nằm trong thư mục tạm và bị xoá ngay sau khi đo, không lưu, không gửi ra ngoài.
Chỉ chạy khi chủ dự án có mặt, vì nó phát tiếng ra loa và thu âm phòng.

Chạy:  .venv/bin/python server/voice/spike/echo_probe.py --yes-play [--label loa|tai-nghe-bt]
       Có thể chọn thiết bị: --sink <tên node> --source <tên node> (xem `wpctl status`)
"""
import argparse, json, subprocess, sys, tempfile, time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from stt_bench import ensure_cuda_libs, load_pcm16k, norm, MODELS, TECH_PROMPT  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
CLIP = ROOT / 'tests/fixtures/tts/gemini-2.5-flash-preview-tts__Kore__s3.mp3'
REF = 'Bạn commit rồi push lên branch feature, sau đó tạo pull request trên GitHub.'


def db(x):
    return 20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-9)


def main():
    ensure_cuda_libs()
    ap = argparse.ArgumentParser()
    ap.add_argument('--yes-play', action='store_true', help='xác nhận cho phép phát loa và thu micro')
    ap.add_argument('--label', default='mac-dinh')
    ap.add_argument('--sink'); ap.add_argument('--source')
    a = ap.parse_args()
    if not a.yes_play:
        sys.exit('Cần --yes-play: script này phát tiếng ra loa và thu micro.')

    from faster_whisper import WhisperModel
    import jiwer
    with tempfile.TemporaryDirectory() as td:
        rec = Path(td) / 'rec.wav'
        cmd = ['pw-record', '--rate', '16000', '--channels', '1', '--format', 'f32']
        if a.source:
            cmd += ['--target', a.source]
        p = subprocess.Popen(cmd + [str(rec)])
        time.sleep(1.5)  # 1,5 s đầu: tiếng nền
        play = ['pw-play'] + (['--target', a.sink] if a.sink else []) + [str(CLIP)]
        t_play = time.monotonic(); subprocess.run(play, check=True); dur = time.monotonic() - t_play
        time.sleep(0.8)
        p.terminate(); p.wait()
        x = load_pcm16k(rec)
    base, mid = x[: int(1.2 * 16000)], x[int(1.6 * 16000): int((1.5 + dur) * 16000)]
    model = WhisperModel('large-v3-turbo', device='cuda', compute_type='float16', download_root=str(MODELS))
    segs, _ = model.transcribe(x, language='vi', beam_size=5, initial_prompt=TECH_PROMPT,
                               condition_on_previous_text=False, vad_filter=True)
    hyp = ' '.join(s.text.strip() for s in segs)
    res = {'label': a.label, 'noise_dbfs': round(db(base), 1), 'during_play_dbfs': round(db(mid), 1),
           'echo_above_noise_db': round(db(mid) - db(base), 1), 'whisper_heard': hyp,
           'wer_vs_clip': round(jiwer.wer(norm(REF), norm(hyp)) if hyp else 1.0, 3)}
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()

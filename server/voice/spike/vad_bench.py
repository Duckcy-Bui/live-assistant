"""T1.1: thử Silero VAD (bản ONNX có sẵn trong faster-whisper) chạy streaming theo khối 32 ms.

Ghép luồng giả: im lặng + câu nói (mẫu TTS) + im lặng..., có hoặc không thêm nhiễu trắng.
Đo: thời gian chạy mỗi khối trên CPU, lúc phát hiện bắt đầu/kết thúc câu so với thật,
có báo nhầm trên đoạn chỉ có nhiễu không. Không gọi API ngoài.

Chạy:  .venv/bin/python server/voice/spike/vad_bench.py [--silence-ms 500] [--snr 20]
"""
import argparse, json, subprocess, time
from pathlib import Path

import numpy as np
import onnxruntime

ROOT = Path(__file__).resolve().parents[3]
FIX = ROOT / 'tests/fixtures/tts'
SR = 16000
CHUNK = 512  # 32 ms
CTX = 64


class StreamingVad:
    """Silero v6: mỗi lần gọi nhận 512 mẫu mới + 64 mẫu ngữ cảnh của khối trước, giữ state h/c."""

    def __init__(self, threshold=0.5, neg_threshold=0.35, min_silence_ms=500, min_speech_ms=200):
        import faster_whisper
        path = Path(faster_whisper.__file__).parent / 'assets/silero_vad_v6.onnx'
        opts = onnxruntime.SessionOptions()
        opts.inter_op_num_threads = 1
        opts.intra_op_num_threads = 1
        opts.log_severity_level = 4
        self.sess = onnxruntime.InferenceSession(str(path), providers=['CPUExecutionProvider'], sess_options=opts)
        self.th, self.neg = threshold, neg_threshold
        self.min_sil = int(min_silence_ms / 32)
        self.min_sp = int(min_speech_ms / 32)
        self.h = np.zeros((1, 1, 128), np.float32)
        self.c = np.zeros((1, 1, 128), np.float32)
        self.ctx = np.zeros(CTX, np.float32)
        self.in_speech = False; self.run_sp = 0; self.run_sil = 0

    def prob(self, chunk):
        x = np.concatenate([self.ctx, chunk])[None, :]
        out, self.h, self.c = self.sess.run(None, {'input': x, 'h': self.h, 'c': self.c})
        self.ctx = chunk[-CTX:]
        return float(out.reshape(-1)[0])

    def step(self, chunk):
        """Trả về ('start'|'end'|None, prob). 'start' sau min_speech liên tục, 'end' sau min_silence im lặng."""
        p = self.prob(chunk)
        ev = None
        if not self.in_speech:
            self.run_sp = self.run_sp + 1 if p >= self.th else 0
            if self.run_sp >= self.min_sp:
                self.in_speech, self.run_sil, ev = True, 0, 'start'
        else:
            self.run_sil = self.run_sil + 1 if p < self.neg else 0
            if self.run_sil >= self.min_sil:
                self.in_speech, self.run_sp, ev = False, 0, 'end'
        return ev, p


def load(path):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(path), '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32)


def speech_bounds(x):
    """Ranh giới tiếng thật của mẫu TTS sạch: khung 10 ms có RMS > -40 dBFS."""
    f = x[: len(x) // 160 * 160].reshape(-1, 160)
    on = np.where(20 * np.log10(np.sqrt((f ** 2).mean(1)) + 1e-9) > -40)[0]
    return on[0] * 160, (on[-1] + 1) * 160


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--silence-ms', type=int, default=500)
    ap.add_argument('--snr', type=float, default=None, help='thêm nhiễu trắng ở SNR (dB) này')
    ap.add_argument('--json')
    a = ap.parse_args()

    files = ['gemini-2.5-flash-preview-tts__Kore__s1.mp3', 'gpt-4o-mini-tts__coral__s3.mp3',
             'tts-1-hd__nova__s0.mp3', 'gemini-2.5-flash-preview-tts__Kore__s4.mp3']
    gaps = [1.5, 1.2, 2.0, 1.0, 2.5]  # giây im lặng trước mỗi câu, và sau câu cuối
    parts, truth, pos = [], [], 0
    for i, f in enumerate(files):
        sil = np.zeros(int(gaps[i] * SR), np.float32); parts.append(sil); pos += len(sil)
        x = load(FIX / f); b0, b1 = speech_bounds(x)
        truth.append(((pos + b0) / SR, (pos + b1) / SR)); parts.append(x); pos += len(x)
    parts.append(np.zeros(int(gaps[-1] * SR), np.float32))
    sig = np.concatenate(parts)
    if a.snr is not None:
        speech_pow = np.mean(np.concatenate([load(FIX / f) for f in files]) ** 2)
        rng = np.random.default_rng(0)
        sig = sig + rng.normal(0, np.sqrt(speech_pow / 10 ** (a.snr / 10)), len(sig)).astype(np.float32)
    sig = sig[: len(sig) // CHUNK * CHUNK]

    vad = StreamingVad(min_silence_ms=a.silence_ms)
    events, times = [], []
    for i in range(0, len(sig), CHUNK):
        t = time.perf_counter()
        ev, _ = vad.step(sig[i:i + CHUNK])
        times.append(time.perf_counter() - t)
        if ev:
            events.append((ev, round((i + CHUNK) / SR, 3)))

    starts = [t for e, t in events if e == 'start']
    ends = [t for e, t in events if e == 'end']
    rows = []
    for k, (t0, t1) in enumerate(truth):
        s = next((x for x in starts if t0 - 0.3 <= x <= t1), None)
        e = next((x for x in ends if x >= t1 - 0.3), None)
        rows.append({'file': files[k], 'true_start': round(t0, 3), 'true_end': round(t1, 3),
                     'start_lag_ms': None if s is None else round((s - t0) * 1000),
                     'end_lag_ms': None if e is None else round((e - t1) * 1000)})
    times_ms = np.array(times) * 1000
    res = {'silence_ms': a.silence_ms, 'snr_db': a.snr, 'n_chunks': len(times),
           'chunk_ms_mean': round(float(times_ms.mean()), 3), 'chunk_ms_p99': round(float(np.percentile(times_ms, 99)), 3),
           'n_start': len(starts), 'n_end': len(ends), 'n_true': len(truth), 'events': events, 'rows': rows}
    print(json.dumps(res, ensure_ascii=False, indent=1))
    if a.json:
        Path(a.json).write_text(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()

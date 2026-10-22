"""Chế độ WER cục bộ cho buổi nghiệm thu GĐ2: micro → VAD → Whisper, không gọi LLM hay TTS.

Mỗi câu trong docs/spec/g2-wer-script.tsv được hiện ra để người dùng đọc. Công cụ ghi chữ nghe được,
tính WER từng câu và WER tổng, rồi ghi kết quả ra file JSON cục bộ. initial_prompt lấy theo hồ sơ
từ profiles/manifest.toml; câu chuẩn KHÔNG bao giờ được đưa cho Whisper.
Mặc định không lưu âm thanh. Chỉ lưu khi bật rõ --save-audio DIR.

Chạy (từ thư mục gốc repo):
  .venv/bin/python -m server.voice.wer_session --speaker owner                   # micro mặc định
  .venv/bin/python -m server.voice.wer_session --speaker owner --mic-target <node>
  .venv/bin/python -m server.voice.wer_session --speaker tts --files-dir DIR      # chạy thử bằng file <id>.mp3/.wav
Phím khi chạy: r = đọc lại câu này, s = bỏ qua, q = dừng (kết quả đã có vẫn được lưu).

Trước khi thiết kế được duyệt, API có thể đổi.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import select
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

from .config import MAIN_ROOT, REPO_ROOT, SttConfig, VadConfig
from .stt import Stt
from .vad import SR, StreamingVad
from .wer import Item, load_profiles, load_tsv, score_row, summarize

PACKET = 640  # 20 ms PCM s16le 16 kHz, giống gói AUDIO_IN của trang


# ---------- phím ----------

class Keys:
    """Đọc phím không chặn khi stdin là terminal; không phải terminal thì không có phím nào."""

    def __init__(self):
        self.tty = sys.stdin.isatty()
        self.old = None
        if self.tty:
            import termios
            import tty
            self.old = termios.tcgetattr(sys.stdin)
            tty.setcbreak(sys.stdin.fileno())

    def poll(self, timeout: float = 0.0) -> str | None:
        if not self.tty:
            if timeout:
                time.sleep(timeout)
            return None
        r, _, _ = select.select([sys.stdin], [], [], timeout)
        return sys.stdin.read(1).lower() if r else None

    def close(self):
        if self.old is not None:
            import termios
            termios.tcsetattr(sys.stdin, termios.TCSADRAIN, self.old)
            self.old = None


# ---------- nguồn âm thanh ----------

class MicSource:
    """Thu micro bằng pw-record (PCM s16le 16 kHz mono ra stdout). Không ghi gì xuống đĩa."""
    name = 'mic'

    def __init__(self, target: str | None = None):
        cmd = ['pw-record', '--rate', str(SR), '--channels', '1', '--format', 's16']
        if target:
            cmd += ['--target', target]
        self.proc = subprocess.Popen(cmd + ['-'], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        self.fd = self.proc.stdout.fileno()
        os.set_blocking(self.fd, False)

    def read(self, timeout: float) -> bytes | None:
        """Trả dữ liệu mới (có thể rỗng nếu chưa có); None khi nguồn đã hết."""
        r, _, _ = select.select([self.fd], [], [], timeout)
        if not r:
            return b''
        try:
            data = os.read(self.fd, PACKET * 5)
        except BlockingIOError:
            return b''
        return data if data else None

    def drain(self) -> None:
        """Bỏ hết âm thanh đã dồn trong lúc hiện kết quả, để câu sau bắt đầu từ lúc này."""
        while True:
            try:
                if not os.read(self.fd, 65536):
                    return
            except BlockingIOError:
                return

    def start(self, item: Item) -> None:
        self.drain()

    def close(self):
        self.proc.terminate()
        self.proc.wait(timeout=2)


class FileSource:
    """Chạy thử: mỗi câu lấy file <id>.wav/.mp3/.flac trong một thư mục, phát như luồng micro (có im lặng đệm)."""
    name = 'files'

    def __init__(self, directory: Path, realtime: bool = False):
        self.dir = Path(directory)
        self.realtime = realtime
        self.buf = b''

    def _find(self, item: Item) -> Path | None:
        for ext in ('.wav', '.mp3', '.flac', '.ogg'):
            p = self.dir / f'{item.id}{ext}'
            if p.exists():
                return p
        return None

    def start(self, item: Item) -> None:
        p = self._find(item)
        if p is None:
            self.buf = b''
            return
        raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(p), '-f', 's16le', '-ac', '1', '-ar', str(SR), '-'],
                             capture_output=True, check=True).stdout
        pad = lambda s: b'\x00\x00' * int(s * SR)  # noqa: E731
        self.buf = pad(0.5) + raw + pad(2.0)

    def read(self, timeout: float) -> bytes | None:
        if not self.buf:
            return None
        chunk, self.buf = self.buf[:PACKET], self.buf[PACKET:]
        if self.realtime:
            time.sleep(len(chunk) / 2 / SR)
        return chunk

    def drain(self) -> None:
        pass

    def close(self):
        pass


# ---------- một câu ----------

def capture_one(src, vad: StreamingVad, keys: Keys, timeout_s: float, out=print):
    """Chờ một câu nói trọn vẹn. Trả ('audio', np.ndarray) | ('skip',) | ('quit',) | ('timeout',)."""
    vad.reset()
    t0 = time.monotonic()
    started = False
    while True:
        k = keys.poll(0)
        if k in ('s', 'q'):
            return ('skip',) if k == 's' else ('quit',)
        if k == 'r':
            vad.reset(); src.drain(); started = False; t0 = time.monotonic()
            out('   (đọc lại từ đầu)')
        data = src.read(0.05)
        if data is None:
            return ('timeout',)
        for ev in vad.push(data):
            if ev.kind == 'speech_start' and not started:
                started = True
                out('   … đang nghe')
            elif ev.kind == 'speech_end':
                return ('audio', ev.audio)
        if not started and time.monotonic() - t0 > timeout_s:
            return ('timeout',)


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()[:16]


def _git_head() -> str | None:
    r = subprocess.run(['git', '-C', str(REPO_ROOT), 'rev-parse', '--short', 'HEAD'], capture_output=True, text=True)
    return r.stdout.strip() or None


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description='Chế độ WER cục bộ (không gọi LLM/TTS).')
    ap.add_argument('--tsv', type=Path, default=MAIN_ROOT / 'docs/spec/g2-wer-script.tsv')
    ap.add_argument('--manifest', type=Path, default=MAIN_ROOT / 'profiles/manifest.toml')
    ap.add_argument('--speaker', required=True, choices=['owner', 'tts', 'agent', 'other'],
                    help='ai đọc: kết quả của tts/agent phải ghi tách riêng với giọng thật của chủ dự án')
    ap.add_argument('--files-dir', type=Path, help='chạy thử bằng file <id>.mp3/.wav thay cho micro')
    ap.add_argument('--mic-target', help='node micro của PipeWire (xem `wpctl status`); mặc định là micro mặc định')
    ap.add_argument('--only', help='chỉ chạy các mã câu này, ngăn bằng dấu phẩy, vd W01,W02')
    ap.add_argument('--out', type=Path, help='file JSON kết quả (mặc định data/wer/<giờ>-<speaker>.json ở cây chính)')
    ap.add_argument('--save-audio', type=Path, metavar='DIR',
                    help='LƯU âm thanh từng lần đọc thành WAV trong DIR. Mặc định không lưu')
    ap.add_argument('--end-silence-ms', type=int, default=1000,
                    help='im lặng bao lâu thì coi là đọc xong câu (mặc định 1000; đọc câu mẫu hay ngừng lâu hơn hội thoại)')
    ap.add_argument('--timeout-s', type=float, default=20.0, help='không nghe thấy gì sau ngần này giây thì hỏi lại')
    ap.add_argument('--auto-next-s', type=float, default=2.0, help='hiện kết quả bao lâu rồi tự sang câu sau')
    ap.add_argument('--compute', default='float16')
    a = ap.parse_args(argv)

    items = load_tsv(a.tsv)
    if a.only:
        want = {x.strip() for x in a.only.split(',')}
        items = [it for it in items if it.id in want]
    profiles = load_profiles(a.manifest)
    unknown = sorted({it.profile for it in items} - set(profiles))
    if unknown:
        print(f'Lỗi: hồ sơ không có trong manifest: {unknown}', file=sys.stderr)
        return 2

    stamp = dt.datetime.now().strftime('%Y%m%d-%H%M%S')
    out = a.out or MAIN_ROOT / 'data/wer' / f'{stamp}-{a.speaker}.json'
    out.parent.mkdir(parents=True, exist_ok=True)
    if a.save_audio:
        a.save_audio.mkdir(parents=True, exist_ok=True)
        print(f'CHÚ Ý: đang bật lưu âm thanh vào {a.save_audio}')

    vad_cfg = VadConfig(end_silence_ms=a.end_silence_ms, early_stt_ms=10 ** 6)
    stt_cfg = SttConfig(compute_type=a.compute)
    print('Đang nạp Whisper…', flush=True)
    stt = Stt(stt_cfg)
    vad = StreamingVad(vad_cfg)
    src = FileSource(a.files_dir) if a.files_dir else MicSource(a.mic_target)
    keys = Keys()

    result = {
        'kind': 'wer-local', 'speaker': a.speaker, 'source': src.name if not a.files_dir else f'files:{a.files_dir}',
        'started': dt.datetime.now().isoformat(timespec='seconds'), 'ended': None,
        'tsv': str(a.tsv), 'tsv_sha256_16': _sha(a.tsv), 'manifest': str(a.manifest),
        'manifest_sha256_16': _sha(a.manifest), 'voice_commit': _git_head(),
        'config': {'model': stt_cfg.model, 'compute_type': stt_cfg.compute_type, 'beam_size': stt_cfg.beam_size,
                   'temperatures': list(stt_cfg.temperatures), 'end_silence_ms': a.end_silence_ms,
                   'mic_target': a.mic_target},
        'audio_saved': bool(a.save_audio), 'rows': [], 'summary': None,
    }

    def save():
        result['summary'] = summarize(result['rows'])
        tmp = out.with_suffix('.tmp')
        tmp.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding='utf-8')
        tmp.replace(out)

    quit_ = False
    try:
        print(f'{len(items)} câu. Đọc câu in đậm, không đọc mã câu. Phím: r đọc lại · s bỏ qua · q dừng.\n')
        for k, item in enumerate(items, 1):
            prof = profiles[item.profile]
            redo = 0
            while True:
                print(f'[{k}/{len(items)} · {item.id} · {prof.name}]')
                print(f'   \033[1m{item.reference}\033[0m')
                src.start(item)
                got = capture_one(src, vad, keys, a.timeout_s)
                if got[0] == 'quit':
                    quit_ = True
                    break
                if got[0] in ('skip', 'timeout'):
                    if got[0] == 'timeout':
                        print('   (không nghe thấy gì)')
                        if keys.tty and keys.poll(10.0) == 'r':
                            redo += 1
                            continue
                    result['rows'].append({'id': item.id, 'profile': item.profile, 'reference': item.reference,
                                           'skipped': got[0], 'redo': redo})
                    save()
                    print('   → bỏ qua\n')
                    break
                audio = got[1]
                print('   … đang nhận dạng', flush=True)
                r = stt.transcribe_sync(audio, prof.initial_prompt)
                row = score_row(item, r.text, prof)
                row.update(redo=redo, audio_ms=r.audio_ms, stt_ms=r.stt_ms, avg_logprob=r.avg_logprob,
                           rejected=r.rejected)
                if a.save_audio:
                    import soundfile as sf
                    sf.write(a.save_audio / f'{item.id}-{redo}.wav', audio, SR)
                print(f'   Nghe được: {r.text or "(rỗng)"}')
                print(f'   WER câu: {row["wer"]:.0%} (thay {row["s"]} · bỏ {row["d"]} · thêm {row["i"]} / '
                      f'{row["n"]} từ)' + (f' · từ kỹ thuật sai: {", ".join(row["misheard"])}' if row['misheard'] else '')
                      + (f' · Whisper đánh dấu: {r.rejected}' if r.rejected else ''))
                key = keys.poll(a.auto_next_s)
                if key == 'r':
                    redo += 1
                    print('   (đọc lại, lần này không tính)\n')
                    continue
                result['rows'].append(row)
                save()
                print()
                if key == 'q':
                    quit_ = True
                break
            if quit_:
                break
    finally:
        keys.close()
        src.close()
        result['ended'] = dt.datetime.now().isoformat(timespec='seconds')
        save()

    s = result['summary']
    o = s['overall']
    print('=' * 60)
    if o['words']:
        print(f"WER tổng: {o['wer']:.1%}  ({o['sub']} thay + {o['del']} bỏ + {o['ins']} thêm) / {o['words']} từ, "
              f"{o['sentences']} câu")
    for p, v in s['by_profile'].items():
        print(f"  {profiles[p].name:24} {v['wer']:.1%}  ({v['sub'] + v['del'] + v['ins']}/{v['words']} từ)")
    if s['misheard_terms']:
        print('Từ kỹ thuật nghe sai: ' + '; '.join(f'{t} ({", ".join(ids)})' for t, ids in s['misheard_terms'].items()))
    if s['skipped']:
        print('Bỏ qua: ' + ', '.join(s['skipped']))
    print(f'Kết quả: {out}' + ('' if a.save_audio else ' (không lưu âm thanh)'))
    return 0


if __name__ == '__main__':
    sys.exit(main())

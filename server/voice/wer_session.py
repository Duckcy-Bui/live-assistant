"""Chế độ WER cục bộ cho buổi nghiệm thu GĐ2: micro → VAD → Whisper, không gọi LLM hay TTS.

Mỗi câu trong docs/spec/g2-wer-script.tsv được hiện ra để người dùng đọc. Công cụ ghi chữ nghe được,
tính WER từng câu và WER tổng, rồi ghi kết quả ra file JSON cục bộ. initial_prompt lấy theo hồ sơ
từ profiles/manifest.toml; câu chuẩn KHÔNG bao giờ được đưa cho Whisper.
Mặc định không lưu âm thanh. Chỉ lưu khi bật rõ --save-audio DIR. File kết quả quyền 0600, ở data/wer/ (gitignore).

Theo g2-owner-session.md mục 2–3 (T4.70):
- --speaker owner: KHÔNG hiện chữ nghe được/WER từng câu trong lúc đọc (chỉ hiện ở cuối), để việc đọc lại chỉ dựa vào
  chuyện người đọc vấp hoặc đọc khác câu, không dựa vào việc Whisper nhận sai (--show-result yes để hiện).
- Đọc lại (r) phải chọn lý do; lượt cũ và lý do được GIỮ trong `attempts` của câu, không bị thay âm thầm.
- Trước khi nạp Whisper, kiểm GPU còn ≥ --min-free-mib MiB: máy chủ Live Assistant (Whisper + VieNeu) phải dừng trước.
- --files-dir chỉ dùng với --speaker tts|agent|other (kết quả TTS ghi riêng, không gán là giọng chủ dự án).

Chạy (từ thư mục gốc repo):
  .venv/bin/python -m server.voice.wer_session --speaker owner                   # micro mặc định
  .venv/bin/python -m server.voice.wer_session --speaker owner --mic-target <node>
  .venv/bin/python -m server.voice.wer_session --speaker tts --files-dir DIR      # chạy thử bằng file <id>.mp3/.wav
Phím khi chạy: r = đọc lại câu này (chọn lý do), s = bỏ qua, q = dừng (kết quả đã có vẫn được lưu).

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
MAX_AUTO_REDO = 2   # T5.45: kết quả STT bị loại thì tự mời đọc lại tối đa chừng này lần, sau đó ghi như thường
REDO_REASONS = {'1': 'doc_vap', '2': 'doc_khac_cau', '3': 'on_hoac_bi_ngat'}
REDO_PROMPT = '   Lý do đọc lại: 1 = đọc vấp/sai chữ · 2 = đọc khác câu hiển thị · 3 = tiếng ồn/bị ngắt'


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
        """T5.45: pw-record có lúc không thoát trong 2 s sau terminate (buổi G2 ném TimeoutExpired, mất 'ended')."""
        if self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(timeout=2)
            except subprocess.TimeoutExpired:
                self.proc.kill()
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

def capture_one(src, vad: StreamingVad, keys: Keys, timeout_s: float, out=print, log: list | None = None):
    """Chờ một câu nói trọn vẹn. Trả ('audio', np.ndarray) | ('skip',) | ('quit',) | ('timeout',).
    log: nhận một dòng mỗi lần người đọc bấm r giữa chừng (đọc lại trước khi xong câu)."""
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
            if log is not None:
                log.append({'reason': 'doc_lai_giua_chung', 'hypothesis': None})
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


def gpu_free_mib() -> int | None:
    try:
        r = subprocess.run(['nvidia-smi', '--query-gpu=memory.free', '--format=csv,noheader,nounits'],
                           capture_output=True, text=True, timeout=10)
        return min(int(x) for x in r.stdout.split()) if r.returncode == 0 and r.stdout.split() else None
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return None


def capture_volume(target: str | None) -> str | None:
    """Mức thu micro lúc đo (g2-owner-session mục 6: Capture 50% đã kiểm lại). Chỉ đọc, không đổi."""
    try:
        r = subprocess.run(['wpctl', 'get-volume', target or '@DEFAULT_AUDIO_SOURCE@'], capture_output=True,
                           text=True, timeout=5)
        return r.stdout.strip() or None
    except (OSError, subprocess.TimeoutExpired):
        return None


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
    ap.add_argument('--show-result', choices=['auto', 'yes', 'no'], default='auto',
                    help='hiện chữ nghe được/WER từng câu khi đọc; auto: ẩn với owner, hiện với tts/agent/other')
    ap.add_argument('--min-free-mib', type=int, default=2600,
                    help='GPU phải còn trống ngần này MiB trước khi nạp Whisper (dừng máy chủ Live Assistant trước)')
    a = ap.parse_args(argv)
    if a.files_dir and a.speaker == 'owner':
        print('Lỗi: --files-dir là âm thanh tạo sẵn, không được ghi là owner; dùng --speaker tts|agent|other',
              file=sys.stderr)
        return 2
    show = a.show_result == 'yes' or (a.show_result == 'auto' and a.speaker != 'owner')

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
    vol = None if a.files_dir else capture_volume(a.mic_target)
    if vol and not vol.split()[-1].startswith('0.5'):
        print(f'CHÚ Ý: mức thu micro đang là {vol!r}, quy định L-20 là 50% (Volume: 0.50). Ở 100% micro dễ bão hoà.')
    free = gpu_free_mib()
    if free is not None and free < a.min_free_mib:
        print(f'Lỗi: GPU chỉ còn {free} MiB trống, cần ≥ {a.min_free_mib} MiB. Dừng máy chủ Live Assistant '
              '(Whisper + VieNeu) trước khi đo WER.', file=sys.stderr)
        return 3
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
                   'mic_target': a.mic_target,
                   'capture_volume': vol,
                   'gpu_free_mib_before': free, 'show_result': show},
        'audio_saved': bool(a.save_audio), 'rows': [], 'summary': None,
    }

    def save():
        result['summary'] = summarize(result['rows'])
        result['summary']['redo_total'] = sum(len(r.get('attempts', [])) for r in result['rows'])
        # T5.45: WER của đúng những câu app sẽ chuyển cho brain (app loại câu bị judge từ chối)
        kept = [r for r in result['rows'] if not r.get('rejected')]
        result['summary']['overall_as_app'] = summarize(kept)['overall']
        result['summary']['rejected'] = [r['id'] for r in result['rows'] if r.get('rejected')]
        tmp = out.with_suffix('.tmp')
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)   # bản chép giọng chủ dự án: chỉ user này
        with os.fdopen(fd, 'w', encoding='utf-8') as f:
            json.dump(result, f, ensure_ascii=False, indent=1)
        os.chmod(tmp, 0o600)
        tmp.replace(out)

    quit_ = False
    try:
        print(f'{len(items)} câu. Đọc câu in đậm, không đọc mã câu. Phím: r đọc lại · s bỏ qua · q dừng.\n')
        for k, item in enumerate(items, 1):
            prof = profiles[item.profile]
            redo = 0
            attempts: list[dict] = []          # mọi lượt đọc lại của câu này, kèm lý do (không bị thay âm thầm)
            auto_redo = 0
            while True:
                print(f'[{k}/{len(items)} · {item.id} · {prof.name}]')
                print(f'   \033[1m{item.reference}\033[0m')
                src.start(item)
                got = capture_one(src, vad, keys, a.timeout_s, log=attempts)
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
                                           'skipped': got[0], 'redo': redo, 'attempts': attempts})
                    save()
                    print('   → bỏ qua\n')
                    break
                audio = got[1]
                print('   … đang nhận dạng', flush=True)
                r = stt.transcribe_sync(audio, prof.initial_prompt)
                row = score_row(item, r.text, prof)
                row.update(redo=redo, audio_ms=r.audio_ms, stt_ms=r.stt_ms, avg_logprob=r.avg_logprob,
                           rejected=r.rejected)
                if r.rejected and auto_redo < MAX_AUTO_REDO:
                    # T5.45: app thật sẽ loại kết quả này (ảo giác/không nghe rõ, vd W12 buổi G2 chỉ thu 1,6 s
                    # rồi Whisper bịa câu). Coi là thu hỏng, không phải nghe sai: giữ lượt này kèm lý do, đọc lại.
                    attempts.append({k2: row[k2] for k2 in ('hypothesis', 'n', 's', 'd', 'i', 'wer', 'errors')}
                                    | {'reason': f'stt_tu_choi:{r.rejected}', 'audio_ms': r.audio_ms})
                    auto_redo += 1
                    redo += 1
                    print(f'   Chưa nghe rõ câu này ({r.rejected}, {r.audio_ms} ms). Bạn đọc lại giúp nhé.\n')
                    continue
                if a.save_audio:
                    import soundfile as sf
                    sf.write(a.save_audio / f'{item.id}-{redo}.wav', audio, SR)
                if show:
                    print(f'   Nghe được: {r.text or "(rỗng)"}')
                    print(f'   WER câu: {row["wer"]:.0%} (thay {row["s"]} · bỏ {row["d"]} · thêm {row["i"]} / '
                          f'{row["n"]} từ)' + (f' · từ kỹ thuật sai: {", ".join(row["misheard"])}' if row['misheard'] else '')
                          + (f' · Whisper đánh dấu: {r.rejected}' if r.rejected else ''))
                else:
                    print('   Đã ghi. (r: đọc lại nếu bạn vừa đọc vấp hoặc đọc khác câu)')
                key = keys.poll(a.auto_next_s)
                if key == 'r':
                    print(REDO_PROMPT)
                    reason = REDO_REASONS.get(keys.poll(15.0) or '', 'khong_chon_ly_do')
                    attempts.append({k2: row[k2] for k2 in ('hypothesis', 'n', 's', 'd', 'i', 'wer', 'errors')}
                                    | {'reason': reason, 'audio_ms': r.audio_ms})
                    redo += 1
                    print(f'   (đọc lại; lượt vừa rồi được giữ với lý do {reason}, không tính vào WER)\n')
                    continue
                row['attempts'] = attempts
                result['rows'].append(row)
                save()
                print()
                if key == 'q':
                    quit_ = True
                break
            if quit_:
                break
    finally:
        result['ended'] = dt.datetime.now().isoformat(timespec='seconds')
        save()                                   # lưu trước khi đóng nguồn: đóng lỗi cũng không mất kết quả
        keys.close()
        src.close()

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

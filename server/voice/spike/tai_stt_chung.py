"""Tải Whisper khi trang PC và điện thoại (đường cáp L-61) cùng nghe (la-lead 12:20).

Hai VoiceSession, mỗi phiên một Stt (một thread riêng), DÙNG CHUNG một WhisperModel (get_model, một tiến trình), như
máy chủ thật khi /stt mở song song với trang. Đo: hết tiếng → transcript_preview, Enter → user.utterance, thời gian mỗi
lần Whisper (kể cả chờ nhau), số lần Whisper; ở --gpu thêm % GPU và MiB lấy mẫu từ nvidia-smi mỗi 200 ms.

--mock: model GIẢ có khoá chung (giả lập GPU xếp hàng), mỗi lần 476 ms + 3,4 ms/giây audio (số đo T5.68) × --he-so.
--gpu:  Whisper thật (cần GO slot GPU của la-lead). Không mở cổng, không API, TTS/brain giả. Âm: tests/fixtures/tts
(tổng hợp), không dùng data/wer. Không in chữ nhận được.

Cách dùng: python -m server.voice.spike.tai_stt_chung --mock --ra /tmp/x.json
           python -m server.voice.spike.tai_stt_chung --gpu  --ra <scratch>/tai.json   (chỉ khi có GO)
"""
from __future__ import annotations

import argparse
import asyncio
import json
import subprocess
import sys
import threading
import time
import tomllib
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import numpy as np

from server.voice.config import VoiceConfig
from server.voice.session import VoiceSession
from server.voice.stt import Stt, get_model
from server.voice.tts import FakeTts

ROOT = Path(__file__).resolve().parents[3]
FIX = ROOT / 'tests/fixtures/tts'
SR = 16000
GOI = 640                                    # 20 ms như trang / điện thoại


class MoHinhGia:
    """Giả WhisperModel: khoá CHUNG cả tiến trình (GPU chỉ chạy một lần một lúc), thời gian theo số đo T5.68."""
    khoa = threading.Lock()

    def __init__(self, he_so: float = 1.0):
        self.he_so = he_so

    def transcribe(self, audio, **_kw):
        with MoHinhGia.khoa:
            time.sleep((0.476 + 0.0034 * len(audio) / SR) * self.he_so)
        seg = SimpleNamespace(text='Câu giả.', start=0.0, end=len(audio) / SR, avg_logprob=-0.2,
                              no_speech_prob=0.0, compression_ratio=1.0)
        return iter([seg]), None


def gio() -> str:
    return time.strftime('%H:%M:%S')


class KhoaChung:
    """--khoa-chung: tuần tự hoá mọi lần gọi model trong Python (thử giả thuyết hai thread gọi chung WhisperModel bị kẹt)."""
    khoa = threading.Lock()

    def __init__(self, model):
        self.model = model

    def transcribe(self, audio, **kw):
        with KhoaChung.khoa:
            segs, info = self.model.transcribe(audio, **kw)
            return iter(list(segs)), info


class DoGoi:
    """Bọc model dùng chung: đo từng lần gọi (đã gồm thời gian chờ phiên kia). Đọc hết segment trong lời gọi vì
    faster-whisper giải mã lười khi duyệt generator."""

    def __init__(self, model, nhan: str, so: list):
        self.model, self.nhan, self.so = model, nhan, so

    def transcribe(self, audio, **kw):
        t0, bd = time.monotonic(), gio()
        try:
            segs, info = self.model.transcribe(audio, **kw)
            segs = list(segs)
        finally:      # ghi cả lần lỗi/treo (kết thúc muộn) để tìm chỗ kẹt
            self.so.append({'phien': self.nhan, 't0': t0, 'bat_dau': bd, 'ket_thuc': gio(),
                            'ms': round((time.monotonic() - t0) * 1000, 1), 'audio_s': round(len(audio) / SR, 2)})
        return iter(segs), info


def tai(f: str) -> np.ndarray:
    raw = subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-i', str(FIX / f), '-f', 'f32le', '-ac', '1',
                          '-ar', str(SR), '-'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).copy()


def het_tieng(x: np.ndarray) -> int:
    f = x[: len(x) // 160 * 160].reshape(-1, 160)
    on = np.where(20 * np.log10(np.sqrt((f ** 2).mean(1)) + 1e-9) > -40)[0]
    return int((on[-1] + 1) * 160)


def pcm(x: np.ndarray) -> bytes:
    return (np.clip(x, -1, 1) * 32767).astype('<i2').tobytes()


SHARED_LOCK = False                          # --shared-lock: bật SttConfig.shared_lock thật (cần bản có b566ee2/4b0cd08)


def cau_hinh(hint: int) -> VoiceConfig:
    conf = tomllib.load(open(ROOT / 'config/config.toml', 'rb')).get('voice', {}) if (ROOT / 'config/config.toml').exists() else {}
    c = replace(VoiceConfig.from_dict(conf), vad_trace_path=None, log_text=False, half_duplex=False)
    c.vad = replace(c.vad, stt_hint_ms=hint)
    if SHARED_LOCK:
        if 'shared_lock' not in type(c.stt).__dataclass_fields__:
            raise SystemExit('--shared-lock cần bản có SttConfig.shared_lock (la-voice-stt-khoa 4b0cd08 / main sau khi gộp)')
        c.stt = replace(c.stt, shared_lock=True)
    return c


async def mot_phien(nhan: str, model, so: list, hint: int, cau: list[np.ndarray], t_bat_dau: float, enter_s: float,
                    nghi_s: float, tang_toc: float, prompt: str | None, loi: list) -> list[dict]:
    """Một luồng nói: lần lượt từng câu, Enter sau enter_s im, nghỉ nghi_s (như lúc trợ lý trả lời) rồi câu sau."""
    ev: list[dict] = []

    async def emit(e):
        ev.append({**e, '_t': time.monotonic()})
        if e.get('type') == 'voice.error':
            loi.append({'phien': nhan, 'gio': gio(), 'code': e.get('code'), 'kind': e.get('kind')})

    async def khong(*_a):
        return None
    c = cau_hinh(hint)
    s = VoiceSession(c, emit, khong, khong, stt=Stt(c.stt, model=DoGoi(model, nhan, so)), engine=FakeTts(ms_per_char=30))
    try:
        s.set_stt_prompt(prompt)
        ket = []
        vi_tri = 0

        async def dua(b: bytes, moc: dict | None = None, mau_moc: int | None = None):
            nonlocal vi_tri
            for i in range(0, len(b), GOI):
                await s.feed_mic(b[i:i + GOI])
                vi_tri += GOI // 2
                if moc is not None and 't' not in moc and vi_tri >= mau_moc:
                    moc['t'] = time.monotonic()
                await asyncio.sleep(max(0.0, t_bat_dau + vi_tri / SR / tang_toc - time.monotonic()))

        await asyncio.sleep(max(0.0, t_bat_dau - time.monotonic()))
        await dua(pcm(np.zeros(int(0.3 * SR), np.float32)))
        for x in cau:
            n0 = len(ev)
            het = {}
            await dua(pcm(x), het, vi_tri + het_tieng(x))
            await dua(pcm(np.zeros(int(enter_s * SR), np.float32)))
            t_enter = time.monotonic()
            await s.commit('key')
            await dua(pcm(np.zeros(int(nghi_s * SR), np.float32)))
            moi = ev[n0:]
            pv = next((e for e in moi if e['type'] == 'user.transcript_preview'), None)
            u = next((e for e in moi if e['type'] == 'user.utterance'), None)
            ket.append({'phien': nhan, 'preview_ms': round((pv['_t'] - het['t']) * 1000) if pv and 't' in het else None,
                        'enter_ms': round((u['_t'] - t_enter) * 1000) if u else None,
                        'stt_source': u.get('stt_source') if u else None, 'co_utt': u is not None})
        return ket
    finally:
        await s.close()



class LayMauGpu:
    """nvidia-smi mỗi 200 ms (chỉ --gpu): % dùng GPU và MiB."""

    def __init__(self):
        self.mau: list[tuple[int, int]] = []
        self.ket = False
        self.p = subprocess.Popen(['nvidia-smi', '--query-gpu=utilization.gpu,memory.used', '--format=csv,noheader,nounits',
                                   '-lms', '200'], stdout=subprocess.PIPE, text=True)
        self.t = threading.Thread(target=self._doc, daemon=True)
        self.t.start()

    def _doc(self):
        for dong in self.p.stdout:
            try:
                u, m = (int(v.strip()) for v in dong.split(','))
                self.mau.append((u, m))
            except ValueError:
                pass

    def dung(self) -> list[tuple[int, int]]:
        self.p.terminate()
        try:
            self.p.wait(2)
        except subprocess.TimeoutExpired:     # lượt GPU 13:07: nvidia-smi không dừng → harness lỗi; giờ kill, ghi lại
            self.p.kill()
            self.ket = True
        return list(self.mau)


def p(a, q):
    a = sorted(v for v in a if v is not None)
    return a[min(len(a) - 1, int(q * len(a)))] if a else None


async def kich_ban(model, hint: int, lech_s: float | None, cau_pc, cau_dt, enter_s, nghi_s, tang_toc, prompt):
    """lech_s None: chỉ trang PC nói. Số: điện thoại bắt đầu sau trang PC lech_s giây."""
    so: list = []
    loi: list = []
    t0 = time.monotonic() + 0.2
    viec = [mot_phien('pc', model, so, hint, cau_pc, t0, enter_s, nghi_s, tang_toc, prompt, loi)]
    if lech_s is not None:
        viec.append(mot_phien('dt', model, so, hint, cau_dt, t0 + lech_s / tang_toc, enter_s, nghi_s, tang_toc, prompt, loi))
    tasks = [asyncio.create_task(coro) for coro in viec]
    try:
        kq = [k for ds in await asyncio.gather(*tasks) for k in ds]
        return kq, so, loi
    finally:
        # gather không tự huỷ peer khi một task lỗi. Drain tất cả trước khi thoát kịch bản.
        for task in tasks:
            if not task.done():
                task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)


def tom_tat(kq, so, loi=()) -> dict:
    out = {'cau': len(kq), 'co_utt': sum(k['co_utt'] for k in kq), 'whisper': len(so),
           'stt_timeout': sum(1 for e in loi if e.get('kind') == 'timeout'), 'voice_error': len(loi),
           'whisper_ms_p50': p([g['ms'] for g in so], .5), 'whisper_ms_p90': p([g['ms'] for g in so], .9),
           'whisper_ms_max': max((g['ms'] for g in so), default=None)}
    for ph in ('pc', 'dt'):
        k = [x for x in kq if x['phien'] == ph]
        if k:
            out[ph] = {'preview_p50': p([x['preview_ms'] for x in k], .5), 'preview_p90': p([x['preview_ms'] for x in k], .9),
                       'enter_p50': p([x['enter_ms'] for x in k], .5), 'enter_p90': p([x['enter_ms'] for x in k], .9),
                       'nguon': sorted({str(x['stt_source']) for x in k})}
    return out


async def chay(a) -> dict:
    man = json.loads((FIX / 'manifest.json').read_text())
    files = [m['file'] for m in man if m.get('file', '').endswith('.mp3') and m.get('text')]
    files = files[: 2 * a.so_cau]
    am = [tai(f) for f in files]
    cau_pc, cau_dt = am[0::2], am[1::2]
    prompt = None
    mf = ROOT / 'profiles/manifest.toml'
    if mf.exists():
        prompt = tomllib.load(open(mf, 'rb'))['profiles']['chung']['initial_prompt']
    model = MoHinhGia(a.he_so) if a.mock else get_model(cau_hinh(0).stt)
    if a.khoa_chung:
        model = KhoaChung(model)
    if not a.mock:                                            # làm nóng một lần (không tính)
        await kich_ban(model, 0, None, cau_pc[:1], [], a.enter_s, 0.5, 1.0, prompt)
    ra = {'che_do': 'mock' if a.mock else 'gpu', 'he_so': a.he_so if a.mock else None, 'so_cau_moi_phien': len(cau_pc),
          'enter_s': a.enter_s, 'nghi_s': a.nghi_s, 'tang_toc': a.tang_toc, 'khoa_chung': a.khoa_chung,
          'lay_mau_gpu': not a.mock and not a.khong_lay_mau, 'shared_lock': SHARED_LOCK, 'kich_ban': {}}
    for lan in range(a.lap):
        for hint in a.hint:
            for lech in a.lech:
                ten = f'hint{hint}_' + ('mot_phien' if lech is None else f'hai_phien_lech{lech}') + (f'_lan{lan + 1}' if a.lap > 1 else '')
                print(gio(), 'bắt đầu', ten, flush=True)
                mau = LayMauGpu() if ra['lay_mau_gpu'] else None
                try:
                    kq, so, loi = await kich_ban(model, hint, lech, cau_pc, cau_dt, a.enter_s, a.nghi_s, a.tang_toc, prompt)
                    ra['kich_ban'][ten] = {'tom_tat': tom_tat(kq, so, loi), 'cau': kq, 'goi': so, 'loi': loi}
                except Exception as e:  # noqa: BLE001 - ghi lại, chạy kịch bản sau
                    ra['kich_ban'][ten] = {'tom_tat': {'loi_harness': type(e).__name__}}
                if mau is not None:
                    gpu = mau.dung()
                    tt = ra['kich_ban'][ten]['tom_tat']
                    tt['nvidia_smi_ket'] = mau.ket
                    if gpu:
                        tt.update(gpu_util_p50=p([u for u, _ in gpu], .5), gpu_util_p90=p([u for u, _ in gpu], .9),
                                  gpu_mib_max=max(m for _, m in gpu))
                print(gio(), ten, json.dumps(ra['kich_ban'][ten]['tom_tat'], ensure_ascii=False), flush=True)
                tt = ra['kich_ban'][ten]['tom_tat']
                if 'loi_harness' in tt or tt.get('voice_error', 0):
                    # CUDA/thread native có thể không dừng cùng task Python: không mở kịch bản mới sau lỗi.
                    ra['stopped_after_error'] = True
                a.ra.write_text(json.dumps(ra, ensure_ascii=False, indent=1))     # ghi sau mỗi kịch bản
                if ra.get('stopped_after_error'):
                    return ra
    return ra


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument('--mock', action='store_true')
    g.add_argument('--gpu', action='store_true')
    ap.add_argument('--he-so', type=float, default=1.0, help='--mock: nhân thời gian mỗi lần Whisper giả')
    ap.add_argument('--so-cau', type=int, default=4, help='số câu mỗi phiên')
    ap.add_argument('--enter-s', type=float, default=0.8, help='im bao lâu sau câu thì bấm Enter')
    ap.add_argument('--nghi-s', type=float, default=3.0, help='nghỉ sau Enter (như lúc trợ lý trả lời)')
    ap.add_argument('--tang-toc', type=float, default=1.0, help='> 1 chỉ để test nhanh; đo thật phải để 1')
    ap.add_argument('--hint', type=int, nargs='+', default=[0, 250])
    ap.add_argument('--lech', type=lambda v: None if v == 'none' else float(v), nargs='+',
                    default=[None, 0.0, 0.5, 1.0, 2.0], help="điện thoại bắt đầu sau trang bao nhiêu giây; 'none' = chỉ PC")
    ap.add_argument('--ra', type=Path, required=True)
    ap.add_argument('--khoa-chung', action='store_true', help='tuần tự hoá lời gọi model trong Python (thử giả thuyết)')
    ap.add_argument('--khong-lay-mau', action='store_true', help='--gpu: không chạy nvidia-smi lấy mẫu')
    ap.add_argument('--lap', type=int, default=1, help='lặp cả bộ kịch bản')
    ap.add_argument('--shared-lock', action='store_true', help='bật SttConfig.shared_lock thật (khoá STT chung của stt.py)')
    a = ap.parse_args(argv)
    global SHARED_LOCK
    SHARED_LOCK = a.shared_lock
    if a.gpu and a.tang_toc != 1.0:
        print('--gpu phải đo theo thời gian thực (--tang-toc 1)', file=sys.stderr)
        return 2
    ra = asyncio.run(chay(a))
    a.ra.write_text(json.dumps(ra, ensure_ascii=False, indent=1))
    return 1 if ra.get('stopped_after_error') else 0


if __name__ == '__main__':
    sys.exit(main())

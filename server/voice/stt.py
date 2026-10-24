"""STT bằng faster-whisper chạy trên GPU, kèm luật chặn ảo giác.

Model nạp một lần cho cả process (get_model). Nhận dạng chạy trong một thread riêng (max_workers=1)
để không chặn event loop. initial_prompt lấy theo hồ sơ việc, truyền vào từng lần gọi.

Trước khi thiết kế được duyệt, API có thể đổi.
"""
from __future__ import annotations

import asyncio
import ctypes
import importlib.util
import threading
import time
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

import numpy as np

from .config import SttConfig

SR = 16000
Reject = Literal['empty', 'too_short', 'no_speech', 'low_confidence', 'hallucination']

# Câu Whisper hay bịa khi gặp im lặng hoặc nhiễu (so khớp sau khi chuẩn hoá, chứa là loại).
HALLUCINATION_PHRASES = (
    'hãy đăng ký kênh', 'đăng ký kênh', 'hãy subscribe', 'cảm ơn các bạn đã theo dõi',
    'cảm ơn các bạn đã xem', 'hẹn gặp lại các bạn trong những video tiếp theo',
    'các bạn có thể nhận thêm những bộ phim', 'like và share', 'ghiền mì gõ',
    'subtitles by', 'thanks for watching', 'amara.org', 'la la school', 'lalaschool',
    'để không bỏ lỡ những video',
    # T5.45 (buổi G2, W12: "Hãy subscribe cho kênh La La School để không bỏ lỡ những video hấp dẫn")
    'subscribe cho kênh', 'đăng ký cho kênh', 'nhấn chuông thông báo', 'bấm chuông thông báo', 'những video hấp dẫn',
    'video tiếp theo nhé', 'vietsub', 'phụ đề bởi',
)
MAX_SAME_WORD_RUN = 4  # "Từ, Từ, Từ, Từ" hoặc "sản phẩm" ×4: Whisper lặp khi gặp nhiễu


class SttError(RuntimeError):
    """STT không chạy được (CUDA OOM, lỗi CUDA, treo quá timeout). kind: 'oom' | 'timeout' | 'cuda' | 'other' |
    'cancelled' (shared_lock: lời gọi đã bỏ khi đang chờ khoá chung, thread không giải mã)."""

    def __init__(self, message: str, kind: str = 'other'):
        super().__init__(message)
        self.kind = kind


def _kind(e: BaseException) -> str:
    m = str(e).lower()
    if 'out of memory' in m:
        return 'oom'
    if 'cuda' in m or 'cublas' in m or 'cudnn' in m:
        return 'cuda'
    return 'other'


@dataclass
class SttResult:
    text: str
    audio_ms: int
    stt_ms: int
    avg_logprob: float
    no_speech_prob: float
    compression_ratio: float
    rejected: Reject | None = None
    lock_wait_ms: int = 0           # chờ khoá STT chung (SttConfig.shared_lock); 0 khi tắt
    reject_rule: str | None = None  # luật đầu tiên kích hoạt, chỉ mã cố định; không chứa chữ/prompt


@dataclass
class SegStat:
    """Phần thông tin cần từ một segment của faster-whisper (để test luật mà không cần GPU)."""
    text: str
    start: float
    end: float
    avg_logprob: float
    no_speech_prob: float
    compression_ratio: float


def _norm(s: str) -> str:
    s = unicodedata.normalize('NFC', s.lower())
    return ' '.join(''.join(ch if ch.isalnum() else ' ' for ch in s).split())


def judge(segs: list[SegStat], audio_ms: int, cfg: SttConfig,
          prompt: str | None = None) -> tuple[str, float, float, float, Reject | None]:
    """API cũ: (text, avg_logprob, no_speech, cr, lý do). Luật/ngưỡng giữ nguyên."""
    return judge_with_rule(segs, audio_ms, cfg, prompt)[:5]


def judge_with_rule(segs: list[SegStat], audio_ms: int, cfg: SttConfig,
                    prompt: str | None = None) -> tuple[str, float, float, float, Reject | None, str | None]:
    """Như judge, thêm mã luật ĐẦU TIÊN kích hoạt (đúng thứ tự chặn hiện có). Không log chữ."""
    text = ' '.join(s.text.strip() for s in segs).strip()
    if not segs:
        short = audio_ms < cfg.min_audio_ms
        return '', 0.0, 1.0, 0.0, 'too_short' if short else 'empty', 'min_audio' if short else 'empty_segments'
    dur = [max(s.end - s.start, 1e-3) for s in segs]
    w = sum(dur)
    avg_lp = sum(s.avg_logprob * d for s, d in zip(segs, dur)) / w
    no_sp = max(s.no_speech_prob for s in segs)
    cr = max(s.compression_ratio for s in segs)
    reason, rule = None, None
    norm = _norm(text)
    if audio_ms < cfg.min_audio_ms:
        reason, rule = 'too_short', 'min_audio'
    elif not norm:
        reason, rule = 'empty', 'empty_text'
    elif no_sp > cfg.no_speech_prob_max and avg_lp < cfg.avg_logprob_min:
        reason, rule = 'no_speech', 'no_speech_logprob'
    elif len(norm.split()) > cfg.max_words_per_s * max(audio_ms, 1) / 1000:
        reason, rule = 'hallucination', 'wps'
    elif cr > cfg.compression_ratio_max:
        reason, rule = 'hallucination', 'cr'
    elif any(p in norm for p in map(_norm, HALLUCINATION_PHRASES)):
        reason, rule = 'hallucination', 'phrase'
    elif _max_run(norm.split()) >= MAX_SAME_WORD_RUN:
        reason, rule = 'hallucination', 'run'
    elif _echoes_prompt(norm.split(), prompt):
        reason, rule = 'hallucination', 'echo'
    elif avg_lp < cfg.avg_logprob_min:
        # large-v3-turbo gần như luôn cho no_speech_prob = 0.
        reason, rule = 'low_confidence', 'avg_logprob'
    return text, avg_lp, no_sp, cr, reason, rule


def rejection_diagnostics(r: SttResult, cfg: SttConfig) -> dict:
    """Chỉ mã cố định, số và ngưỡng. Không trả text/prompt hay trích đoạn khớp luật."""
    words = len(_norm(r.text).split())
    return {'rule': r.reject_rule, 'avg_logprob': r.avg_logprob, 'no_speech_prob': r.no_speech_prob,
            'compression_ratio': r.compression_ratio, 'word_count': words,
            'words_per_s': round(words * 1000 / max(r.audio_ms, 1), 3),
            'min_audio_ms': cfg.min_audio_ms, 'avg_logprob_min': cfg.avg_logprob_min,
            'no_speech_prob_max': cfg.no_speech_prob_max, 'compression_ratio_max': cfg.compression_ratio_max,
            'max_words_per_s': cfg.max_words_per_s, 'max_same_word_run': MAX_SAME_WORD_RUN,
            'prompt_echo_words': PROMPT_ECHO_WORDS}


def _max_run(words: list[str]) -> int:
    """Số lần lặp liền nhau lớn nhất của một cụm 1–3 từ ("từ từ từ từ", "sản phẩm sản phẩm ...")."""
    best = 1 if words else 0
    for n in (1, 2, 3):
        for start in range(len(words) - n + 1):
            k = 1
            while words[start + k * n:start + (k + 1) * n] == words[start:start + n]:
                k += 1
            best = max(best, k)
    return best


PROMPT_ECHO_WORDS = 5


def _echoes_prompt(words: list[str], prompt: str | None) -> bool:
    """Whisper chép lại ≥5 từ liền nhau của initial_prompt (đã gặp khi prompt là một câu tiếng Việt)."""
    if not prompt:
        return False
    p = _norm(prompt).split()
    grams = {tuple(p[i:i + PROMPT_ECHO_WORDS]) for i in range(len(p) - PROMPT_ECHO_WORDS + 1)}
    return any(tuple(words[i:i + PROMPT_ECHO_WORDS]) in grams for i in range(len(words) - PROMPT_ECHO_WORDS + 1))


_cuda_loaded = False


def preload_cuda_libs() -> None:
    """ctranslate2 dlopen libcublas/libcudnn theo tên; nạp trước bản trong các gói nvidia-* của venv (RTLD_GLOBAL)."""
    global _cuda_loaded
    if _cuda_loaded:
        return
    for pkg, pats in (('nvidia.cublas', ('libcublasLt.so.*', 'libcublas.so.*')),
                      ('nvidia.cuda_nvrtc', ('libnvrtc.so.*',)),
                      ('nvidia.cudnn', ('libcudnn*.so.*',))):
        spec = importlib.util.find_spec(pkg)
        if not spec or not spec.submodule_search_locations:
            continue
        lib = Path(list(spec.submodule_search_locations)[0]) / 'lib'
        for pat in pats:
            # libcudnn.so.9 trước, rồi tới các thư viện con (libcudnn_ops, _cnn, ...).
            for f in sorted(lib.glob(pat), key=lambda p: (p.name.count('_'), p.name)):
                try:
                    ctypes.CDLL(str(f), mode=ctypes.RTLD_GLOBAL)
                except OSError:
                    pass
    _cuda_loaded = True


_models: dict[tuple, object] = {}
_models_lock = threading.Lock()
# SttConfig.shared_lock: khoá chung cho MỌI lần gọi model trong tiến trình (hai VoiceSession trang PC + điện thoại /stt).
# Thay bằng khoá mới (thế hệ mới) khi nạp lại model (T5.18), để một lần Whisper treo giữ khoá cũ không làm kẹt cả tiến
# trình. Ai chờ được khoá CŨ thì không giải mã trên đó (review la-brain b14edca P2-2): thả ra, chờ khoá hiện tại.


class _KhoaChung:
    def __init__(self, the_he: int):
        self.lock = threading.Lock()
        self.the_he = the_he


_stt_khoa = _KhoaChung(0)


def khoa_stt_chung() -> threading.Lock:
    return _stt_khoa.lock


def doi_khoa_stt_chung() -> None:
    """Bỏ khoá cũ (có thể đang bị một lần gọi treo giữ), dùng khoá thế hệ mới. Gọi khi nạp lại model."""
    global _stt_khoa
    _stt_khoa = _KhoaChung(_stt_khoa.the_he + 1)


def get_model(cfg: SttConfig):
    """WhisperModel dùng chung cho cả process, theo (model, device, compute_type)."""
    key = (cfg.model, cfg.device, cfg.compute_type)
    with _models_lock:
        if key not in _models:
            if cfg.device == 'cuda':
                preload_cuda_libs()
            from faster_whisper import WhisperModel
            root = cfg.models_path()
            try:
                _models[key] = WhisperModel(cfg.model, device=cfg.device, compute_type=cfg.compute_type,
                                            download_root=str(root), local_files_only=cfg.local_files_only)
            except Exception as e:
                if cfg.local_files_only and not root.exists() or 'local' in str(e).lower() or 'snapshot' in str(e).lower():
                    raise RuntimeError(f'Chưa có model Whisper {cfg.model!r} trong {root}. Tải một lần (cần mạng): '
                                       f'.venv/bin/python -m server.voice.stt --download') from e
                raise
        return _models[key]


def download(cfg: SttConfig | None = None) -> Path:
    """Tải model Whisper vào models_path() (cần mạng). Chỉ chạy tay, không chạy lúc khởi động."""
    from faster_whisper import WhisperModel
    cfg = cfg or SttConfig()
    root = cfg.models_path()
    root.mkdir(parents=True, exist_ok=True)
    WhisperModel(cfg.model, device='cpu', compute_type='int8', download_root=str(root), local_files_only=False)
    return root


if __name__ == '__main__':
    import sys
    if '--download' in sys.argv:
        print('Đã tải vào', download())
    else:
        print('Dùng: python -m server.voice.stt --download')


class Stt:
    def __init__(self, cfg: SttConfig | None = None, model=None):
        """model: truyền vào để test (đối tượng có .transcribe giống WhisperModel); mặc định nạp model thật."""
        self.cfg = cfg or SttConfig()
        self.model = model if model is not None else get_model(self.cfg)
        self.pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix='stt')

    def transcribe_sync(self, audio: np.ndarray, prompt: str | None = None, huy: threading.Event | None = None,
                        han: float | None = None) -> SttResult:
        """huy/han (chỉ dùng khi shared_lock): lời gọi async đã bỏ (huỷ/quá hạn) thì thread không bắt đầu giải mã."""
        audio = np.asarray(audio, np.float32)
        audio_ms = len(audio) * 1000 // SR
        t0 = time.monotonic()
        if audio_ms < self.cfg.min_audio_ms:
            return SttResult('', audio_ms, 0, 0.0, 1.0, 0.0, 'too_short', reject_rule='min_audio')
        kw = {'hotwords': prompt} if self.cfg.hotwords and prompt else {}

        def chay() -> list[SegStat]:
            segs, _ = self.model.transcribe(audio, language=self.cfg.language, beam_size=self.cfg.beam_size,
                                            initial_prompt=prompt or None, condition_on_previous_text=False,
                                            temperature=self.cfg.temperatures, **kw)
            # faster-whisper giải mã lười khi duyệt segment: phải duyệt hết bên trong khoá
            return [SegStat(s.text, s.start, s.end, s.avg_logprob, s.no_speech_prob, s.compression_ratio) for s in segs]
        cho_ms = 0
        if self.cfg.shared_lock:
            han = han if han is not None else t0 + self.cfg.timeout_s
            while True:
                k = _stt_khoa                                   # khoá + thế hệ lúc bắt đầu chờ
                if not k.lock.acquire(timeout=max(0.0, han - time.monotonic())):   # có hạn: không kẹt mãi
                    raise SttError(f'chờ khoá STT chung quá {self.cfg.timeout_s}s', 'timeout')
                # Có khoá rồi, TRƯỚC khi giải mã (review la-brain b14edca): lời gọi đã bị bỏ, quá hạn, hoặc khoá đã bị
                # thay vì nạp lại model thì không gọi model trên khoá này.
                if huy is not None and huy.is_set():
                    k.lock.release()
                    raise SttError('lời gọi STT đã huỷ khi chờ khoá chung', 'cancelled')
                if time.monotonic() >= han:
                    k.lock.release()
                    raise SttError(f'chờ khoá STT chung quá {self.cfg.timeout_s}s', 'timeout')
                if k is not _stt_khoa:
                    k.lock.release()                            # khoá cũ: chờ khoá hiện tại trong hạn còn lại
                    continue
                break
            cho_ms = int((time.monotonic() - t0) * 1000)
            try:
                stats = chay()
            finally:
                k.lock.release()
        else:
            stats = chay()
        text, lp, ns, cr, rej, rule = judge_with_rule(stats, audio_ms, self.cfg, prompt)
        return SttResult(text, audio_ms, int((time.monotonic() - t0) * 1000), round(lp, 3), round(ns, 3),
                         round(cr, 3), rej, cho_ms, rule)

    async def transcribe(self, audio: np.ndarray, prompt: str | None = None) -> SttResult:
        """Có timeout. Mọi lỗi được gói thành SttError (không chứa audio hay chữ)."""
        huy = threading.Event()        # báo thread: lời gọi đã bỏ, đừng bắt đầu giải mã (shared_lock)
        han = time.monotonic() + self.cfg.timeout_s
        fut = asyncio.get_running_loop().run_in_executor(self.pool, self.transcribe_sync, audio, prompt, huy, han)
        try:
            return await asyncio.wait_for(fut, self.cfg.timeout_s)
        except asyncio.TimeoutError:
            huy.set()
            # Thread cũ có thể vẫn kẹt trong CUDA: bỏ nó, lần sau chạy trên thread mới.
            self.pool.shutdown(wait=False, cancel_futures=True)
            self.pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix='stt')
            raise SttError(f'Whisper treo quá {self.cfg.timeout_s}s', 'timeout') from None
        except asyncio.CancelledError:
            huy.set()
            raise
        except SttError:
            raise
        except Exception as e:  # noqa: BLE001
            raise SttError(f'Whisper lỗi: {type(e).__name__}', _kind(e)) from e

    def reload_sync(self) -> str:
        """Nạp lại model (bỏ bản cũ khỏi cache). OOM thì lùi xuống int8_float16 (~1,1 GB). Trả compute_type đã nạp."""
        import gc
        if self.cfg.shared_lock:
            doi_khoa_stt_chung()        # lần gọi treo có thể còn giữ khoá cũ
        for ct in dict.fromkeys([self.cfg.compute_type, 'int8_float16']):
            with _models_lock:
                for k in [k for k in _models if k[0] == self.cfg.model and k[1] == self.cfg.device]:
                    _models.pop(k, None)
            self.model = None
            gc.collect()
            try:
                from dataclasses import replace
                cfg = replace(self.cfg, compute_type=ct)
                self.model = get_model(cfg)
                return ct
            except Exception as e:  # noqa: BLE001
                if _kind(e) != 'oom':
                    raise
        raise SttError('nạp lại Whisper vẫn hết VRAM', 'oom')

    def close(self) -> None:
        self.pool.shutdown(wait=False, cancel_futures=True)

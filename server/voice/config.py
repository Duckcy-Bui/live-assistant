"""Cấu hình module voice (mục [voice] trong config.toml, xem docs/contracts/voice.md mục 7).

Trước khi thiết kế được duyệt, API có thể đổi.
"""
from __future__ import annotations

from dataclasses import dataclass, field, fields
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
# Worktree của agent nằm trong .worktrees/<tên>; model dùng chung ở cây chính.
MAIN_ROOT = REPO_ROOT.parents[1] if REPO_ROOT.parent.name == '.worktrees' else REPO_ROOT


@dataclass
class VadConfig:
    threshold: float = 0.5
    neg_threshold: float = 0.35
    min_speech_ms: int = 200
    min_speech_ms_while_speaking: int = 300
    threshold_while_speaking: float | None = None   # GĐ3 full-duplex: ngưỡng bắt đầu khi trợ lý đang nói (None = threshold)
    early_stt_ms: int = 450
    settle_ms: int = 700            # L-22: ngừng ≥ chừng này mới mở bản soạn sẵn mới (speech_settle)
    end_silence_ms: int = 700
    max_utterance_s: float = 30.0
    pre_roll_ms: int = 300          # giữ thêm tiếng trước điểm báo bắt đầu, để không mất âm đầu


@dataclass
class SttConfig:
    model: str = 'large-v3-turbo'
    compute_type: str = 'float16'
    beam_size: int = 5
    language: str = 'vi'
    device: str = 'cuda'
    models_dir: str = 'models'      # tương đối thì tính theo gốc repo (cây chính); xem models_path()
    # Luật chặn ảo giác (docs/contracts/voice.md mục 3.3)
    min_audio_ms: int = 300
    no_speech_prob_max: float = 0.6
    avg_logprob_min: float = -1.0
    compression_ratio_max: float = 2.4
    # Chỉ nhiệt độ 0: tắt vòng giải mã lại ở nhiệt độ cao, vốn làm câu rác mất 2,6–3,1 s (đo 22/10).
    temperatures: tuple[float, ...] = (0.0,)
    timeout_s: float = 10.0         # T5.18: Whisper treo quá chừng này thì bỏ lượt, đổi thread, nạp lại model
    local_files_only: bool = True   # không gọi huggingface.co lúc khởi động; tải riêng bằng: python -m server.voice.stt --download

    def models_path(self) -> Path:
        p = Path(self.models_dir).expanduser()
        return p if p.is_absolute() else MAIN_ROOT / p


@dataclass
class TtsConfig:
    engine: str = 'openai'          # 'openai' | 'gemini' | 'fake'
    model: str = 'gpt-4o-mini-tts'  # mặc định tạm, chờ chủ dự án chọn giọng
    voice: str = 'coral'
    instructions: str = 'Nói tiếng Việt giọng miền Bắc, tự nhiên, rõ ràng, tốc độ vừa phải.'
    base_url: str = 'https://api.shopaikey.com'
    key_path: str = '~/.config/shopaikey/key'   # chỉ ĐƯỜNG DẪN tới key (L-24), không bao giờ là key
    local_dir: str = '~/.cache/piper'   # chỉ engine piper dùng
    piper_lexicon: bool = True          # T4.27: phiên âm từ kỹ thuật tiếng Anh trước khi đưa cho Piper
    timeout_s: float = 6.0          # thời gian chờ byte đầu tiên
    max_inflight: int = 2
    first_clause_min_chars: int = 25
    prefetch_segments: int = 1      # L-17: số câu soạn sẵn (đệm RAM) trước khi chốt lượt
    # L-29: hedge so le giữa các tầng của chuỗi (giây, tính từ lúc bắt đầu câu hoặc lúc promote).
    # L-31/T4.20: chuỗi chỉ còn openai → Piper. L-32: câu đầu thêm Piper lúc 1,8 s, câu sau lúc 4,0 s.
    hedge_first_s: tuple[float, ...] = (1.8,)
    hedge_rest_s: tuple[float, ...] = (4.0,)
    # T4.20: Gemini TTS bị shop tính 1.911–3.822đ mỗi lần stream bị ngắt sau byte đầu. Chuỗi có Gemini thì
    # từ chối khởi động, trừ khi bật rõ cờ này.
    allow_gemini_tts: bool = False
    first_segment_max_chars: int = 60               # L-29 (b): câu đầu ngắn để shop tổng hợp nhanh
    fallback: TtsConfig | None = None

    @classmethod
    def from_dict(cls, d: dict) -> TtsConfig:
        known = {f.name for f in fields(cls)}
        fb = d.get('fallback')
        kw = {k: v for k, v in d.items() if k in known and k != 'fallback'}
        return cls(**kw, fallback=cls.from_dict(fb) if fb else None)


@dataclass
class VoiceConfig:
    half_duplex: bool = True   # mặc định GĐ2 khi dùng loa (docs/spike/voice.md mục 4); tai nghe thì đặt False
    # GĐ3 (docs/spike/full-duplex-plan.md): full-duplex = half_duplex False. Cờ đo: ghi xác suất VAD từng khối
    # (chỉ số, không audio, không chữ) ra JSONL cục bộ để quét ngưỡng offline. Mặc định tắt.
    vad_trace_path: str | None = None
    echo_tail_ms: int = 300    # sau khi trang báo phát xong: còn tiếng vọng/âm dư; vẫn coi như "đang nói" chừng này
    log_text: bool = False
    speculative_stt: bool = True   # L-17: phát user.utterance_partial ở mỗi khoảng ngừng (đã duyệt)
    end_of_turn_silence_ms: int = 5000   # L-17: chỉ chốt lượt khi im lặng chừng này
    max_turn_s: float = 0.0              # L-25: 0 = không giới hạn thời gian nói trước khi chốt lượt
    commit_words: tuple[str, ...] = ('xong', 'hết')   # L-17: nói ở cuối câu để gửi ngay
    max_partials_per_turn: int = 4       # L-22: quá thì ngừng phát partial, brain soạn 1 bản lúc chốt
    vad: VadConfig = field(default_factory=VadConfig)
    stt: SttConfig = field(default_factory=SttConfig)
    # L-12 sửa theo L-31 (T4.20): gpt-4o-mini-tts → Piper cục bộ. Đã bỏ Gemini (phí huỷ sau byte đầu rất lớn).
    tts: TtsConfig = field(default_factory=lambda: TtsConfig(
        fallback=TtsConfig(engine='piper', model='vi_VN-vais1000-medium', voice='', instructions='')))

    @classmethod
    def from_dict(cls, d: dict) -> VoiceConfig:
        """Nhận dict của mục [voice] (đã parse từ config.toml); khoá lạ bị bỏ qua."""
        def pick(c, sub):
            known = {f.name for f in fields(c)}
            return c(**{k: v for k, v in (sub or {}).items() if k in known})
        cfg = cls(half_duplex=d.get('half_duplex', True), log_text=d.get('log_text', False),
                  speculative_stt=d.get('speculative_stt', True),
                  vad_trace_path=d.get('vad_trace_path'),
                  echo_tail_ms=d.get('echo_tail_ms', 300),
                  end_of_turn_silence_ms=d.get('end_of_turn_silence_ms', 5000),
                  max_turn_s=d.get('max_turn_s', 0.0),
                  commit_words=tuple(d.get('commit_words', ('xong', 'hết'))),
                  max_partials_per_turn=d.get('max_partials_per_turn', 4),
                  vad=pick(VadConfig, d.get('vad')), stt=pick(SttConfig, d.get('stt')))
        if 'tts' in d:
            cfg.tts = TtsConfig.from_dict(d['tts'])
        return cfg

    @classmethod
    def from_toml(cls, data: dict) -> VoiceConfig:
        """Đọc config/config.toml đã parse (L-24): mục [voice] (gồm [voice.vad], [voice.stt]) và mục [tts].

        [tts] có các khoá chung (base_url, key_path, timeout_s, max_inflight, first_clause_min_chars,
        prefetch_segments) và [[tts.chain]]: danh sách engine theo thứ tự dự phòng, phần tử đầu là engine chính.
        Mỗi phần tử: engine, model, voice, instructions, local_dir (Piper).
        """
        rate = (data.get('cost') or {}).get('credit_to_vnd')
        if rate:
            from .tts.base import set_credit_to_vnd
            set_credit_to_vnd(rate)   # một nguồn tỷ giá với brain ([cost].credit_to_vnd)
        voice = dict(data.get('voice', {}))
        tts = data.get('tts')
        if tts is not None:
            voice['tts'] = tts_from_section(tts)
        cfg = cls.from_dict({k: v for k, v in voice.items() if k != 'tts'})
        if 'tts' in voice:
            cfg.tts = voice['tts'] if isinstance(voice['tts'], TtsConfig) else TtsConfig.from_dict(voice['tts'])
        return cfg


def tts_from_section(sec: dict) -> TtsConfig:
    """[tts] + [[tts.chain]] -> TtsConfig lồng nhau qua .fallback. Không có chain thì đọc như một engine."""
    common = {k: v for k, v in sec.items() if k != 'chain'}
    chain = sec.get('chain')
    if not chain:
        return TtsConfig.from_dict(common)
    known = {f.name for f in fields(TtsConfig)} - {'fallback'}
    node = None
    for item in reversed(chain):
        kw = {k: v for k, v in {**common, **item}.items() if k in known}
        kw.setdefault('instructions', '')
        node = TtsConfig(**kw, fallback=node)
    return node


class VoiceConfigError(ValueError):
    pass


def tts_chain(cfg: TtsConfig | None) -> list[TtsConfig]:
    out = []
    while cfg is not None:
        out.append(cfg)
        cfg = cfg.fallback
    return out


def check_tts_chain(cfg: VoiceConfig) -> None:
    """T4.20/L-31: không cho chạy với Gemini trong chuỗi TTS, trừ khi [tts].allow_gemini_tts = true."""
    chain = tts_chain(cfg.tts)
    if any(c.engine == 'gemini' for c in chain) and not cfg.tts.allow_gemini_tts:
        raise VoiceConfigError(
            'Chuỗi [[tts.chain]] còn engine "gemini". Shop tính 1.911–3.822đ mỗi lần huỷ Gemini TTS sau byte đầu '
            '(L-31). Bỏ Gemini khỏi chuỗi, hoặc đặt [tts].allow_gemini_tts = true nếu thật sự muốn.')


def load_voice_config(path: str | Path) -> VoiceConfig:
    import tomllib
    with open(path, 'rb') as f:
        return VoiceConfig.from_toml(tomllib.load(f))

"""Cấu hình module voice (mục [voice] trong config.toml, xem docs/contracts/voice.md mục 7).

Trước khi thiết kế được duyệt, API có thể đổi.
"""
from __future__ import annotations

from dataclasses import dataclass, field, fields
from pathlib import Path

try:   # L-42/T4.47: một nguồn với brain (chỉ là đường dẫn, không đọc file)
    from server.brain.credentials import SHOP_KEY_PATH
except ImportError:
    SHOP_KEY_PATH = '~/.config/shopaikey/live-assistant.key'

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
    # L-57 (T5.68 STT tạm, la-lead 11:42): > 0 và < early_stt_ms thì ngừng chừng này đã chạy STT tạm sớm (speech_hint);
    # tới speech_pause / chốt mà không có tiếng mới thì dùng lại, không chạy Whisper lần hai. 0 = tắt (mặc định).
    stt_hint_ms: int = 0
    settle_ms: int = 700            # L-22: ngừng ≥ chừng này mới mở bản soạn sẵn mới (speech_settle)
    end_silence_ms: int = 700
    max_utterance_s: float = 30.0
    pre_roll_ms: int = 300          # giữ thêm tiếng trước điểm báo bắt đầu, để không mất âm đầu


    def __post_init__(self) -> None:
        # QA review 7a9a23c: stt_hint_ms âm từng làm hint phát ở mọi khối có tiếng. Chỉ nhận 0 (tắt) hoặc 0 < x < early_stt_ms.
        h = self.stt_hint_ms
        if type(h) is not int or not (h == 0 or 0 < h < self.early_stt_ms):
            raise VoiceConfigError(f'vad.stt_hint_ms phải là 0 (tắt) hoặc số nguyên trong (0, early_stt_ms={self.early_stt_ms})')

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
    # T5.45: câu có quá chừng này từ mỗi giây audio (gồm cả im lặng cuối) là ảo giác (W12 buổi G2: 14 từ/1,6 s)
    max_words_per_s: float = 7.0
    # T5.45: thêm từ của hồ sơ làm `hotwords` cho faster-whisper; TẮT tới khi có số đo với giọng thật
    hotwords: bool = False
    # Chỉ nhiệt độ 0: tắt vòng giải mã lại ở nhiệt độ cao, vốn làm câu rác mất 2,6–3,1 s (đo 22/10).
    temperatures: tuple[float, ...] = (0.0,)
    timeout_s: float = 10.0         # T5.18: Whisper treo quá chừng này thì bỏ lượt, đổi thread, nạp lại model
    # Tải PC + điện thoại (docs/spike/tai-stt-chung.md, la-lead 13:10): mọi lần gọi WhisperModel của cả tiến trình qua
    # MỘT khoá (các phiên chờ nhau thay vì gọi chồng); chờ khoá tính vào stt_ms / stt_wait_ms. TẮT tới khi đo GPU.
    shared_lock: bool = False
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
    key_path: str = SHOP_KEY_PATH       # chỉ ĐƯỜNG DẪN tới key (L-24, L-42), không bao giờ là key
    local_dir: str = '~/.cache/piper'   # chỉ engine piper dùng
    piper_lexicon: bool = True          # T4.27: phiên âm từ kỹ thuật tiếng Anh trước khi đưa cho Piper
    # T4.40 (L-37): engine vieneu_local chạy trong worker riêng bằng python của venv riêng
    worker_python: str = '~/.cache/la-voice-ttsr/venv-vieneu/bin/python'
    worker_socket: str = ''             # rỗng: $XDG_RUNTIME_DIR/live-assistant-vieneu-<pid>.sock
    worker_device: str = 'cuda'
    worker_args: tuple[str, ...] = ()   # vd ('--fake',) trong test
    fixture_dir: str = ''               # engine fixture: thư mục file mẫu (T5.27); rỗng = tests/fixtures/tts/g2
    timeout_s: float = 6.0          # thời gian chờ byte đầu tiên
    max_inflight: int = 2
    first_clause_min_chars: int = 25
    # T5.90 (thử nghiệm, mặc định tắt): cắt sớm ở dấu phẩy BẤT KỲ có phần trước ≥ first_clause_min_chars, thay vì chỉ
    # xét dấu phẩy đầu tiên (phẩy đầu ngắn hơn ngưỡng thì phẩy sau đủ dài vẫn được cắt, không phải chờ vượt 60 ký tự)
    first_clause_any_comma: bool = False
    prefetch_segments: int = 1      # L-17: số câu soạn sẵn (đệm RAM) trước khi chốt lượt
    # L-29: hedge so le giữa các tầng của chuỗi (giây, tính từ lúc bắt đầu câu hoặc lúc promote).
    # L-37 (T4.40): VieNeu → gpt-4o-mini-tts → Piper. Shop chỉ được gọi khi VieNeu chưa có tiếng sau 1,0 s;
    # Piper lúc 2,8 s (câu đầu, = 1,0 + 1,8 của L-32) và 5,0 s (câu sau).
    hedge_first_s: tuple[float, ...] = (1.0, 2.8)
    hedge_rest_s: tuple[float, ...] = (-0.5, 1.5)   # seg ≥1: tính từ lúc câu trước dự kiến phát xong (T4.40)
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
class CableRecordingConfig:
    """Q6: chỉ bài thử /stt có marker/case_id, không tự bật khi có code."""
    enabled: bool = False
    owner_q6_approved: bool = False
    directory: str = ''             # để trống: không truy cập ổ đĩa; lead đặt đường dẫn tuyệt đối sau Q6
    retention_days: int = 7

    def __post_init__(self):
        if type(self.enabled) is not bool or type(self.owner_q6_approved) is not bool:
            raise VoiceConfigError('cable_recording: enabled/owner_q6_approved phải là bool')
        if type(self.retention_days) is not int or not 1 <= self.retention_days <= 7:
            raise VoiceConfigError('cable_recording: retention_days phải là số nguyên 1..7')
        if not isinstance(self.directory, str) or self.directory and not Path(self.directory).is_absolute():
            raise VoiceConfigError('cable_recording: directory phải trống hoặc đường dẫn tuyệt đối')
        if self.enabled and self.owner_q6_approved and not self.directory:
            raise VoiceConfigError('cable_recording: phải đặt directory khi bật sau Q6')

    @property
    def active(self) -> bool:
        return self.enabled and self.owner_q6_approved


@dataclass
class VoiceConfig:
    half_duplex: bool = True   # mặc định GĐ2 khi dùng loa (docs/spike/voice.md mục 4); tai nghe thì đặt False
    # GĐ3 (docs/spike/full-duplex-plan.md): full-duplex = half_duplex False. Cờ đo: ghi xác suất VAD từng khối
    # (chỉ số, không audio, không chữ) ra JSONL cục bộ để quét ngưỡng offline. Mặc định tắt.
    vad_trace_path: str | None = None
    tts_fixture_dir: str | None = None   # T5.27, chỉ khi đo: đặt fixture_dir cho mọi tầng TTS (--voice-set)
    echo_tail_ms: int = 300    # sau khi trang báo phát xong: còn tiếng vọng/âm dư; vẫn coi như "đang nói" chừng này
    log_text: bool = False
    speculative_stt: bool = True   # L-17: phát user.utterance_partial ở mỗi khoảng ngừng (đã duyệt)
    end_of_turn_silence_ms: int = 5000   # L-17: chỉ chốt lượt khi im lặng chừng này
    max_turn_s: float = 0.0              # L-25: 0 = không giới hạn thời gian nói trước khi chốt lượt
    commit_words: tuple[str, ...] = ('xong', 'hết')   # L-17: nói ở cuối câu để gửi ngay
    max_partials_per_turn: int = 4       # L-22: quá thì ngừng phát partial, brain soạn 1 bản lúc chốt
    # T5.68 (thử nghiệm, 0 = tắt): chốt bằng phím mà sau bản STT tạm chỉ có ≤ chừng này ms tiếng (khối VAD
    # p ≥ neg_threshold) thì dùng lại bản tạm thay vì chạy lại Whisper cả câu. Có thể mất một tiếng rất ngắn.
    commit_reuse_tail_voice_ms: int = 0
    vad: VadConfig = field(default_factory=VadConfig)
    stt: SttConfig = field(default_factory=SttConfig)
    # L-37 (T4.40): VieNeu (trong máy) → gpt-4o-mini-tts → Piper. Đã bỏ Gemini (L-31).
    tts: TtsConfig = field(default_factory=lambda: TtsConfig(
        engine='vieneu_local', model='vieneu-v3-turbo', voice='Ngọc Huyền', instructions='',
        fallback=TtsConfig(fallback=TtsConfig(engine='piper', model='vi_VN-vais1000-medium', voice='',
                                              instructions=''))))

    cable_recording: CableRecordingConfig = field(default_factory=CableRecordingConfig)

    def _apply_fixture_dir(self) -> None:
        if self.tts_fixture_dir:
            for c in tts_chain(self.tts):
                c.fixture_dir = self.tts_fixture_dir

    @classmethod
    def from_dict(cls, d: dict) -> VoiceConfig:
        """Nhận dict của mục [voice] (đã parse từ config.toml); khoá lạ bị bỏ qua."""
        def pick(c, sub):
            known = {f.name for f in fields(c)}
            return c(**{k: v for k, v in (sub or {}).items() if k in known})
        cfg = cls(half_duplex=d.get('half_duplex', True), log_text=d.get('log_text', False),
                  speculative_stt=d.get('speculative_stt', True),
                  vad_trace_path=d.get('vad_trace_path'), tts_fixture_dir=d.get('tts_fixture_dir'),
                  echo_tail_ms=d.get('echo_tail_ms', 300),
                  end_of_turn_silence_ms=d.get('end_of_turn_silence_ms', 5000),
                  max_turn_s=d.get('max_turn_s', 0.0),
                  commit_words=tuple(d.get('commit_words', ('xong', 'hết'))),
                  max_partials_per_turn=d.get('max_partials_per_turn', 4),
                  commit_reuse_tail_voice_ms=d.get('commit_reuse_tail_voice_ms', 0),
                  vad=pick(VadConfig, d.get('vad')), stt=pick(SttConfig, d.get('stt')),
                  cable_recording=pick(CableRecordingConfig, d.get('cable_recording')))
        if 'tts' in d:
            cfg.tts = TtsConfig.from_dict(d['tts'])
        cfg._apply_fixture_dir()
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
        cfg._apply_fixture_dir()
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


def check_tts_chain(cfg: VoiceConfig) -> list[str]:
    """T4.20/L-31: không cho chạy với Gemini trong chuỗi TTS, trừ khi [tts].allow_gemini_tts = true.
    T4.40: trả danh sách cảnh báo (không chặn) nếu vieneu_local thiếu python của venv riêng: chuỗi vẫn chạy bằng tầng sau."""
    import os
    chain = tts_chain(cfg.tts)
    warnings = [f'vieneu_local: không thấy {c.worker_python}; sẽ dùng tầng sau của chuỗi'
                for c in chain if c.engine == 'vieneu_local' and not os.path.exists(os.path.expanduser(c.worker_python))]
    if any(c.engine == 'gemini' for c in chain) and not cfg.tts.allow_gemini_tts:
        raise VoiceConfigError(
            'Chuỗi [[tts.chain]] còn engine "gemini". Shop tính 1.911–3.822đ mỗi lần huỷ Gemini TTS sau byte đầu '
            '(L-31). Bỏ Gemini khỏi chuỗi, hoặc đặt [tts].allow_gemini_tts = true nếu thật sự muốn.')
    return warnings


def load_voice_config(path: str | Path) -> VoiceConfig:
    import tomllib
    with open(path, 'rb') as f:
        return VoiceConfig.from_toml(tomllib.load(f))

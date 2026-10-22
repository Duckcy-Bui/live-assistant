"""Ngưỡng đề xuất T5.6; chỉ cấu hình, không tự bật quan sát."""
from dataclasses import dataclass


@dataclass(frozen=True)
class ObservePolicy:
    window_s: float = 3600
    view_cooldown_s: float = 60
    speech_cooldown_s: float = 180
    user_quiet_s: float = 5
    assistant_quiet_s: float = 10
    candidate_ttl_s: float = 120
    frame_timeout_s: float = 2
    frame_max_age_s: float = 2
    stable_ms: int = 2000
    change_bp: int = 800
    small_change_bp: int = 100
    tile_change_bp: int = 2500
    grid: int = 4
    stable_delta_bp: int = 100
    stable_samples: int = 2
    candidate_min_gap_ms: int = 2000
    max_views: int = 12
    max_speeches: int = 6
    max_frames: int = 24
    max_group_frames: int = 2
    observe_vnd: float = 400
    hour_vnd: float = 7000
    llm_reserve_vnd: float = 20
    tts_reserve_vnd: float = 25
    max_output_tokens: int = 128
    max_sentence_words: int = 12
    max_sentence_chars: int = 160
    max_label_chars: int = 64
    max_prompt_bytes: int = 1600
    max_recent_labels: int = 4
    stuck_after_s: float = 90

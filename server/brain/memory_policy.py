"""Ngưỡng đề xuất T5.11, chỉ có hiệu lực khi master memory được bật sau duyệt."""
from dataclasses import dataclass


@dataclass(frozen=True)
class MemoryPolicy:
    retention_days: int = 30
    max_notes: int = 20
    max_content_chars: int = 1500
    max_file_bytes: int = 8192
    max_title_words: int = 8
    max_title_chars: int = 80
    max_done: int = 3
    max_pending: int = 2
    max_uncertain: int = 2
    max_next_chars: int = 160
    max_source_messages: int = 40
    max_source_chars: int = 12000
    cleanup_interval_s: float = 86400
    window_s: float = 3600
    max_generations: int = 3
    max_speech_groups: int = 3
    memory_vnd: float = 200
    hour_vnd: float = 7000
    llm_reserve_vnd: float = 40
    tts_reserve_vnd: float = 25
    max_output_tokens: int = 512
    confirm_ttl_s: float = 300
    epoch_check_s: float = .1
    max_operations: int = 512
    max_drafts: int = 8

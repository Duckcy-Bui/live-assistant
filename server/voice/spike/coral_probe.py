"""T4.93: thử ĐÚNG 1 request gpt-4o-mini-tts coral sau khi key live-assistant.key đổi sang nhóm Claude Code Max.

Gọi API THẬT, chỉ chạy khi la-lead cấp GO (L-43). Câu cố định "Xin chào." (khoảng 0,6 s audio, ước < 1đ).
Chụp usage của shop trước và sau (mỗi lần 1 GET, chờ --settle-s giây cho shop cập nhật), dừng nếu delta vượt
--max-run-vnd. Ghi: mã HTTP, content-type, lỗi (cắt 200 ký tự, không chứa key), thời gian tới byte đầu, số byte audio.
Không in key, không thử lại, không gọi request thứ hai.

  .venv/bin/python -m server.voice.spike.coral_probe --max-run-vnd 2 --out data/tts-bench/t4.93-coral-<giờ>.json
"""
from __future__ import annotations

import argparse
import asyncio
import json
import time
from pathlib import Path

from server.voice.config import REPO_ROOT, load_voice_config, tts_chain
from server.voice.spike.shop_usage import snapshot
from server.voice.tts import TtsError
from server.voice.tts.openai import OpenAiTts

TEXT = 'Xin chào.'


def coral_config():
    """Tầng openai trong chuỗi của config/config.toml (key_path, base_url, model, voice đúng như lúc chạy)."""
    tts = load_voice_config(REPO_ROOT / 'config/config.toml').tts
    cfg = next((c for c in tts_chain(tts) if c.engine == 'openai'), None)
    if cfg is None:
        raise SystemExit('config/config.toml không có tầng openai trong [[tts.chain]]')
    return cfg


async def one_request(eng: OpenAiTts) -> dict:
    t0 = time.monotonic()
    out = {'model': eng.cfg.model, 'voice': eng.cfg.voice, 'text_chars': len(TEXT), 'first_byte_ms': None,
           'audio_bytes': 0, 'ok': False}
    try:
        async for chunk in eng.synth(TEXT):
            if out['first_byte_ms'] is None:
                out['first_byte_ms'] = round((time.monotonic() - t0) * 1000)
            out['audio_bytes'] += len(chunk)
        out['ok'] = out['audio_bytes'] > 0
    except TtsError as e:
        out.update(error_kind=e.kind, status=e.status, error=str(e)[:200])
    out['total_ms'] = round((time.monotonic() - t0) * 1000)
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description='Thử đúng 1 request TTS coral (cần GO của la-lead, L-43)')
    ap.add_argument('--max-run-vnd', type=float, required=True)
    ap.add_argument('--settle-s', type=float, default=5.0, help='chờ shop cập nhật usage trước khi chụp lại')
    ap.add_argument('--out', type=Path, required=True)
    a = ap.parse_args(argv)
    if not 0 < a.max_run_vnd <= 5:
        ap.error('--max-run-vnd phải trong (0, 5]')
    cfg = coral_config()
    before = snapshot(ledger_path=None)
    res = asyncio.run(one_request(OpenAiTts(cfg)))
    time.sleep(a.settle_s)
    after = snapshot(ledger_path=None)
    delta = round(after['vnd'] - before['vnd'], 4)
    report = {'request': res, 'shop_usage_before': before, 'shop_usage_after': after, 'shop_delta_vnd': delta,
              'max_run_vnd': a.max_run_vnd, 'over_cap': delta > a.max_run_vnd,
              'note': 'delta của cả key (L-43); chỉ đúng khi không lần chạy nào khác dùng key này cùng lúc'}
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(report, ensure_ascii=False, indent=1))
    print(json.dumps({'ok': res['ok'], 'status': res.get('status'), 'error': res.get('error'),
                      'first_byte_ms': res['first_byte_ms'], 'shop_delta_vnd': delta}, ensure_ascii=False))
    return 0 if not report['over_cap'] else 3


if __name__ == '__main__':
    raise SystemExit(main())

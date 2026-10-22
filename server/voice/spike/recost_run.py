"""T4.22/T4.25: tính lại tiền ledger của một lần chạy bench theo giá TTS mới, offline (chỉ đọc ledger + file kết quả).

Lấy các bản ghi ledger được thêm trong lần chạy: từ ledger_before.requests đến ledger_after.requests của file kết quả
(thứ tự chèn, ngày của ledger_before). Tách theo dạng id: TTS (voice) là uuid4 hex 32 ký tự, LLM (brain) là uuid có gạch.
TTS estimated nhân AUDIO_TOKENS_PER_MIN mới/cũ; TTS unknown (bản openai thua, giữ ở mức trần UPPER_MS_PER_CHAR)
đổi sang giá đủ của câu (MS_PER_CHAR). LLM giữ nguyên.

  .venv/bin/python -m server.voice.spike.recost_run bench/results/t4.12-final-20261022-32.json --shop-delta 604.38
"""
from __future__ import annotations

import argparse
import json
import re
import sqlite3
from collections import defaultdict
from pathlib import Path

from server.voice.config import MAIN_ROOT
from server.voice.speaker import UPPER_MS_PER_CHAR
from server.voice.tts.openai import AUDIO_TOKENS_PER_MIN, MS_PER_CHAR

OLD_TOKENS_PER_MIN = 1250   # trước T4.22
HEX32 = re.compile(r'[0-9a-f]{32}')


def run_rows(result: dict, ledger: Path) -> list[tuple]:
    a, b = result['ledger_before'], result['ledger_after']
    con = sqlite3.connect(f'file:{ledger}?mode=ro', uri=True)
    try:
        rows = con.execute('select rowid, id, reserved, amount, status from requests where day=? order by rowid',
                           (a['day'],)).fetchall()
    finally:
        con.close()
    return rows[a['requests']:b['requests']]


def recost(rows: list[tuple]) -> dict:
    scale = AUDIO_TOKENS_PER_MIN / OLD_TOKENS_PER_MIN
    cancel_scale = MS_PER_CHAR / UPPER_MS_PER_CHAR * scale
    agg = defaultdict(lambda: {'n': 0, 'old': 0.0, 'new': 0.0})
    llm_unknown = []
    for _, rid, reserved, amount, status in rows:
        kind = 'tts' if HEX32.fullmatch(rid) else 'llm'
        old = float(amount)
        new = old * scale if (kind, status) == ('tts', 'estimated') else \
            old * cancel_scale if (kind, status) == ('tts', 'unknown') else old
        g = agg[f'{kind}/{status}']
        g['n'] += 1
        g['old'] += old
        g['new'] += new
        if (kind, status) == ('llm', 'unknown'):
            llm_unknown.append({'id': rid, 'reserved_vnd': float(reserved), 'amount_vnd': old})
    groups = {k: {'n': v['n'], 'old_vnd': round(v['old'], 2), 'new_vnd': round(v['new'], 2)} for k, v in agg.items()}
    return {'groups': groups, 'old_total_vnd': round(sum(v['old'] for v in agg.values()), 2),
            'new_total_vnd': round(sum(v['new'] for v in agg.values()), 2), 'llm_unknown': llm_unknown,
            'factors': {'tts_estimated': round(scale, 4), 'tts_unknown_to_full': round(cancel_scale, 4)}}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('result', type=Path)
    ap.add_argument('--ledger', type=Path, default=MAIN_ROOT / 'server/brain/runtime-data/ledger.sqlite3')
    ap.add_argument('--shop-delta', type=float, help='chênh lệch số dư shop (đ) của lần chạy, để in % lệch')
    a = ap.parse_args(argv)
    res = recost(run_rows(json.loads(a.result.read_text()), a.ledger))
    if a.shop_delta:
        s = a.shop_delta
        res['shop_delta_vnd'] = s
        res['old_diff_pct'] = round((res['old_total_vnd'] - s) / s * 100, 2)
        res['new_diff_pct'] = round((res['new_total_vnd'] - s) / s * 100, 2)
    print(json.dumps(res, ensure_ascii=False, indent=1))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

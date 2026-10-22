"""T4.31: audio câu hỏi G2 bằng gpt-4o-mini-tts coral (giọng mặc định L-05), thay Piper khi đo độ đúng G2-04.

Nguồn: tests/fixtures/g2/cases.json, gồm 20 ca guidance và 10 ca observation_limits, cộng 2 câu "Nghĩ kỹ, <C04>" và
"Nghĩ kĩ, <N04>". Lưu tests/fixtures/tts/g2-questions/<id>.wav (PCM s16le mono 16 kHz, đúng định dạng AUDIO_IN)
kèm manifest.json. Gọi API THẬT: từng request một, không huỷ stream, dừng nếu tiêu ≥ --stop-vnd (đo bằng số dư shop).
Ca đã có file và sha256 khớp manifest thì bỏ qua (chạy lại không tốn tiền).

  .venv/bin/python -m server.voice.spike.g2_question_audio --only C01          # request đầu, chạy một mình
  .venv/bin/python -m server.voice.spike.g2_question_audio --stop-vnd 180      # phần còn lại
"""
from __future__ import annotations

import argparse
import asyncio
import datetime as dt
import hashlib
import json
import subprocess
from pathlib import Path

from server.voice.config import REPO_ROOT, TtsConfig
from server.voice.spike.shop_usage import cents_to_vnd, fetch_usage_cents
from server.voice.tts.openai import OpenAiTts

CASES = REPO_ROOT / 'tests/fixtures/g2/cases.json'
OUT = REPO_ROOT / 'tests/fixtures/tts/g2-questions'


def items() -> list[dict]:
    d = json.loads(CASES.read_text(encoding='utf-8'))
    out = [{'id': c['id'], 'source': c['id'], 'text': c['question']} for c in d['guidance'] + d['observation_limits']]
    q = {c['id']: c['question'] for c in d['guidance']}
    out.append({'id': 'C04-nghi-ky', 'source': 'C04', 'text': f'Nghĩ kỹ, {q["C04"]}'})
    out.append({'id': 'N04-nghi-ki', 'source': 'N04', 'text': f'Nghĩ kĩ, {q["N04"]}'})
    # L-33: lượt 1 trung tính của các ca so ảnh (C05/G05)
    out.append({'id': 'previous-image', 'source': 'previous-image', 'text': 'Màn hình này đang hiện gì?'})
    return out


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


async def one(eng: OpenAiTts, it: dict) -> dict:
    pcm = bytearray()
    async for c in eng.synth(it['text']):
        pcm += c
    path = OUT / f'{it["id"]}.wav'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 's16le', '-ar', '24000', '-ac', '1', '-i', '-',
                    '-ar', '16000', '-ac', '1', '-c:a', 'pcm_s16le', str(path)], input=bytes(pcm), check=True)
    return {**it, 'file': path.name, 'sha256': sha256(path), 'model': eng.cfg.model, 'voice': eng.cfg.voice,
            'format': 'wav pcm_s16le mono 16000 Hz', 'audio_s': round(len(pcm) / 48000, 2),
            'created': dt.datetime.now().astimezone().isoformat(timespec='seconds')}


async def run(only: set[str] | None, stop_vnd: float, max_requests: int) -> list[dict]:
    OUT.mkdir(parents=True, exist_ok=True)
    mpath = OUT / 'manifest.json'
    manifest = {r['id']: r for r in json.loads(mpath.read_text())['items']} if mpath.exists() else {}
    cfg = TtsConfig(timeout_s=60)       # mặc định L-05: gpt-4o-mini-tts coral + instructions
    eng = OpenAiTts(cfg)
    start = cents_to_vnd(fetch_usage_cents())
    done = []
    sent = 0
    for it in items():
        if only and it['id'] not in only:
            continue
        old = manifest.get(it['id'])
        f = OUT / f'{it["id"]}.wav'
        if old and old['text'] == it['text'] and f.exists() and sha256(f) == old['sha256']:
            continue
        if sent >= max_requests:
            print(f'dừng: đã gửi {sent} request (trần --max-requests)')
            break
        sent += 1
        try:
            r = await one(eng, it)
        except Exception as e:  # noqa: BLE001 - request treo/lỗi: ghi rồi dừng, không thử lại tự động
            print(f'{it["id"]}: lỗi {type(e).__name__} (kind={getattr(e, "kind", None)}); dừng để kiểm tiền')
            break
        await asyncio.sleep(5)
        r['spent_run_vnd'] = round(cents_to_vnd(fetch_usage_cents()) - start, 2)
        manifest[it['id']] = r
        done.append(r)
        mpath.write_text(json.dumps({'source': str(CASES.relative_to(REPO_ROOT)), 'items': list(manifest.values())},
                                    ensure_ascii=False, indent=1))
        print(json.dumps({k: r[k] for k in ('id', 'audio_s', 'spent_run_vnd')}, ensure_ascii=False), flush=True)
        if r['spent_run_vnd'] >= stop_vnd:
            print(f'dừng: đã tiêu {r["spent_run_vnd"]}đ ≥ {stop_vnd}đ')
            break
    return done


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--only', help='mã ca, ngăn bằng dấu phẩy')
    ap.add_argument('--stop-vnd', type=float, default=180.0)
    ap.add_argument('--max-requests', type=int, default=34)
    a = ap.parse_args(argv)
    asyncio.run(run(set(a.only.split(',')) if a.only else None, a.stop_vnd, a.max_requests))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

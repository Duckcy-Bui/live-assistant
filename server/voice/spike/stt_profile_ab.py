"""W19: A/B prompt trên fixture TTS công khai, không API/cổng/âm owner. GPU cần slot lead.

Mặc định chỉ in kế hoạch (không nạp model). --gpu mới chạy Whisper cục bộ.
Kết quả chỉ có mã/chỉ số/hash, không chứa chữ nhận dạng hay chữ chuẩn.
"""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import os
import subprocess
from datetime import datetime
from pathlib import Path

import numpy as np

from server.voice.config import REPO_ROOT, SttConfig
from server.voice.stt import Stt, SttError, rejection_diagnostics
from server.voice.usb_stt import load_prompts
from server.voice.wer import load_tsv, misheard_terms, score, tech_terms

SHORT = {'code': 'Python, traceback, Git, commit, branch, WebSocket, API.',
         'viet-tai-lieu': 'Markdown, Word, PDF, DOCX, heading.'}
ARMS = ('current', 'current_hotwords', 'short', 'short_hotwords')
TERMS = ('branch', 'heading', 'PDF', 'traceback', 'WebSocket', 'Word')
SOURCES = ('g2', 'g2-vieneu')


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def arm_config(arm: str, profile: str, prompts: dict[str, str]) -> tuple[SttConfig, str]:
    if arm not in ARMS:
        raise ValueError('arm')
    prompt = SHORT.get(profile, prompts[profile]) if arm.startswith('short') else prompts[profile]
    return SttConfig(hotwords=arm.endswith('_hotwords')), prompt


def measure(item, result) -> dict:
    # Câu bị loại: người dùng nhận chữ rỗng, nên phải tính toàn bộ từ bị mất vào WER.
    accepted = '' if result.rejected else result.text
    end = score(item.reference, accepted)
    raw = score(item.reference, result.text)
    return {'id': item.id, 'profile': item.profile, 'n': end.n, 's': end.s, 'd': end.d, 'i': end.i,
            'errors': end.errors, 'wer': end.wer, 'raw_errors': raw.errors,
            'rejected': result.rejected, 'rule': result.reject_rule, 'audio_ms': result.audio_ms,
            'stt_ms': result.stt_ms, 'terms': tech_terms(item.reference, list(TERMS)),
            'missed': misheard_terms(item.reference, accepted, list(TERMS))}


def summarize(rows: list[dict]) -> dict:
    out = {}
    for arm in ARMS:
        rs = [r for r in rows if r['arm'] == arm]
        n = sum(r['n'] for r in rs)
        rejects = {}
        for r in rs:
            if r['rejected']:
                key = r['rejected'] + '/' + (r['rule'] or 'unknown')
                rejects[key] = rejects.get(key, 0) + 1
        out[arm] = {'samples': len(rs), 'n': n, 'errors': sum(r['errors'] for r in rs),
                    'wer': sum(r['errors'] for r in rs) / n if n else None,
                    'raw_wer': sum(r['raw_errors'] for r in rs) / n if n else None,
                    'rejected': rejects,
                    'terms': {term.lower(): {'n': sum(term.lower() in r['terms'] for r in rs),
                                             'missed': sum(term.lower() in r['missed'] for r in rs)} for term in TERMS}}
    return out


def stratified_summaries(rows: list[dict]) -> dict:
    """Phân tầng cùng phép cộng lỗi/từ, không trộn khác biệt TTS/hồ sơ vào tác dụng prompt."""
    return {field: {value: summarize([r for r in rows if r[field] == value])
                    for value in sorted({r[field] for r in rows})}
            for field in ('source', 'profile')}


def plan(root: Path = REPO_ROOT) -> tuple[dict, list]:
    prompts, _ = load_prompts(root / 'profiles/manifest.toml')
    items = load_tsv(root / 'docs/spec/g2-wer-script.tsv')
    files = [(source, item, root / 'tests/fixtures/tts' / source / (item.id + '.mp3'))
             for source in SOURCES for item in items]
    # Pin tất cả đầu vào trước khi nạp GPU; không bỏ âm thiếu hoặc sai lời chuẩn một cách im lặng.
    for source in SOURCES:
        fixture = load_tsv(root / 'tests/fixtures/tts' / source / 'texts.tsv')
        if fixture != items:
            raise ValueError('fixture texts mismatch: ' + source)
    manifest = {'created': datetime.now().astimezone().isoformat(timespec='seconds'), 'speaker': 'tts',
                'api_vnd': 0, 'beam_size': 5, 'arms': list(ARMS), 'sources': list(SOURCES),
                'manifest_sha256': sha(root / 'profiles/manifest.toml'),
                'references_sha256': sha(root / 'docs/spec/g2-wer-script.tsv'),
                'short_prompts': SHORT, 'current_prompts': prompts,
                'audio_sha256': {f'{source}/{item.id}': sha(path) for source, item, path in files}}
    return manifest, files


def decode(path: Path) -> np.ndarray:
    proc = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(path), '-f', 'f32le', '-ac', '1', '-ar', '16000', '-'],
                          capture_output=True, check=True, timeout=20)
    return np.frombuffer(proc.stdout, np.float32)


def write(out: Path, data: dict) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(out.suffix + '.tmp')
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')
    tmp.replace(out)


async def run(manifest: dict, files: list, out: Path, repeats: int) -> int:
    os.environ['HF_HUB_OFFLINE'] = '1'
    os.environ['TRANSFORMERS_OFFLINE'] = '1'
    data = {**manifest, 'repeats': repeats, 'complete': False, 'rows': [], 'warmup_decodes': 0,
            'expected_scored_decodes': len(files) * len(ARMS) * repeats}
    write(out, data)
    stt = None
    try:
        stt = Stt(SttConfig())   # local_files_only=True, một model dùng tuần tự cho tất cả arm
        await stt.transcribe(decode(files[0][2]), manifest['current_prompts'][files[0][1].profile])  # warmup
        data['warmup_decodes'] = 1
        for repeat in range(repeats):
            for index, (source, item, path) in enumerate(files):
                audio = decode(path)
                # Xoay thứ tự arm để giảm thiên lệch làm nóng/tải theo thời gian.
                offset = (index + repeat) % len(ARMS)
                for arm in ARMS[offset:] + ARMS[:offset]:
                    stt.cfg, prompt = arm_config(arm, item.profile, manifest['current_prompts'])
                    result = await stt.transcribe(audio, prompt)
                    row = {'repeat': repeat + 1, 'source': source, 'arm': arm, **measure(item, result)}
                    if result.rejected:
                        row['diagnostics'] = rejection_diagnostics(result, stt.cfg)
                    data['rows'].append(row)
                    data['summary'] = summarize(data['rows'])
                    write(out, data)
                print(f'{repeat + 1} {source}/{item.id} {len(data["rows"])}', flush=True)
        data['stratified_summary'] = stratified_summaries(data['rows'])
        data['complete'] = True
    except SttError as exc:
        data['error'] = exc.kind if exc.kind in ('oom', 'cuda', 'timeout', 'cancelled', 'other') else 'other'
    finally:
        if stt is not None:
            stt.close()
        data['scored_decodes'] = len(data['rows'])
        data['total_decodes'] = data['scored_decodes'] + data['warmup_decodes']
        data['finished'] = datetime.now().astimezone().isoformat(timespec='seconds')
        write(out, data)
    return 0 if data['complete'] else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--gpu', action='store_true', help='chỉ sau slot GO của lead')
    ap.add_argument('--out', type=Path)
    ap.add_argument('--repeats', type=int, default=1)
    args = ap.parse_args(argv)
    if args.repeats < 1 or args.gpu and args.out is None:
        ap.error('repeats >= 1; --gpu cần --out')
    manifest, files = plan()
    if not args.gpu:
        print(json.dumps({**manifest, 'decodes': len(files) * len(ARMS) * args.repeats,
                          'warmup_decodes': 1, 'total_decodes': len(files) * len(ARMS) * args.repeats + 1}, ensure_ascii=False, indent=2))
        return 0
    return asyncio.run(run(manifest, files, args.out, args.repeats))


if __name__ == '__main__':
    raise SystemExit(main())

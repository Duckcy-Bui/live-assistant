"""Q6 offline: bốn arm/câu rồi xoá; chỉ mã/số/từ kỹ thuật công khai, không transcript.

Chạy thật cần --gpu --owner-q6-approved --go-ref sau GO riêng của lead.
Không tạo listener/API/key/TTS; không thay config runtime. Một model, tuần tự.
"""
from __future__ import annotations

import argparse
import asyncio
from collections import Counter
from dataclasses import replace
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import sys

import numpy as np

from server.voice.cap_audio import AudioStore, RecordingError, digest, settings
from server.voice.config import load_voice_config
from server.voice.usb_stt import load_prompts
from server.voice.wer import load_tsv, load_profiles, score, tech_terms, misheard_terms

ARMS = ('current', 'hotwords', 'short', 'no_prompt')
SHORT = {'code': 'Python, traceback, Git, commit, branch, WebSocket, API.',
         'nestwidget': 'NestWidget, Outfy.',
         'viet-tai-lieu': 'Markdown, Word, PDF, DOCX, heading.',
         'chung': 'Live Assistant, Firefox, Bluetooth.'}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write(path, data):
    """Checkpoint riêng600, không ghi chữ/âm; xong ghi bền trước xoá âm."""
    path = Path(path)
    tmp = path.with_name(path.name + '.tmp')
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'w') as f:
        os.fchmod(f.fileno(), 0o600)
        json.dump(data, f, ensure_ascii=True, sort_keys=True, indent=2)
        f.write('\n'); f.flush(); os.fsync(f.fileno())
    tmp.replace(path)


def measured(item, text, terms):
    scored = score(item.reference, text)
    # Chỉ các từ kỹ thuật của manifest CÓ TRONG câu chuẩn; không lưu từ nghe được.
    return {'id': item.id, 'profile': item.profile, 'n': scored.n, 's': scored.s,
            'd': scored.d, 'i': scored.i, 'errors': scored.errors,
            'terms': tech_terms(item.reference, terms),
            'missed': misheard_terms(item.reference, text, terms),
            'alignment_error_positions': [i for i, op in enumerate(scored.ops) if op[0] != 'ok']}


def aggregate(rows):
    n = sum(r['n'] for r in rows)
    errors = sum(r['errors'] for r in rows)
    return {'samples': len(rows), 'n': n, 's': sum(r['s'] for r in rows),
            'd': sum(r['d'] for r in rows), 'i': sum(r['i'] for r in rows),
            'errors': errors, 'wer': errors / n if n else None,
            'rejected': dict(Counter(r['rejected'] for r in rows if r.get('rejected'))),
            'terms': {t: {'n': sum(t in r['terms'] for r in rows),
                          'missed': sum(t in r['missed'] for r in rows),
                          'ids': [r['id'] for r in rows if t in r['missed']]}
                      for t in sorted({t for r in rows for t in r['terms']})}}


def summaries(rows):
    return {arm: {'overall': aggregate([r for r in rows if r['arm'] == arm]),
                  'by_profile': {p: aggregate([r for r in rows if r['arm'] == arm and r['profile'] == p])
                                 for p in sorted({r['profile'] for r in rows})}}
            for arm in ARMS}


async def replay(store, cfg, prompts, items, terms, out, data, factory=None):
    """Không xoá khi arm lỗi; mỗi câu chỉ xoá sau checkpoint đủ4arm."""
    stems = store.records()
    by_id = {it.id: it for it in items}
    pending = []
    for stem in stems:
        audio, meta = store.load(stem)
        item = by_id[meta['case_id']]
        if (meta['profile'] != item.profile or digest(prompts[item.profile]) != meta['prompt_sha256']
                or digest(settings(cfg)) != meta['settings_sha256']):
            raise RecordingError('input_changed')
        pending.append((item.id, stem, meta))
    if len(pending) != len(items) or {r[0] for r in pending} != set(by_id):
        raise RecordingError('case_set')
    if factory is None:
        from server.voice.stt import Stt
        factory = Stt
    engine = factory(cfg)
    try:
        for index, (case, stem, meta) in enumerate(sorted(pending)):
            audio, _ = store.load(stem)
            item = by_id[case]
            data['audio_metrics'].append({'id': case, 'profile': item.profile,
                'samples': len(audio), 'duration_ms': len(audio) * 1000 / 16000,
                'rms': float(np.sqrt(np.mean(audio.astype(np.float64) ** 2))),
                'peak': float(np.max(np.abs(audio))),
                'clip_fraction': float(np.mean(np.abs(audio) >= 0.999)),
                'original_stt_source': meta['stt_source'], 'original_stt_audio_ms': meta['stt_audio_ms'],
                'original_commit_by': meta['commit_by'], 'original_reason': meta['reason']})
            order = ARMS[index % 4:] + ARMS[:index % 4]
            for arm in order:
                engine.cfg = replace(cfg, hotwords=arm == 'hotwords')
                prompt = None if arm == 'no_prompt' else SHORT[item.profile] if arm == 'short' else prompts[item.profile]
                result = await engine.transcribe(audio, prompt)
                accepted = '' if result.rejected else result.text
                row = {'arm': arm, **measured(item, accepted, terms),
                       'rejected': result.rejected, 'rule': result.reject_rule,
                       'stt_ms': result.stt_ms, 'audio_ms': result.audio_ms,
                       'avg_logprob': result.avg_logprob, 'no_speech_prob': result.no_speech_prob,
                       'compression_ratio': result.compression_ratio}
                data['rows'].append(row)
                data['summary'] = summaries(data['rows'])
                write(out, data)
            # Checkpoint chốt đủ arm đã fsync trước khi xoá, không giữ bản âm khác.
            store.delete(stem + '.wav'); store.delete(stem + '.json')
            data['deleted_cases'].append(case)
            write(out, data)
            print(json.dumps({'case_id': case, 'decodes': len(data['rows']), 'deleted': True}), flush=True)
    finally:
        engine.close()


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--directory', type=Path, required=True)
    ap.add_argument('--config', type=Path, required=True)
    ap.add_argument('--manifest', type=Path, required=True)
    ap.add_argument('--reference', type=Path, required=True)
    ap.add_argument('--raw', type=Path, required=True)
    ap.add_argument('--audio-manifest', type=Path, required=True)
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--gpu', action='store_true')
    ap.add_argument('--owner-q6-approved', action='store_true')
    ap.add_argument('--go-ref')
    args = ap.parse_args(argv)
    if not (args.gpu and args.owner_q6_approved and args.go_ref):
        ap.error('Cần GO GPU riêng + owner Q6')
    if args.out.exists():
        ap.error('Output đã có, không ghi đè hoặc tự chạy lại')
    def audit(event, values):
        if event in ('socket.connect', 'socket.bind', 'socket.getaddrinfo'):
            raise RuntimeError('network_blocked')
        if event == 'open' and isinstance(values[0], (str, bytes, os.PathLike)):
            path = os.fsdecode(values[0])
            if '/shopaikey/' in path or path.endswith('/stt-usb.token') or path.endswith('.key'):
                raise RuntimeError('secret_blocked')
    sys.addaudithook(audit)
    os.environ['HF_HUB_OFFLINE'] = '1'; os.environ['TRANSFORMERS_OFFLINE'] = '1'
    cfg = load_voice_config(args.config)
    if not cfg.cable_recording.active or not cfg.stt.local_files_only or cfg.stt.shared_lock or cfg.stt.hotwords:
        ap.error('Cấu hình baseline không khớp')
    prompts, _ = load_prompts(args.manifest)
    items = load_tsv(args.reference)
    profiles = load_profiles(args.manifest)
    terms = sorted({t for p in profiles.values() for t in p.terms})
    from android.tools.cap_wer import doc_ket_qua
    raw = doc_ket_qua(args.raw, {it.id for it in items})
    if len(items) != 30 or sum(len(it.reference.split()) for it in items) != 379 or len(raw) != 30:
        ap.error('Thiếu mẫu')
    baseline = [dict(arm='original_wire', **measured(it, raw[it.id]['text'] if raw[it.id]['loai'] == 'final' else '', terms),
                     rejected=raw[it.id].get('ly_do') if raw[it.id]['loai'] == 'rejected' else None) for it in items]
    manifest = json.loads(args.audio_manifest.read_text())
    for row in manifest['records']:
        for prefix in ('wav', 'metadata'):
            name = row[prefix + '_file']
            if Path(name).name != name or sha(args.directory / name) != row[prefix + '_sha256']:
                raise RecordingError('manifest_mismatch')
    data = {'complete': False, 'go_ref': args.go_ref, 'started': datetime.now().astimezone().isoformat(),
            'arms': list(ARMS), 'short_prompts': SHORT, 'hotwords_policy': 'same profile prompt as initial_prompt and hotwords',
            'baseline_rows': baseline, 'baseline_summary': aggregate(baseline),
            'input_sha256': {name: sha(getattr(args, name)) for name in ('config','manifest','reference','raw','audio_manifest')},
            'rows': [], 'audio_metrics': [], 'deleted_cases': [], 'api_vnd': 0}
    write(args.out, data)
    store = AudioStore(replace(cfg.cable_recording, directory=str(args.directory)), create=False)
    try:
        asyncio.run(replay(store, cfg.stt, prompts, items, terms, args.out, data))
        data['complete'] = len(data['rows']) == 120 and len(data['deleted_cases']) == 30
    except Exception as exc:
        # Chỉ loại lỗi đóng; không in exception tự do/transcript.
        data['error'] = type(exc).__name__ if type(exc).__name__ in ('RecordingError','SttError','ValueError') else 'analysis_error'
    finally:
        store.close()
        data['finished'] = datetime.now().astimezone().isoformat()
        write(args.out, data)
    return 0 if data['complete'] else 2


if __name__ == '__main__':
    raise SystemExit(main())

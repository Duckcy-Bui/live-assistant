"""Q6: kiểm/phân tích lại kho WAV trong máy. Mặc định chỉ inventory, không nạp model.

--analyze cần --owner-q6-approved và GO GPU riêng từ lead. Kết quả chỉ mã/chỉ số.
Mỗi câu phân tích thành công thì xoá WAV/metadata ngay. --cleanup-only không model.
"""
from __future__ import annotations

import argparse
import asyncio
import json
from pathlib import Path

from server.voice.cap_audio import AudioStore, RecordingError, digest, settings
from server.voice.config import CableRecordingConfig, SttConfig, load_voice_config
from server.voice.stt import SttError


async def analyze(store, prompts, cfg, factory=None, references=None):
    # Chỉ import/model sau cổng CLI. Không network/key/TTS/worker.
    import os
    os.environ['HF_HUB_OFFLINE'] = '1'
    os.environ['TRANSFORMERS_OFFLINE'] = '1'
    cfg.local_files_only = True
    cfg.shared_lock = False
    stems = store.records()
    if not stems:
        return []
    loaded = []
    # Kiểm toàn bộ metadata trước khi nạp model để không chạy trên prompt/settings đã đổi.
    for stem in stems:
        audio, meta = store.load(stem)
        profile = meta.get('profile')
        if profile not in prompts or digest(prompts[profile]) != meta.get('prompt_sha256'):
            raise RecordingError('prompt_changed')
        if digest(settings(cfg)) != meta.get('settings_sha256'):
            raise RecordingError('settings_changed')
        loaded.append((stem, meta))
    if factory is None:
        from server.voice.stt import Stt
        factory = Stt
    engine = factory(cfg)
    rows = []
    try:
        for stem, meta in loaded:
            # Kiểm chưa quá hạn trước mỗi decode; không dùng bản RAM nếu cleanup đã xoá ở giữa.
            audio, _ = store.load(stem)
            result = await engine.transcribe(audio, prompts[meta['profile']])
            from server.voice.stt import rejection_diagnostics
            rows.append({'case_id': meta['case_id'], 'audio_ms': result.audio_ms, 'stt_ms': result.stt_ms,
                         'rejected': result.rejected, 'diagnostics': rejection_diagnostics(result, cfg)})
            if references is not None:
                from server.voice.wer import score, misheard_terms
                ref = references[meta['case_id']]
                hyp = '' if result.rejected else result.text
                scored = score(ref, hyp)
                rows[-1].update(n=scored.n, s=scored.s, d=scored.d, i=scored.i, wer=scored.wer,
                                missed=misheard_terms(ref, hyp, ['branch', 'heading', 'PDF', 'traceback', 'WebSocket', 'Word']))
            # Câu xong thì xoá ngay, kể cả một câu sau đó gặp lỗi.
            store.delete(stem + '.wav')
            store.delete(stem + '.json')
    finally:
        engine.close()
    return rows


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--directory', required=True)
    ap.add_argument('--retention-days', type=int, default=7)
    modes = ap.add_mutually_exclusive_group()
    modes.add_argument('--analyze', action='store_true')
    modes.add_argument('--cleanup-only', action='store_true')
    ap.add_argument('--owner-q6-approved', action='store_true')
    ap.add_argument('--config', type=Path)
    ap.add_argument('--manifest', type=Path)
    args = ap.parse_args(argv)
    if args.analyze and not args.owner_q6_approved:
        ap.error('--analyze cần --owner-q6-approved sau owner đồng ý + slot GPU lead')
    try:
        cfg = CableRecordingConfig(directory=args.directory, retention_days=args.retention_days)
        store = AudioStore(cfg, create=False)
        try:
            if args.cleanup_only:
                print(json.dumps({'cleanup': 'done', 'remaining': len(store.records())}))
            elif not args.analyze:
                # Chỉ số lượng file, không mở audio/model; mở store đã cleanup file quá hạn.
                print(json.dumps({'records': len(store.records()), 'model_loaded': False}))
            else:
                from server.voice.usb_stt import DEFAULT_MANIFEST, load_prompts
                prompts, _ = load_prompts(args.manifest or DEFAULT_MANIFEST)
                stt_cfg = load_voice_config(args.config).stt if args.config else SttConfig()
                from server.voice.config import REPO_ROOT
                from server.voice.wer import load_tsv
                refs = {it.id: it.reference for it in load_tsv(REPO_ROOT / 'docs/spec/g2-wer-script.tsv')}
                rows = asyncio.run(analyze(store, prompts, stt_cfg, references=refs))
                print(json.dumps({'complete': True, 'deleted': len(rows), 'rows': rows}, ensure_ascii=True))
        finally:
            store.close()
    except (RecordingError, OSError, SttError, ValueError):
        # Không in đường dẫn/exception/reason tự do. Không ghi transcript/âm sang report khác.
        print(json.dumps({'complete': False, 'error': 'analysis_or_storage_failed'}))
        return 2
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

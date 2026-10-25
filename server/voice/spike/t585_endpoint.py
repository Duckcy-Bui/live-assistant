"""T5.85: chỉ số endpoint từ trace fixture ghim Git + VAD probability replay CPU, không runtime."""
import argparse
from collections import defaultdict
import gzip
import hashlib
import json
import math
from pathlib import Path
import statistics
import subprocess
import tomllib

SOURCES = {
    'q8': ('2d6e1dfdc87d8dbfc7217bbc0fe21d5c3b134032',
           'server/brain/reviews/q8-20261025/result.json.gz',
           '729c94e1c66acb003a16e893bb90997cac686149521f45cc82c062b7b426f36d'),
    'run3': ('2532f11f6f6ba4259c9d251ab61885a7c5dccf1c',
             'server/brain/reviews/t570-run3-20261025/result.json.gz',
             '59b864b1a5c56e70dbcbf426747021ec2ef8c97e3308ef12a853513979d24361'),
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def git(repo, ref, path):
    return subprocess.check_output(['git', 'show', ref + ':' + path], cwd=repo)


def dist(values):
    a = sorted(values)
    return {'n': len(a), 'min': a[0] if a else None, 'p50': statistics.median(a) if a else None,
            'p90': a[math.ceil(.9 * len(a)) - 1] if a else None, 'max': a[-1] if a else None}


def extract(report, run):
    rows, excluded = [], []
    for row in report['results']:
        safe = {k: row[k] for k in ('case_id', 'arm', 'mode', 'status')}
        if row['status'] != 'DONE':
            excluded.append({'run': run, **safe})
            continue
        t = row['timing']
        names = ('speech_end_ms', 'turn_final_ms', 'tts_first_byte_ms', 'tts_api_first_byte_ms')
        if any(type(t.get(k)) not in (int, float) or not math.isfinite(t[k]) for k in names):
            raise ValueError('timing_missing_or_nonfinite')
        pre = t['turn_final_ms'] - t['speech_end_ms']
        post = t['tts_first_byte_ms'] - t['turn_final_ms']
        total = t['tts_first_byte_ms'] - t['speech_end_ms']
        if pre < 0 or post < 0 or abs(total - pre - post) > 1e-6:
            raise ValueError('timing_order_or_identity')
        rows.append({'run': run, **safe, 'pre_final_ms': pre, 'post_final_ms': post,
                     'speech_end_to_tts_ms': total,
                     'backend_pcm_ready_after_speech_end_ms': t['tts_api_first_byte_ms'] - t['speech_end_ms'],
                     'pcm_ready_before_final': t['tts_api_first_byte_ms'] <= t['turn_final_ms']})
    return rows, excluded


def summaries(rows):
    groups = defaultdict(list)
    for row in rows:
        groups['/'.join((row['run'], row['arm'], row['mode']))].append(row)
    output = {}
    for name, group in sorted(groups.items()):
        output[name] = {k: dist([r[k] for r in group]) for k in
                        ('pre_final_ms', 'post_final_ms', 'speech_end_to_tts_ms',
                         'backend_pcm_ready_after_speech_end_ms')}
        output[name]['pcm_ready_before_final_n'] = sum(r['pcm_ready_before_final'] for r in group)
        output[name]['backend_ready_by_ms'] = {str(ms): sum(
            r['backend_pcm_ready_after_speech_end_ms'] <= ms for r in group)
            for ms in (500, 700, 1000, 1500, 2000, 3000, 5000)}
    return output


def replay(endpoint=5000, settle=700, hint=0, gap=None):
    # model=False là đường probability replay sẵn có; không nạp Silero/Whisper/TTS.
    from server.voice.config import VadConfig
    from server.voice.vad import CHUNK_MS, StreamingVad
    vad = StreamingVad(VadConfig(end_silence_ms=endpoint, settle_ms=settle, stt_hint_ms=hint), model=False)
    events = []
    def push(p):
        e = vad.replay(p)
        if e is not None:
            events.append({'kind': e.kind, 'after_voice_ms': e.t_audio_ms - 1024})
    for _ in range(1024 // CHUNK_MS):
        push(.9)
    if gap is None:
        for _ in range(math.ceil((endpoint + CHUNK_MS) / CHUNK_MS)):
            push(.02)
    else:
        if gap % CHUNK_MS:
            raise ValueError('gap_not_multiple_of_frame')
        for _ in range(gap // CHUNK_MS):
            push(.02)
    before_resume = [e for e in events if e['after_voice_ms'] > 0]
    return {'endpoint_ms': endpoint, 'settle_ms': settle, 'hint_ms': hint, 'gap_ms': gap,
            'events_after_voice': before_resume,
            'ended_before_continuation': gap is not None and any(e['kind'] == 'speech_end' for e in before_resume)}


def build(repo):
    rows, excluded, pins = [], [], {}
    for run, (ref, path, expected) in SOURCES.items():
        raw = gzip.decompress(git(repo, ref, path))
        if sha(raw) != expected:
            raise ValueError('raw_sha_mismatch')
        r = json.loads(raw)
        head = r['plan']['measurement_revision']
        cfg_bytes = git(repo, head, 'config/config.toml')
        if sha(cfg_bytes) != r['plan']['pins']['config/config.toml']:
            raise ValueError('config_pin_mismatch')
        full_cfg = tomllib.loads(cfg_bytes.decode())
        cfg = full_cfg['voice']
        pins[run] = {'commit': ref, 'path': path, 'raw_sha256': expected, 'runtime_head': head,
                     'config_sha256': sha(cfg_bytes), 'endpoint_ms': cfg['end_of_turn_silence_ms'],
                     'early_stt_ms': cfg['vad']['early_stt_ms'], 'settle_ms': cfg['vad']['settle_ms'],
                     'base_hint_ms': cfg['vad'].get('stt_hint_ms', 0),
                     'brain_settle_ms': full_cfg['brain']['policy']['settle_ms'],
                     'study_condition_hint_ms': {k: v['stt_hint_ms'] for k, v in
                        r['plan'].get('study', {}).get('conditions', {}).items()}}
        these, missing = extract(r, run)
        rows.extend(these); excluded.extend(missing)
    gaps = (256, 480, 512, 640, 704, 1024, 1504, 2496, 4000, 5024)
    return {'sources': pins, 'quantiles': 'median / nearest-rank ceil(0.9*n)',
            'cohort': 'all scored DONE per arm/mode, descriptive; not paired A/B',
            'rows': rows, 'excluded': excluded, 'groups': summaries(rows),
            'replay_events': [replay(), replay(settle=500), replay(hint=250), replay(endpoint=700), replay(endpoint=500)],
            'scripted_gap_cases': [replay(endpoint=end, gap=gap) for end in (5000, 3000, 1500, 1000, 700, 500) for gap in gaps]}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out', required=True, type=Path)
    a = p.parse_args()
    report = build(Path(__file__).resolve().parents[3])
    a.out.parent.mkdir(parents=True, exist_ok=True)
    with a.out.open('x') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
        f.write('\n')
    print(json.dumps({'done': len(report['rows']), 'excluded': len(report['excluded']),
                      'gap_cases': len(report['scripted_gap_cases']), 'sha256': sha(a.out.read_bytes())}))


if __name__ == '__main__':
    main()

"""Offline artifact -> paired latency + blinded PO packet. No runtime imports/I/O."""
import argparse
import csv
import gzip
import hashlib
import json
import math
import os
from pathlib import Path
import secrets
from statistics import median


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def encoded(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + '\n').encode()


def write(path, value):
    path.write_bytes(encoded(value))


def dist(values):
    values = sorted(values)
    return {'n': len(values), 'p50': median(values) if values else None,
            'p90': values[math.ceil(.9 * len(values)) - 1] if values else None,
            'max': max(values) if values else None}


METRICS = ('final_to_first_text_ms', 'request_to_first_text_ms',
           'text_to_segment_ms', 'final_to_tts_ms', 'final_to_playback_proxy_ms')


def join(row, report):
    """Use exact ready timestamp + SID/turn, then winner ID. Never join by list order."""
    timing = row.get('timing') or {}
    events = [e for batch in report['telemetry'] for e in batch['events']
              if e.get('session_id') == row.get('session_id')
              and e.get('turn_id') == row.get('turn')]
    first = [e for e in events if e['ev'] == 'segment' and not e.get('skipped_empty')
             and e.get('t_ms') == timing.get('first_sentence_ready_ms')]
    if row['status'] != 'DONE':
        return None
    if len(first) != 1:
        raise ValueError('non_unique_first_segment')
    first = first[0]
    rid = first['winner_attempt_id']
    payloads = [p for p in report['request_payloads'] if p['attempt_id'] == rid]
    ends = [e for e in report['attempt_trace'] if e['type'] == 'attempt_end'
            and e['attempt_id'] == rid]
    selected = [e for e in report['attempt_trace'] if e['type'] == 'attempt_selected'
                and e['attempt_id'] == rid]
    if len(payloads) != 1 or len(ends) != 1 or len(selected) != 1:
        raise ValueError('winner_provenance_missing')
    if (payloads[0]['session_id'] != row['session_id']
            or selected[0]['turn'] != row['turn']
            or selected[0]['revision'] != first['revision']):
        raise ValueError('winner_provenance_mismatch')
    if not row.get('seg_status') or any(s != 'played' for s in row['seg_status']):
        raise ValueError('speech_not_confirmed')
    numbers = ('turn_final_ms', 'llm_first_text_ms', 'first_sentence_ready_ms',
               'tts_first_byte_ms', 'playback_start_ms')
    if any(type(timing.get(k)) not in (float, int) or not math.isfinite(timing[k]) for k in numbers):
        raise ValueError('missing_or_invalid_timing')
    segments = [e for e in events if e['ev'] == 'segment' and e['stream_id'] == first['stream_id']]
    return {'payload': payloads[0], 'end': ends[0], 'first': first, 'segments': segments,
            'metrics': {
                'final_to_first_text_ms': timing['llm_first_text_ms'] - timing['turn_final_ms'],
                'request_to_first_text_ms': ends[0]['ttft_ms'],
                'text_to_segment_ms': timing['first_sentence_ready_ms'] - timing['llm_first_text_ms'],
                'final_to_tts_ms': timing['tts_first_byte_ms'] - timing['turn_final_ms'],
                'final_to_playback_proxy_ms': timing['playback_start_ms'] - timing['turn_final_ms']}}


def analyze(report):
    index = {(r['pair'], r['arm']): r for r in report['results']}
    if len(index) != len(report['results']):
        raise ValueError('duplicate_pair_arm')
    pairs, joins = [], {}
    for p in report['plan']['pairs']:
        a, b = (index[(p['pair'], arm)] for arm in ('A', 'B'))
        out = {k: p[k] for k in ('pair', 'case_id', 'suite', 'mode')}
        out['statuses'] = {'A': a['status'], 'B': b['status']}
        out['excluded'] = None
        out['confounds'] = []
        out['metrics'] = None
        for arm, row in (('A', a), ('B', b)):
            joins[(p['pair'], arm)] = join(row, report)
        if any(r['status'] != 'DONE' for r in (a, b)):
            out['excluded'] = 'FAILED_or_UNRUN'
        else:
            ja, jb = (joins[(p['pair'], arm)] for arm in ('A', 'B'))
            if a['stt'] != b['stt']:
                out['confounds'].append('transcript_mismatch')
            for key in ('model', 'image_sha256', 'history_sha256', 'prompt_sha256'):
                if ja['payload'][key] != jb['payload'][key]:
                    out['confounds'].append(key + '_mismatch')
            if a.get('actual_setup') != b.get('actual_setup'):
                out['confounds'].append('actual_setup_mismatch')
            out['metrics'] = {'A': ja['metrics'], 'B': jb['metrics'],
                              'B_minus_A': {k: jb['metrics'][k] - ja['metrics'][k] for k in METRICS}}
        pairs.append(out)
    groups = {}
    for cohort in ('both_DONE', 'matched_provenance'):
        groups[cohort] = {}
        for group in ('guidance/key', 'guidance/silence', 'limits/key', 'all/key', 'all/all'):
            suite, mode = group.split('/')
            planned = [p for p in pairs if (suite == 'all' or p['suite'] == suite)
                       and (mode == 'all' or p['mode'] == mode)]
            used = [p for p in planned if p['metrics'] is not None
                    and (cohort == 'both_DONE' or not p['confounds'])]
            g = {'planned_pairs': len(planned), 'used_pairs': len(used),
                 'excluded_case_ids': [p['case_id'] for p in planned if p not in used]}
            for arm in ('A', 'B', 'B_minus_A'):
                g[arm] = {m: dist([p['metrics'][arm][m] for p in used]) for m in METRICS}
                if arm != 'B_minus_A':
                    passed = sum(p['metrics'][arm]['final_to_tts_ms'] <= 3500 for p in used)
                    g[arm]['within_3500_proxy'] = {'passed': passed, 'observed_pairs': len(used),
                        'planned_pairs': len(planned), 'observed_rate': passed / len(used) if used else None,
                        'planned_rate': passed / len(planned) if planned else None}
            groups[cohort][group] = g
    return {'pairs': pairs, 'groups': groups, 'quality_gate': 'UNASSESSED',
            'latency_acceptance': 'INSUFFICIENT_COMPLETE_PAIRS', 'playback_simulated': True,
            'device_roundtrip_ms': None, 'method': 'median; p90 nearest-rank; paired B-A'}, joins


def mapping(path, report_hash, pairs):
    if not path.exists():
        value = {'schema': 1, 'report_sha256': report_hash, 'nonce': secrets.token_hex(32),
                 'pairs': {str(p['pair']): {'case_id': p['case_id'], 'P': secrets.choice(('A', 'B'))}
                           for p in pairs}}
        for p in value['pairs'].values():
            p['Q'] = 'B' if p['P'] == 'A' else 'A'
        fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd, 'wb') as stream:
            stream.write(encoded(value)); stream.flush(); os.fsync(stream.fileno())
    raw = path.read_bytes()
    value = json.loads(raw)
    if value['report_sha256'] != report_hash or set(value['pairs']) != {str(p['pair']) for p in pairs}:
        raise ValueError('mapping_source_mismatch')
    for p in pairs:
        entry = value['pairs'][str(p['pair'])]
        if entry['case_id'] != p['case_id'] or {entry['P'], entry['Q']} != {'A', 'B'}:
            raise ValueError('invalid_mapping')
    return value, sha(raw)


def blind_row(row, joined, report):
    # Positive allowlist: no arm, timestamps, price, prompt hash, stream ID or run order.
    entry = {k: row.get(k) for k in ('status', 'question', 'stt', 'answer', 'model',
             'image', 'fixture_setup', 'actual_setup', 'with_frame', 'reason',
             'unrun_reason', 'sentences_total', 'sentences_played', 'seg_status',
             'failed_segs', 'unplayed_segs', 'interrupted')}
    entry['source'] = {'session_id': row.get('session_id'), 'turn': row.get('turn'),
                       'row_sha256': sha(encoded(row)), 'attempt_ids': [e['attempt_id']
                           for e in report['attempt_trace'] if e['type'] == 'attempt_start'
                           and e['session_id'] == row.get('session_id') and e.get('turn') == row.get('turn')]}
    entry['segments'] = [] if joined is None else [
        {k: e.get(k) for k in ('piece', 'seg', 'raw', 'say', 'skipped_empty')}
        for e in joined['segments']]
    entry['first_segment'] = None if joined is None else {
        k: joined['first'].get(k) for k in ('piece', 'seg', 'raw', 'say')}
    entry['history_context'] = []
    for prelude in report['prelude_results']:
        if prelude.get('session_id') == row.get('session_id'):
            entry['history_context'].append({k: prelude.get(k) for k in
                ('question', 'stt', 'answer', 'image', 'turn', 'status', 'error', 'actual_setup')})
    entry['input_hashes'] = None if joined is None else {k: joined['payload'][k]
                               for k in ('image_sha256', 'history_sha256')}
    entry['grades'] = {k: None for k in ('ideas', 'critical', 'case_pass', 'first_segment_useful',
        'label_number_unit_cut', 'truncated', 'markdown', 'intonation', 'error_class', 'evidence',
        'D05_strict')}
    return entry


def export(report_raw, root, out, private_map):
    report = json.loads(report_raw)
    analysis, joins = analyze(report)
    out.mkdir(exist_ok=True)
    write(out / 'latency.json', analysis)
    columns = ['pair', 'case_id', 'suite', 'mode', 'arm', 'status', 'excluded', 'confounds', *METRICS]
    with (out / 'latency.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=columns); writer.writeheader()
        for p in analysis['pairs']:
            for arm in ('A', 'B'):
                writer.writerow({**{k: p[k] for k in ('pair', 'case_id', 'suite', 'mode')},
                    'arm': arm, 'status': p['statuses'][arm], 'excluded': p['excluded'],
                    'confounds': ';'.join(p['confounds']),
                    **(p['metrics'][arm] if p['metrics'] else {})})
    mp, commitment = mapping(private_map, sha(report_raw), report['plan']['pairs'])
    cases = json.loads((root / 'tests/fixtures/g2/cases.json').read_bytes())
    cases = {c['id']: c for c in cases['guidance'] + cases['observation_limits']}
    rubric = root / 'docs/spec/t5.70-quality-rubric.md'
    rows = {(r['pair'], r['arm']): r for r in report['results']}
    packet = {'schema': 1, 'task': 'T5.70 run3 blind quality', 'report_sha256': sha(report_raw),
        'plan_sha256': report['plan']['sha256'], 'mapping_commitment_sha256': commitment,
        'rubric_commit': 'd69eefc3192556b0ecae5920a5a497afa5107cc1',
        'rubric_sha256': sha(rubric.read_bytes()),
        'cases_sha256': sha((root / 'tests/fixtures/g2/cases.json').read_bytes()),
        'scores_locked': False, 'quality_gate': 'UNASSESSED', 'cases': []}
    for p in sorted(report['plan']['pairs'], key=lambda p: p['case_id']):
        fixture = cases[p['case_id']]
        item = {k: p[k] for k in ('pair', 'case_id', 'suite', 'mode', 'profile', 'question', 'setup')}
        item['expected'] = fixture['expected']
        item['must_include'] = fixture.get('must_include', [])
        item['critical_errors'] = fixture.get('critical_errors', [])
        for label in ('P', 'Q'):
            arm = mp['pairs'][str(p['pair'])][label]
            item[label] = blind_row(rows[(p['pair'], arm)], joins[(p['pair'], arm)], report)
        packet['cases'].append(item)
    blind = out / 'blind'; blind.mkdir(exist_ok=True)
    image_names = set()
    for item in packet['cases']:
        for label in ('P', 'Q'):
            row = item[label]
            image_names.add(row.get('image'))
            for context in row['history_context']:
                image_names.add(context.get('image'))
            setup = row.get('actual_setup') or {}
            image_names.update(setup.get(k) for k in ('last_frame_image', 'local_image'))
    images = blind / 'images'; images.mkdir(exist_ok=True)
    packet['fixture_png_sources'] = {}
    for name in sorted(image_names - {None}):
        if Path(name).name != name:
            raise ValueError('fixture_image_name_invalid')
        raw = (root / 'tests/fixtures/g2' / name).read_bytes()
        (images / name).write_bytes(raw)
        packet['fixture_png_sources'][name] = {'path': 'images/' + name, 'sha256': sha(raw),
            'note': 'PNG fixture gốc cho người chấm; JPEG gửi model ghim riêng ở input_hashes.'}
    write(blind / 'packet.json', packet)
    md = ['# T5.70 run3 — bảng chấm mù P/Q', '',
          'Chấm độc lập P/Q theo rubric d69eefc. Không mở raw/latency/mapping trước khi khóa điểm SHA.',
          'Giữ đủ 30 ca; trạng thái không phải điểm nghĩa. Đoạn raw/say là dữ liệu TTS; chưa nghe loa, ngữ điệu UNRUN.',
          'P/Q đảo độc lập từng cặp, không có ý nghĩa xuyên cặp. Chấm các ô null trong packet.json; D05 ghi cả hẹp/chặt.',
          f'Mapping commitment SHA256: `{commitment}`', '']
    for item in packet['cases']:
        md += [f"## {item['case_id']} — pair {item['pair']} — {item['profile']} / {item['mode']}", '',
               f"Câu hỏi chuẩn: {item['question']}", f"Setup: {item['setup']}",
               f"Ý chuẩn: {item['expected']}", '']
        for label in ('P', 'Q'):
            row = item[label]
            md += [f'### {label}', '', '```json', json.dumps(row, ensure_ascii=False, indent=2), '```', '']
    (blind / 'packet.md').write_text('\n'.join(md))
    write(blind / 'commitment.json', {'mapping_sha256': commitment,
        'packet_sha256': sha((blind / 'packet.json').read_bytes()), 'report_sha256': sha(report_raw),
        'release_only_after_PO_score_SHA': True})
    return analysis, packet


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--report-gz', type=Path, required=True)
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--private-map', type=Path, required=True)
    args = parser.parse_args()
    export(gzip.decompress(args.report_gz.read_bytes()), args.root, args.output, args.private_map)

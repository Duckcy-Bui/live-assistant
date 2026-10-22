"""Tóm tắt artifact soak đã lưu, không mở mạng/browser/model."""
import argparse
import csv
import json
from pathlib import Path


def trend(samples, key, age='elapsed_s'):
    values = [s[key] for s in samples if s.get(age, 0) >= 600 and isinstance(s.get(key), (int, float))]
    if not values:
        return {'state': 'UNMEASURED', 'n': 0}
    return {'state': 'MEASURED', 'n': len(values), 'first': values[0], 'last': values[-1],
            'min': min(values), 'max': max(values), 'delta': values[-1] - values[0]}


def summarize(report):
    samples = report.get('samples', [])
    latest = samples[-1] if samples else {}
    page = report.get('final_page', latest.get('page', {}))
    by_generation = {}
    for sample in samples:
        by_generation[sample['generation']] = sample.get('serverMetrics')
    if report.get('final_server_metrics') and by_generation:
        by_generation[max(by_generation)] = report['final_server_metrics']
    engines = {}
    for metrics in by_generation.values():
        for engine, count in metrics['tts']['engines'].items():
            engines[engine] = engines.get(engine, 0) + count
    done = page.get('done', [])
    return {
        'status': report['status'], 'server_revision': report['server_revision'],
        'harness_revision': report.get('harness_revision'), 'error': report.get('error'),
        'timer_elapsed_s': report.get('elapsed_s', latest.get('elapsed_s')),
        'samples': len(samples), 'injected': len([u for u in report.get('utterances', []) if not u.get('skipped')]),
        'completed_turns': len(done), 'background_done': sum(d.get('visibility') == 'hidden' for d in done),
        'welcomes': page.get('welcomes', []), 'actions': report.get('actions', []),
        'server_generations': len(report.get('server_generations', [])),
        'worker_observed_pids': sorted({s['serverMetrics']['worker']['pid'] for s in samples
            if (s.get('serverMetrics', {}).get('worker') or {}).get('pid')}),
        'resources_verdict': 'REVIEW_REQUIRED',
        'worker_unexpected_restarts': sum((m.get('worker') or {}).get('restarts', 0) for m in by_generation.values()),
        'guard_calls': sum(m['guard']['calls'] for m in by_generation.values()),
        'text_sent_notices_simulated': sum(m['tts'].get('text_sent_notices', 0) for m in by_generation.values()),
        'segments_with_audio_by_engine': engines,
        'tts_errors': sum(m['tts']['errors'] for m in by_generation.values()),
        'violations': report.get('violations', []),
        'money_rows': len(page.get('money', {}).get('dongs', [])),
        'money_audit_source': 'final_page' if report.get('final_page') else 'last_sample',
        'last_sample_elapsed_s': latest.get('elapsed_s'),
        'final_money_audit': report.get('final_money_audit', latest.get('moneyAudit')),
        'audio_summary': report.get('audio_summary'),
        'server_resources': [{'generation': g,
            'rss_mib': trend([s for s in samples if s['generation'] == g], 'server_rss_mib', 'generation_age_s'),
            'vram_mib': trend([s for s in samples if s['generation'] == g], 'vram_mib', 'generation_age_s')}
            for g in sorted(by_generation)],
        'browser_rss_mib': trend(samples, 'browser_rss_mib'),
        'paid_api_calls': report.get('paid_api_calls'), 'shop_usage_gets': report.get('shop_usage_gets'),
        'cleanup': {key: report.get(key) for key in ('port_free_after', 'gpu_after', 'firefox_profile_removed',
                                                   'cleanup_error', 'browser_cleanup_error')},
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('report', type=Path)
    ap.add_argument('--out-dir', type=Path)
    args = ap.parse_args()
    report = json.loads(args.report.read_text())
    result = summarize(report)
    if args.out_dir:
        args.out_dir.mkdir(parents=True, exist_ok=True)
        (args.out_dir / 'summary.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
        keys = ['elapsed_s', 'generation', 'generation_age_s', 'server_rss_mib', 'browser_rss_mib',
                'vram_mib', 'whisper_vram_mib', 'worker_vram_mib']
        with (args.out_dir / 'resources.csv').open('w') as file:
            writer = csv.DictWriter(file, fieldnames=keys, lineterminator='\n')
            writer.writeheader()
            writer.writerows({key: sample.get(key) for key in keys} for sample in report.get('samples', []))
    else:
        print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()

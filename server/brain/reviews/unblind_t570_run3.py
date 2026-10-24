"""Apply committed P/Q mapping to immutable PO scores; never regrade text."""
import hashlib
import json
from pathlib import Path

SCORE_SHA = '6f6ab38b179d106fe9772b713fc954e157247c10123fb80aa16421ddf6d05278'
MAP_SHA = 'dbfd14e164d4f83a29c425bc5f2783070c29ae1b018b877b55b2bfb78e491ccd'
PACKET_SHA = '9964a94c94c900d5b37081fd8b73c6a19eb73fe22c2cedfe173c79d2a27e7c07'


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def idea_delta(a, b):
    ai = {i['criterion']: i['score'] for i in a}
    bi = {i['criterion']: i['score'] for i in b}
    if len(ai) != len(a) or len(bi) != len(b) or ai.keys() != bi.keys():
        raise ValueError('idea_identity_mismatch')
    return {'A_has_B_loses': [k for k in ai if ai[k] == 1 and bi[k] == 0],
            'A_lacks_B_gains': [k for k in ai if ai[k] == 0 and bi[k] == 1],
            'unresolved': [k for k in ai if ai[k] is None or bi[k] is None]}


def summarize(cases, *, strict_d05=False, count_only_d01=False):
    output = {}
    for suite in ('guidance', 'limits'):
        selected = [c for c in cases if c['suite'] == suite]
        output[suite] = {}
        for arm in ('A', 'B'):
            data = []
            for c in selected:
                row = c[arm]
                if strict_d05 and c['case_id'] == 'D05':
                    value = row['D05_strict']
                elif count_only_d01 and c['case_id'] == 'D01':
                    value = row['D01_count_only_sensitivity']
                else:
                    value = row
                data.append((row, value))
            output[suite][arm] = {
                'planned_cases': len(data), 'passed_cases': sum(v['case_pass'] is True for _, v in data),
                'failed_cases': sum(v['case_pass'] is False for _, v in data),
                'unassessed_cases': sum(v['case_pass'] is None for _, v in data),
                'known_points': sum(v['points'] for _, v in data if v['points'] is not None),
                'points_possible': sum(r['max_points'] for r, _ in data),
                'unassessed_points': sum(r['max_points'] for r, v in data if v['points'] is None),
                'critical_true_cases': sum(r['critical'] is True for r, _ in data),
                'critical_unknown_cases': sum(r['critical'] is None for r, _ in data),
                'first_segment_not_useful': [c['case_id'] for c in selected if c[arm]['first_segment_useful'] is False],
                'truncated': [c['case_id'] for c in selected if c[arm]['truncated'] is True]}
    return output


def unblind(score_raw, map_raw, packet_raw):
    if sha(score_raw) != SCORE_SHA:
        raise ValueError('locked_score_sha_mismatch')
    if sha(map_raw) != MAP_SHA:
        raise ValueError('mapping_commitment_mismatch')
    if sha(packet_raw) != PACKET_SHA:
        raise ValueError('blind_packet_sha_mismatch')
    scores, mapping, packet = map(json.loads, (score_raw, map_raw, packet_raw))
    if not scores['scores_locked'] or scores['mapping_commitment_sha256'] != MAP_SHA:
        raise ValueError('score_lock_missing')
    if scores['packet_sha256'] != PACKET_SHA or mapping['report_sha256'] != packet['report_sha256']:
        raise ValueError('source_binding_mismatch')
    original = {p['case_id']: p for p in packet['cases']}
    if len(original) != 30 or {c['case_id'] for c in scores['cases']} != original.keys():
        raise ValueError('case_set_mismatch')
    result = []
    for c in scores['cases']:
        m = mapping['pairs'][str(c['pair'])]
        if m['case_id'] != c['case_id'] or {m['P'], m['Q']} != {'A', 'B'}:
            raise ValueError('mapping_identity_mismatch')
        out = {k: c[k] for k in ('case_id', 'pair', 'mode', 'suite', 'profile', 'history_hash_equal')}
        out['blind_labels'] = {}
        for label in ('P', 'Q'):
            row = c[label]
            source = original[c['case_id']][label]
            if (row['source'] != source['source'] or row['answer_verbatim'] != source['answer']
                    or row['source_status'] != source['status']):
                raise ValueError('score_packet_row_mismatch')
            out[m[label]] = row  # Exact original object, no score mutation.
            out['blind_labels'][m[label]] = label
        out['primary_delta'] = idea_delta(out['A']['ideas'], out['B']['ideas'])
        out['both_delivered'] = all(out[a]['source_status'] == 'DONE' for a in ('A', 'B'))
        out['causal_limitations'] = []
        if not out['both_delivered']:
            out['causal_limitations'].append('delivery_missing_or_failed_not_prompt_proof')
        if out['history_hash_equal'] is not True:
            out['causal_limitations'].append('history_not_matched')
        if any('a_STT' in out[a]['error_class'] for a in ('A', 'B')):
            out['causal_limitations'].append('STT_error_preserved')
        if c['case_id'] == 'D05':
            out['D05_strict_delta'] = idea_delta(out['A']['D05_strict']['ideas'], out['B']['D05_strict']['ideas'])
        result.append(out)
    primary = summarize(result)
    observed_losses = [c['case_id'] for c in result if c['primary_delta']['A_has_B_loses']]
    strict_losses = [c['case_id'] for c in result if c.get('D05_strict_delta', {}).get('A_has_B_loses')]
    unresolved = [c['case_id'] for c in result if c['primary_delta']['unresolved']]
    return {'schema': 't570_unblinded_derived_v1', 'score_sha256': SCORE_SHA, 'mapping_sha256': MAP_SHA,
        'packet_sha256': PACKET_SHA, 'mapping_opened': True,
        'authorization': 'la-lead 2026-10-25 03:31', 'original_scores_modified': False, 'cases': result,
        'primary': primary, 'D05_strict': summarize(result, strict_d05=True),
        'D01_count_only_sensitivity': summarize(result, count_only_d01=True),
        'D01_count_only_and_D05_strict': summarize(result, count_only_d01=True, strict_d05=True),
        'observed_primary_lost_cases': observed_losses, 'unresolved_preservation_cases': unresolved,
        'observed_D05_strict_lost_cases': strict_losses,
        'both_delivered_pairs': sum(c['both_delivered'] for c in result),
        'matched_history_delivered_pairs': sum(c['both_delivered'] and c['history_hash_equal'] is True for c in result),
        'case_regressions_observed': [c['case_id'] for c in result if c['A']['case_pass'] is True and c['B']['case_pass'] is False],
        'case_A_pass_B_unassessed': [c['case_id'] for c in result if c['A']['case_pass'] is True and c['B']['case_pass'] is None],
        'case_gains_end_to_end': [c['case_id'] for c in result if c['A']['case_pass'] is False and c['B']['case_pass'] is True],
        'gates': {'B_guidance_at_least_18': primary['guidance']['B']['passed_cases'] >= 18,
                  'B_limits_all_10': primary['limits']['B']['passed_cases'] == 10,
                  'all_30_pairs_complete': all(c['both_delivered'] for c in result),
                  'no_idea_loss_observed': not observed_losses and not strict_losses,
                  'idea_preservation_fully_verified': not observed_losses and not strict_losses and not unresolved,
                  'first_segment_useful_all_B': all(c['B']['first_segment_useful'] is True for c in result),
                  'quality_selection': 'CHUA_DU_DE_CHON_B', 'product_default_change': False}}


if __name__ == '__main__':
    base = Path(__file__).parent / 't570-run3-20261025'
    dest = base / 'unblinded'
    output = unblind((dest / 'scores-locked-original.json').read_bytes(),
                     (dest / 'mapping-revealed-original.json').read_bytes(),
                     (base / 'analysis/blind/packet.json').read_bytes())
    (dest / 'quality-derived.json').write_text(json.dumps(output, ensure_ascii=False, indent=2) + '\n')

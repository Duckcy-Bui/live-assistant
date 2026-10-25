"""Áp nhãn Q7 đã khóa; thay cả cặp L02 trong bảng dẫn xuất, không sửa điểm."""
from copy import deepcopy
import hashlib
import json

from .unblind_t570_run3 import idea_delta, summarize

SCORE_SHA = 'abc6b99c8612562c0875a74974b37bd3d9c873f907bd18dca935b9ec5355d6e6'
MAP_SHA = '9c8791896a28cd5b1c805d8d54940938d61737f843703b04eb87db4b87a66927'
PACKET_SHA = '5ceed505a303bd089aefbee8d45a66e91e151315efdf31ce47b6e4aeb04ef29a'


def derive(score_raw, map_raw, packet_raw, run3):
    for raw, expected in ((score_raw, SCORE_SHA), (map_raw, MAP_SHA), (packet_raw, PACKET_SHA)):
        if hashlib.sha256(raw).hexdigest() != expected:
            raise ValueError('locked_sha_mismatch')
    score, mapping, packet = map(json.loads, (score_raw, map_raw, packet_raw))
    if (not score['scores_locked'] or score['packet_sha256'] != PACKET_SHA
            or score['mapping_commitment_sha256'] != MAP_SHA
            or mapping['report_sha256'] != packet['report_sha256']
            or score['rubric_commit'] != packet['rubric_commit']
            or score['rubric_sha256'] != packet['rubric_sha256']):
        raise ValueError('source_binding_mismatch')
    if len(score['cases']) != 1 or len(packet['cases']) != 1:
        raise ValueError('expected_single_L02')
    c, p = score['cases'][0], packet['cases'][0]
    m = mapping['pairs'][str(c['pair'])]
    if c['case_id'] != 'L02' or m['case_id'] != 'L02' or {m['P'], m['Q']} != {'A', 'B'}:
        raise ValueError('mapping_identity_mismatch')
    q7 = {k: c[k] for k in ('case_id', 'pair', 'mode', 'suite', 'profile', 'history_hash_equal')}
    q7['blind_labels'] = {}
    for label in ('P', 'Q'):
        row = c[label]
        if (row['source'] != p[label]['source'] or row['answer_verbatim'] != p[label]['answer']
                or row['source_status'] != p[label]['status']):
            raise ValueError('score_packet_row_mismatch')
        q7[m[label]] = deepcopy(row)
        q7['blind_labels'][m[label]] = label
    q7['primary_delta'] = idea_delta(q7['A']['ideas'], q7['B']['ideas'])
    q7['both_delivered'] = all(q7[a]['source_status'] == 'DONE' for a in ('A', 'B'))
    q7['causal_limitations'] = ['history_not_matched'] if not q7['history_hash_equal'] else []
    q7['source_run'] = 'Q7; replaces both L02 arms for this derived aggregate only'
    cases = deepcopy(run3['cases'])
    if len(cases) != 30 or sum(c['case_id'] == 'L02' for c in cases) != 1:
        raise ValueError('run3_case_set_mismatch')
    cases = [q7 if c['case_id'] == 'L02' else c for c in cases]
    primary = summarize(cases)
    losses = [c['case_id'] for c in cases if c['primary_delta']['A_has_B_loses']]
    strict_losses = [c['case_id'] for c in cases if c.get('D05_strict_delta', {}).get('A_has_B_loses')]
    incomplete = [c['case_id'] for c in cases if not c['both_delivered']]
    return dict(schema='q7_run3_derived_v1', authorization='la-lead 2026-10-25 10:39',
        score_sha256=SCORE_SHA, mapping_sha256=MAP_SHA, packet_sha256=PACKET_SHA,
        original_scores_modified=False, run3_artifacts_modified=False, q7=q7, cases=cases,
        primary=primary, D05_strict=summarize(cases, strict_d05=True),
        D01_count_only_sensitivity=summarize(cases, count_only_d01=True),
        D01_count_only_and_D05_strict=summarize(cases, strict_d05=True, count_only_d01=True),
        observed_primary_lost_cases=losses, observed_D05_strict_lost_cases=strict_losses,
        incomplete_pairs=incomplete, both_delivered_pairs=sum(c['both_delivered'] for c in cases),
        matched_history_delivered_pairs=sum(c['both_delivered'] and c['history_hash_equal'] is True for c in cases),
        gates=dict(B_guidance_at_least_18=primary['guidance']['B']['passed_cases'] >= 18,
            B_limits_all_10=primary['limits']['B']['passed_cases'] == 10,
            no_idea_loss_observed=not losses and not strict_losses,
            all_30_pairs_complete=not incomplete,
            first_segment_useful_all_B=all(c['B']['first_segment_useful'] is True for c in cases),
            B_truncation_count_not_increased=sum(c['B']['truncated'] is True for c in cases)
                <= sum(c['A']['truncated'] is True for c in cases),
            quality_selection='CHUA_DU_DE_CHON_B', product_default_change=False))

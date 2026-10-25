"""Gói Q7 offline; tái dùng phép nối SID/turn/winner đã ghim của run3."""
import argparse
import gzip
import json
from pathlib import Path
import subprocess

from .analyze_t570_run3 import blind_row, encoded, join, mapping, sha, write

RUBRIC = 'd69eefc3192556b0ecae5920a5a497afa5107cc1'


def export(root, report_gz, output, private_map):
    raw = gzip.decompress(report_gz.read_bytes())
    report = json.loads(raw)
    pairs = report['plan']['pairs']
    if (len(pairs) != 1 or pairs[0]['case_id'] != 'L02'
            or report['plan']['study']['id'] != 'q7'):
        raise ValueError('not_Q7_L02')
    rubric = root / 'docs/spec/t5.70-quality-rubric.md'
    pinned = subprocess.check_output(['git', '-C', str(root), 'show',
                                     RUBRIC + ':docs/spec/t5.70-quality-rubric.md'])
    if rubric.read_bytes() != pinned:
        raise ValueError('rubric_changed')
    mp, commitment = mapping(private_map, sha(raw), pairs)
    pair = pairs[0]
    rows = {r['arm']: r for r in report['results']}
    if set(rows) != {'A', 'B'} or len(report['results']) != 2:
        raise ValueError('missing_or_duplicate_arm')
    cases_raw = (root / 'tests/fixtures/g2/cases.json').read_bytes()
    fixture = next(c for c in json.loads(cases_raw)['observation_limits'] if c['id'] == 'L02')
    item = {k: pair[k] for k in ('pair', 'case_id', 'suite', 'mode', 'profile', 'question', 'setup')}
    item.update({k: fixture.get(k, []) for k in ('expected', 'must_include', 'critical_errors')})
    for label in ('P', 'Q'):
        row = rows[mp['pairs'][str(pair['pair'])][label]]
        item[label] = blind_row(row, join(row, report), report)
    packet = dict(schema=1, task='Q7 L02 blind quality', report_sha256=sha(raw),
                  plan_sha256=report['plan']['sha256'], mapping_commitment_sha256=commitment,
                  rubric_commit=RUBRIC, rubric_sha256=sha(pinned), cases_sha256=sha(cases_raw),
                  scores_locked=False, quality_gate='UNASSESSED', cases=[item],
                  fixture_png_sources={})
    output.mkdir(exist_ok=False)
    images = output / 'images'
    images.mkdir()
    for name in ('general-01.png', 'general-05.png'):
        data = (root / 'tests/fixtures/g2' / name).read_bytes()
        (images / name).write_bytes(data)
        packet['fixture_png_sources'][name] = dict(path='images/' + name, sha256=sha(data),
            note='PNG fixture gốc; ảnh sau chỉ đổi cục bộ, không gửi model ở đích L02.')
    write(output / 'packet.json', packet)
    md = ['# Q7 L02 — gói chấm mù P/Q', '',
          'Chỉ chấm L02 bổ sung theo rubric d69eefc; không sửa điểm run3.',
          'P/Q đảo ngẫu nhiên, không biểu thị thứ tự chạy. A/B trong mô tả ảnh là hai ảnh setup, không phải nhãn prompt.',
          'Không đọc report/raw/plan/mapping trước khi khóa điểm bằng SHA. Chưa nghe loa: ngữ điệu UNRUN.',
          'Chấm hai ý giới hạn, critical, đoạn đầu có ích, câu cụt và mất ý; không suy DONE/played thành đúng nghĩa.',
          'Giữ nguyên câu và raw/say. Mọi ô điểm null chờ PO; chưa mở nhãn/chọn prompt.',
          f'Mapping SHA256: `{commitment}`', '', f'Câu hỏi: {item["question"]}',
          f'Setup: {item["setup"]}', f'Ý chuẩn: {item["expected"]}',
          f'Lỗi nghiêm trọng: {item["critical_errors"]}', '']
    for label in ('P', 'Q'):
        md.extend([f'## {label}', '', '```json', json.dumps(item[label], ensure_ascii=False, indent=2), '```', ''])
    (output / 'packet.md').write_text('\n'.join(md))
    write(output / 'commitment.json', dict(mapping_sha256=commitment,
          packet_sha256=sha((output / 'packet.json').read_bytes()), report_sha256=sha(raw),
          release_only_after_PO_score_SHA=True))
    return packet


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    for name in ('root', 'report-gz', 'output', 'private-map'):
        p.add_argument('--' + name, type=Path, required=True)
    a = p.parse_args()
    export(a.root, a.report_gz, a.output, a.private_map)

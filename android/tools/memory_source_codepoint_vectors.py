"""Hồi quy E05: bổ sung riêng, không sửa artifact v1/v2 đã bàn giao."""
import argparse
import hashlib
import json
import unicodedata as U
import memory_source_vectors_v2 as V2

MARKS = [(0x101FD, 'Mn'), (0x1D165, 'Mc'), (0x20DD, 'Me')]
TEMPLATES = [
    ('credential', 'ma{}t khau la VN_FIXTURE_ONLY', 'CREDENTIAL'),
    ('otp', 'ma xac th{}uc: 246810', 'OTP'),
    ('identity', 'CC{}CD: 000000000001', 'IDENTITY'),
    ('bank', 'so tai kh{}oan: 000000000001', 'BANK_ACCOUNT'),
    ('phone', 'dien tho{}ai: 0900000000', 'PHONE'),
]


def artifact():
    rows = []
    for cp, category in MARKS:
        assert U.category(chr(cp)) == category
        for name, template, reason in TEMPLATES:
            value = template.format(chr(cp))
            row = V2.row(f'{category}_{name}', value, reason)
            row.update(codepoint=cp, category=category, parts=value.split(' '),
                       messages_expected=V2.reference('\n'.join(value.split(' '))))
            rows.append(row)
        rows.append(V2.row(f'{category}_safe', f'Chữ an toàn {chr(cp)} 😀.'))
    paths = ['android/tools/memory_source_codepoint_vectors.py',
             'android/tools/memory_source_vectors_v2.py',
             'android/app/src/test/resources/brain/memory-source-v1.json',
             'android/app/src/test/resources/brain/memory-source-v2.json']
    return dict(schema=1, fixture_only=True, unicode_version=U.unidata_version,
                marks=MARKS, cases=rows,
                source_sha256={p: hashlib.sha256((V2.ROOT/p).read_bytes()).hexdigest() for p in paths})


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('--check', action='store_true'); args = p.parse_args()
    target = V2.ROOT/'android/app/src/test/resources/brain/memory-source-codepoints.json'
    data = (json.dumps(artifact(), ensure_ascii=False, indent=2, sort_keys=True)+'\n').encode()
    if args.check:
        assert target.read_bytes() == data, 'VECTOR_MISMATCH'
    else:
        target.write_bytes(data)
    print('ORACLE_MATCH 18 sources + 15 messages; Mn/Mc supplementary, Me BMP')

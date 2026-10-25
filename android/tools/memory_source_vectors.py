"""M2 oracle fixture: PC safe_text thật + lớp che/chặn Android mở rộng; không I/O mạng/key."""
import argparse
import ast
import hashlib
import inspect
import json
from pathlib import Path
import re
import sys
import unicodedata

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from server.brain.memory_schema import safe_text, MemoryError

MASK = '[ĐÃ CHE]'
POLICY = 'summary-source-v1'
# Lấy nguyên mẫu từ safe_text thay vì tạo một bản PC giả trong oracle.
PC_PATTERNS = next(ast.literal_eval(n.value) for n in ast.walk(ast.parse(inspect.getsource(safe_text)))
                   if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'patterns' for t in n.targets))
EXTRA = {
    'CREDENTIAL': [
        r'(?:api[_ -]?key|password|passwd|secret|authorization|mật\s*khẩu|khóa\s*api|khoá\s*api|(?:access|refresh|auth|id)[_ -]?token|token|client[_ -]?secret|session[_ -]?(?:key|token|id))\s*(?:[:=]|\blà\b|\bis\b)\s*[^\s\n][^\n]*',
        r'\bbearer\s+[^\s\n][^\n]*', r'\b(?:set-cookie|cookie)\s*:\s*[^\s\n][^\n]*',
        r'\beyJ[A-Za-z0-9_-]{5,}\.[A-Za-z0-9_-]{4,}\.[A-Za-z0-9_-]{4,}'],
    'OTP': [r'(?:\botp\b|\bpin\b|mã\s*(?:otp|pin|xác\s*thực|xác\s*minh|dùng\s*một\s*lần|bảo\s*mật))\s*(?::|=|\blà\b|\bis\b)?\s*[0-9](?:[ -]?[0-9]){3,7}(?![ -]?[0-9])'],
    'CARD': [r'(?:số\s*thẻ|card\s*(?:number|no)|\bpan)\s*(?::|=|\blà\b|\bis\b)?\s*[0-9][^\n]*'],
    'EMAIL': [r'''[^\s@<>()\[\]{}"';:,\\/]{1,64}@[^\s@<>()\[\]{}"';:,\\/]{1,255}''']}


def pc_gate(value):
    try:
        return {'allowed': True, 'normalized': safe_text(value), 'reason': None}
    except MemoryError as exc:
        return {'allowed': False, 'normalized': None, 'reason': str(exc)}


def reference(value):
    def result(text, reasons):
        return {'redacted': text, 'reasons': sorted(reasons), 'can_send': not reasons,
                'sendable': text if not reasons else None}
    if not isinstance(value, str):
        return result(MASK, {'INVALID_TEXT'})
    if len(value) > 12000:
        return result(MASK, {'TOO_LONG'})
    if any((ord(c) < 32 and c not in '\n\t') or 0xD800 <= ord(c) <= 0xDFFF for c in value):
        return result(MASK, {'INVALID_TEXT'})
    text = unicodedata.normalize('NFC', value).strip()
    reasons, spans = set(), []
    for p in PC_PATTERNS:
        for m in re.finditer(p, text):
            reasons.add('PC_UNSAFE'); spans.append(m.span())
    for reason, patterns in EXTRA.items():
        for p in patterns:
            for m in re.finditer(p, text, re.I | re.M):
                reasons.add(reason); spans.append(m.span())
    # Oracle Luhn độc lập: regex tách toàn dãy, tính tổng từ trái theo parity.
    for m in re.finditer(r'[0-9](?:[ -]?[0-9])*', text):
        digits = [int(c) for c in m[0] if c.isdigit()]
        if 13 <= len(digits) <= 19:
            nums = [n * 2 if i % 2 == len(digits) % 2 else n for i, n in enumerate(digits)]
            if sum(n - 9 if n > 9 else n for n in nums) % 10 == 0:
                reasons.add('CARD'); spans.append(m.span())
    if {'PC_UNSAFE', 'CREDENTIAL'} & reasons:
        return result(MASK, reasons)
    if not spans:
        return result(text, reasons)
    merged = []
    for a, b in sorted(spans):
        if merged and a <= merged[-1][1]: merged[-1][1] = max(b, merged[-1][1])
        else: merged.append([a, b])
    out, cursor = [], 0
    for a, b in merged:
        out += [text[cursor:a], MASK]; cursor = b
    out.append(text[cursor:])
    return result(''.join(out), reasons)


def cases():
    # Tất cả chuỗi nhạy cảm dưới đây do fixture tạo, không lấy từ tài khoản/người dùng.
    rows = [
        ('safe_vietnamese', 'Tôi đã sửa lỗi, tiếp theo viết kiểm thử.'),
        ('safe_empty', ''), ('safe_spaces', ' \t\n'),
        ('safe_nfd', unicodedata.normalize('NFD', '  Đã sửa lỗi tiếng Việt.  ')),
        ('safe_emoji', '🌱 Đã trồng cây'), ('safe_nbsp', '\u0085\u00a0Chung\u00a0'),
        ('safe_discussion', 'Không ghi mật khẩu. Đổi API key trong cài đặt.'),
        ('safe_tokens', 'Trần đầu ra 240 token, cửa sổ OTP hết hạn sau 30 giây.'),
        ('safe_order', 'Mã đơn 123456, ngày 25/10/2026.'),
        ('safe_decimal', 'Giá 1.234,56 đồng; phiên 127.0.0.1:8770.'),
        ('safe_short_number', '123456789012'),
        ('safe_bad_luhn', '4111111111111112'),
        ('safe_long_number', '41111111111111111111'),
        ('safe_otp_too_long', 'OTP 123456789'),
        ('safe_otp_short', 'OTP 123'),
        ('safe_at', 'Dấu @ riêng; tên file @.'),
        ('email_broad', 'Địa chỉ fixture@.'),
        ('boundary_combining', '\u0301sk-abcdefgh12345678'),
        ('boundary_connector', '\u203fsk-abcdefgh12345678'),
        ('boundary_joiner', '\u200dsk-abcdefgh12345678'),
        ('boundary_number', 'Ⅻsk-abcdefgh12345678'),
        ('key_sk', 'Khóa thử sk-abcdefgh12345678'), ('key_google', 'AIzaabcdefgh1234'),
        ('key_github', 'ghp_abcdefgh1234'), ('key_pat', 'github_pat_abcdefgh1234'),
        ('password_vi', 'Mật khẩu là hư-cấu-123'), ('password_nfd', unicodedata.normalize('NFD', 'MẬT KHẨU: giả-lập')),
        ('password_quotes', 'password="hai từ giả lập"'),
        ('password_multiline', 'password: "dòng một\ndòng hai"'),
        ('password_tabs', 'mật\tkhẩu\n=\ngiả-lập'),
        ('key_vi_old', 'khoá api = fixture-value'), ('key_vi_new', 'khóa API: fixture-value'),
        ('key_en', 'api_key is fixture-value'), ('secret', 'secret: fixture'),
        ('bearer', 'Authorization: Bearer fixture-token'), ('bearer_case', 'bEaReR fixture-token'),
        ('token', 'token=fixture-value'), ('refresh', 'refresh_token: fixture-value'),
        ('session', 'session_id=fixture-session'), ('cookie', 'Cookie: id=fixture'),
        ('jwt', 'eyJmaXh0dXJl.eyJ0ZXN0.signature'),
        ('otp', 'OTP: 123456'), ('otp_vi', 'Mã xác thực là 123 456'),
        ('otp_pin', 'PIN = 1234'), ('otp_hyphen', 'mã dùng một lần: 12-34-56'),
        ('email', 'Liên hệ fixture@example.invalid để thử.'),
        ('email_internal', 'Người nhận fixture@localhost'),
        ('email_vi', 'Thư tới thử@ví-dụ.invalid'),
        ('card', '4111111111111111'), ('card_spaces', 'Thẻ 4111 1111 1111 1111 thử'),
        ('card_hyphens', '4111-1111-1111-1111'), ('card_label_invalid', 'Số thẻ: 4111111111111112'),
        ('card_short_labeled', 'card number 1234'),
        ('pem', '-----BEGIN PRIVATE KEY-----\nfixture-only\n-----END PRIVATE KEY-----'),
        ('data_image', 'data:image/png;base64,fixture'), ('data_audio', 'data:audio/wav;fixture'),
        ('blob', 'a' * 48), ('transcript', 'Trợ lý: xin chào'), ('html', 'Nội dung <b>thử</b>'),
        ('fence', '```python\npass\n```'),
        ('mixed', 'Email fixture@example.invalid; OTP 123456; thẻ 4111111111111111.'),
        ('invalid_null', None), ('invalid_cr', 'a\rb'), ('invalid_nul', 'a\x00b'),
        ('long_digits_pc_blob', '1234567890' * 10),
    ]
    result = []
    for name, value in rows:
        expected = reference(value)
        pc = pc_gate(value)
        assert pc['allowed'] or not expected['can_send'], name
        result.append({'name': name, 'input': value, 'pc': pc, 'expected': expected})
    return result


def artifact():
    paths = ['server/brain/memory_schema.py', 'server/brain/memory.py',
             'server/brain/memory_policy.py', 'android/tools/memory_source_vectors.py']
    return {'schema': 1, 'policy': POLICY, 'fixture_only': True,
            'oracle_sha256': {p: hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in paths},
            'cases': cases()}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--check', action='store_true'); args = ap.parse_args()
    target = ROOT/'android/app/src/test/resources/brain/memory-source-v1.json'
    data = (json.dumps(artifact(), ensure_ascii=False, sort_keys=True, indent=2)+'\n').encode()
    if args.check:
        if target.read_bytes() != data: raise SystemExit('VECTOR_MISMATCH')
    else: target.write_bytes(data)
    print(f'ORACLE_MATCH {len(cases())} fixtures')


if __name__ == '__main__': main()

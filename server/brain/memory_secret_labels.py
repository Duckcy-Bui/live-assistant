"""Nhãn bí mật E01–E04: bản dò riêng, không sửa/echo nội dung được kiểm."""
import re
import unicodedata as U

ZERO_WIDTH = '\u200b\u200c\u200d\ufeff'
GAP = r'\n*'  # Chỉ bên trong từ thuộc nhãn; không nối mọi dòng nguồn.


def word(value):
    return GAP.join(value)


OWN = r'(?:\s+(?:cua\s+(?:toi|minh|ban|em)|dang\s*nhap|ngan\s*hang)){0,2}'
SEPARATOR = r'\s*(?::|=|\bla\b|\bis\b)\s*'
LABELS = {
    'CREDENTIAL': r'\b(?:' + word('mat') + r'\s*' + word('khau') + '|' + word('khoa') + r'\s*' + word('api') + r')\b' + OWN + SEPARATOR + r'\S',
    'IDENTITY': r'\b(?:' + word('cccd') + '|' + word('cmnd') + r'|(?:so\s*)?' + word('can') + r'\s*' + word('cuoc') + r'(?:\s*cong\s*dan)?)\b' + OWN + r'\s*(?::|=|\bla\b|\bis\b)?\s*[0-9]',
}


def detection_view(text):
    # Tập bỏ hữu hạn, không NFKC toàn nguồn, không giải mã escape tùy ý.
    text = re.sub(r'\\u(?:200[bcd]|feff)', '', text, flags=re.I)
    text = text.replace(r'\n', '\n')
    chars = []
    for c in U.normalize('NFD', text):
        if U.category(c).startswith('M') or c in ZERO_WIDTH:
            continue
        if '\uff10' <= c <= '\uff19':
            c = chr(ord(c) - 0xFF10 + ord('0'))
        chars.append({'đ': 'd', 'Đ': 'D'}.get(c, c))
    return ''.join(chars).lower()


def secret_labels(text):
    view = detection_view(text)
    return {name for name, pattern in LABELS.items() if re.search(pattern, view)}

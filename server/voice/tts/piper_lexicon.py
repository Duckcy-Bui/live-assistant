"""T4.27: từ điển phiên âm từ kỹ thuật tiếng Anh cho Piper vi_VN.

espeak-ng (bộ chuyển chữ sang âm của Piper) đọc từ tiếng Anh theo kiểu tiếng Việt, nên Whisper nghe lại sai
python, git, NestWidget, Google Docs… (docs/spike/voice.md mục 11). Bảng này viết lại các từ đó bằng chính tả
tiếng Việt gần với cách người Việt hay đọc, CHỈ trước khi đưa cho Piper. Chữ hiển thị và chữ gửi engine khác không đổi.

Nguồn: initial_prompt của 4 hồ sơ (profiles/manifest.toml) và các từ hay gặp trong bộ test/fixture.
"""
from __future__ import annotations

import re

LEXICON: dict[str, str] = {
    # nhiều từ: để trước (khớp cụm dài trước)
    'pull request': 'pun ri quét', 'Google Docs': 'gu gồ đóc', 'Brand Context': 'bren con tếch',
    'AI Generation': 'ây ai gien nơ rây sần', 'Clip versions': 'clíp vơ sần', 'Video workflow': 'vi đi ô uốc phlô',
    'Live Assistant': 'lai ờ xít tần', 'VS Code': 'vi ét cốt', 'npm install': 'en pi em in xtôn',
    'memory limit': 'me mo ri li mít', 'node_modules': 'nốt mô điu', 'node modules': 'nốt mô điu',
    # code
    'README': 'rít mi', 'npm': 'en pi em', 'install': 'in xtôn', 'Python': 'pai thon', 'JavaScript': 'gia va xờ críp',
    'TypeScript': 'tai xờ críp', 'terminal': 'tơ mi nồ', 'traceback': 'trêt bách', 'GitHub': 'ghít hắp', 'Git': 'ghít',
    'commit': 'com mít', 'branch': 'bren', 'push': 'pút', 'pytest': 'pai tét', 'WebSocket': 'oép xóc kít',
    'FastAPI': 'phát a pi ai', 'API': 'a pi ai', 'token': 'tô kần', 'localhost': 'lô cồ hốt', 'Docker': 'đóc cơ',
    'container': 'con tê nơ', 'crash': 'cờ rát', 'JSON': 'giây sơn', 'parse': 'pát', 'response': 'ri xpon',
    'handleSubmit': 'hen đồ sấp mít', 'config': 'con phích', 'PATH': 'pát', 'file': 'phai', 'build': 'biu',
    # NestWidget
    'NestWidget': 'nét uýt dịt', 'widget': 'uýt dịt', 'Canvas': 'ken vợt', 'Outfy': 'ao phi', 'Shot': 'sót',
    'Brief': 'brip', 'Shopify': 'sóp pi phai', 'Instagram': 'in xờ ta gram', 'shoppable': 'sóp pơ bồ',
    'UGC': 'diu gi xi', 'Merge': 'mơ giơ', 'Enhance': 'en hen', 'Assistant': 'ờ xít tần', 'preview': 'pri viu',
    'checkpoint': 'chéc poi', 'manifest': 'me ni phét', 'runtime': 'ran tai', 'handoff': 'hen óp',
    'Import': 'im pọt', 'Reject': 'ri dếch', 'Regenerate': 'ri gien nơ rết', 'model': 'mô đồ',   # T4.35
    # tài liệu
    'Markdown': 'mác đao', 'Word': 'uốt', 'PDF': 'pi đi ép', 'DOCX': 'đóc ích', 'slide': 'xờ lai', 'heading': 'he đinh',
    'checklist': 'chéc lít',
    # chung
    'Firefox': 'phai phốc', 'micro': 'mi crô', 'Bluetooth': 'blu tút',
}

_RE: re.Pattern
_LOWER: dict[str, str]


def set_lexicon(lex: dict[str, str]) -> None:
    """Đổi bảng (dùng khi đo các biến thể). Khớp cụm dài trước."""
    global _RE, _LOWER
    order = sorted(lex, key=len, reverse=True)
    _RE = re.compile(r'(?<![\w])(' + '|'.join(re.escape(k) for k in order) + r')(?![\w])', re.IGNORECASE)
    _LOWER = {k.lower(): v for k, v in lex.items()}


set_lexicon(LEXICON)


def apply(text: str) -> str:
    """Thay các từ trong bảng (không phân biệt hoa thường, đúng ranh giới từ)."""
    return _RE.sub(lambda m: _LOWER[m.group(0).lower()], text)

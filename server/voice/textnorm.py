"""Chuẩn hoá chữ trước khi đọc và cắt câu theo dòng chảy (docs/contracts/voice.md mục 3.4).

Trước khi thiết kế được duyệt, API có thể đổi.
"""
from __future__ import annotations

import re

CODE_BLOCK_SPOKEN = 'đoạn code trên màn hình'

_CODE_BLOCK = re.compile(r'```.*?(```|$)', re.S)
_INLINE_CODE = re.compile(r'`([^`]*)`')
_LINK = re.compile(r'\[([^\]]+)\]\((?:[^)]*)\)')
_URL = re.compile(r'\bhttps?://(?:www\.)?([^/\s)]+)[^\s)]*')
_LINE_MARK = re.compile(r'^\s*(?:#{1,6}\s+|>\s*|[-*+]\s+|\d+[.)]\s+)', re.M)
_EMPH = re.compile(r'(\*\*|__|\*|~~)')
_SNAKE = re.compile(r'(?<=[A-Za-z0-9])_(?=[A-Za-z0-9])')


def for_tts(text: str) -> str:
    """Bỏ ký hiệu markdown, thay khối code, URL chỉ đọc tên miền, `_` trong định danh thành khoảng trắng."""
    t = _CODE_BLOCK.sub(f' {CODE_BLOCK_SPOKEN}. ', text)
    t = _LINK.sub(r'\1', t)
    t = _URL.sub(r'\1', t)
    t = _INLINE_CODE.sub(r'\1', t)
    t = _LINE_MARK.sub('', t)
    t = _EMPH.sub('', t)
    t = _SNAKE.sub(' ', t)
    t = re.sub(r'\s+', ' ', t).strip()
    return t if re.search(r'\w', t) else ''


CAP_COMMA_MIN = 15   # khi phải cắt câu đầu cho ngắn: dấu phẩy chỉ dùng nếu phần trước đủ dài (không cắt "Ừ,")
_END = '.!?…;'
_CLOSERS = '"\')]}”’»'


class SentenceSplitter:
    """Nhận chữ theo dòng chảy, trả các câu đã trọn để đọc ngay.

    - Cắt sau . ! ? … ; khi theo sau là khoảng trắng (nên không cắt "3.5", "config.toml", "v1.2"), và ở xuống dòng.
    - Câu đầu tiên còn được cắt sớm ở dấu phẩy đầu tiên nếu phần trước đã ≥ first_clause_min_chars ký tự.
    - Câu dài quá max_chars thì cắt ở dấu phẩy (hoặc khoảng trắng) gần nhất phía trước.
    - L-29 (b): câu đầu tiên không dài quá first_max_chars: cắt ở dấu phẩy cuối cùng trong giới hạn (phần trước
      ≥ CAP_COMMA_MIN ký tự), nếu không có thì ở ranh giới từ. Shop tổng hợp cả câu rồi mới trả byte đầu.
    """

    def __init__(self, first_clause_min_chars: int = 25, max_chars: int = 200, first_max_chars: int | None = None):
        self.first_min = first_clause_min_chars
        self.max_chars = max_chars
        self.first_max = first_max_chars
        self.buf = ''
        self.emitted = 0

    def feed(self, delta: str) -> list[str]:
        self.buf += delta
        out = []
        while (cut := self._find_cut()) is not None:
            out += self._take(cut)
        return out

    def flush(self) -> list[str]:
        rest, self.buf = self.buf, ''
        return self._clean(rest)

    def _find_cut(self) -> int | None:
        cut = self._natural_cut()
        lim = self.first_max
        if self.emitted == 0 and lim and (cut is None and len(self.buf) > lim or cut is not None and cut > lim):
            return self._cut_within(lim)
        return cut

    def _cut_within(self, lim: int) -> int:
        head = self.buf[:lim + 1]
        k = head.rfind(', ')
        if k >= 0 and len(head[:k].strip()) >= CAP_COMMA_MIN:
            return k + 1
        k = head.rfind(' ')
        return k if k > 0 else lim

    def _natural_cut(self) -> int | None:
        b = self.buf
        for i, ch in enumerate(b):
            if ch == '\n':
                return i + 1
            if ch in _END:
                j = i + 1
                while j < len(b) and (b[j] in _END or b[j] in _CLOSERS):
                    j += 1
                if j < len(b) and b[j].isspace():
                    return j
                if j >= len(b):
                    return None  # chưa biết ký tự sau: chờ thêm
        if self.emitted == 0:
            m = re.search(r',\s', b)
            if m and len(b[:m.start()].strip()) >= self.first_min:
                return m.end()
        if len(b) > self.max_chars:
            head = b[:self.max_chars]
            k = head.rfind(', ')
            k = k + 1 if k > 0 else head.rfind(' ')
            return k if k > 0 else self.max_chars
        return None

    def _take(self, cut: int) -> list[str]:
        piece, self.buf = self.buf[:cut], self.buf[cut:]
        return self._clean(piece)

    def _clean(self, piece: str) -> list[str]:
        s = piece.strip()
        if not re.search(r'\w', s):
            return []
        self.emitted += 1
        return [s]

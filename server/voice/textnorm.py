"""Chuẩn hoá chữ trước khi đọc và cắt câu theo dòng chảy (docs/contracts/voice.md mục 3.4).

Trước khi thiết kế được duyệt, API có thể đổi.
"""
from __future__ import annotations

import re

CODE_BLOCK_SPOKEN = 'đoạn code trên màn hình'

_CODE_BLOCK = re.compile(r'```.*?(```|$)', re.S)
_INLINE_CODE = re.compile(r'`([^`]*)`')
_LINK = re.compile(r'\[([^\]]+)\]\((?:[^)]*)\)')
_URL = re.compile(r'\bhttps?://(?:www\.)?([^/\s)"“”\'<>`]+)[^\s)"“”\'<>`]*')
_LINE_MARK = re.compile(r'^\s*(?:#{1,6}\s+|>\s*|[-*+]\s+|\d+[.)]\s+)', re.M)
_EMPH = re.compile(r'(\*\*|__|\*|~~)')
_SNAKE = re.compile(r'(?<=[A-Za-z0-9])_(?=[A-Za-z0-9])')


# ---------- T4.59: đọc số, địa chỉ, tên tệp, ký hiệu thành chữ (câu trả lời thật của lần A) ----------

_DIGITS = ('không', 'một', 'hai', 'ba', 'bốn', 'năm', 'sáu', 'bảy', 'tám', 'chín')
_SCALES = ('', 'nghìn', 'triệu', 'tỷ')


def _read_3(n: int, full: bool) -> str:
    """0..999. full=True: nhóm không đứng đầu, đọc đủ 'không trăm', 'linh' (1005 -> một nghìn không trăm linh năm)."""
    h, t, u = n // 100, n // 10 % 10, n % 10
    out = []
    if h or full:
        out += [_DIGITS[h], 'trăm']
    if t == 0:
        if u and (h or full):
            out.append('linh')
        if u or not out:
            out.append(_DIGITS[u])
    elif t == 1:
        out.append('mười')
        if u:
            out.append('lăm' if u == 5 else _DIGITS[u])
    else:
        out += [_DIGITS[t], 'mươi']
        if u:
            out.append({1: 'mốt', 4: 'tư', 5: 'lăm'}.get(u, _DIGITS[u]))
    return ' '.join(out)


def read_int(n: int) -> str:
    """Số nguyên không âm thành chữ (giọng Bắc): 120000 -> một trăm hai mươi nghìn. Quá 999 tỷ thì đọc từng chữ số."""
    if n == 0:
        return 'không'
    if n >= 10 ** 12:
        return read_digits(str(n))
    groups = []
    while n:
        groups.append(n % 1000)
        n //= 1000
    out = []
    for i in range(len(groups) - 1, -1, -1):
        g = groups[i]
        if g == 0:
            continue
        out.append(_read_3(g, full=bool(out)))
        if _SCALES[i]:
            out.append(_SCALES[i])
    return ' '.join(out)


def read_digits(s: str) -> str:
    return ' '.join(_DIGITS[int(c)] for c in s if c.isdigit())


def _read_number(tok: str) -> str:
    """'120.000' (nhóm 3 sau dấu chấm) = 120000; '1,6' = một phẩy sáu; '3.5' = ba chấm năm; số 0 đứng đầu: từng chữ số."""
    if re.fullmatch(r'\d{1,3}(?:\.\d{3})+', tok):
        return read_int(int(tok.replace('.', '')))
    m = re.fullmatch(r'(\d+)([.,])(\d+)', tok)
    if m:
        frac = m.group(3)
        frac_s = read_int(int(frac)) if not frac.startswith('0') or frac == '0' else read_digits(frac)
        return f'{_read_number(m.group(1))} {"phẩy" if m.group(2) == "," else "chấm"} {frac_s}'
    if re.fullmatch(r'\d+', tok):
        return read_digits(tok) if len(tok) > 1 and tok.startswith('0') else read_int(int(tok))
    return tok


_NUM = r'\d+(?:[.,]\d+)*'
_EXT = {'py': 'pai', 'toml': 'tôm', 'json': 'giây sơn', 'md': 'em đi', 'txt': 'tếch', 'js': 'giây ét',
        'ts': 'ti ét', 'yaml': 'giam mồ', 'yml': 'giam mồ', 'sh': 'ét hát', 'log': 'lốc', 'csv': 'xi ét vi',
        'html': 'hát ti em eo', 'css': 'xi ét ét', 'sql': 'ét kiu eo', 'jsonl': 'giây sơn eo', 'ini': 'i en ai',
        'cfg': 'xi ép gi', 'env': 'en vi', 'wav': 'qua', 'mp3': 'em pi ba', 'png': 'pi en gi', 'jpg': 'giây pi gi',
        'pdf': 'pi đi ép', 'zip': 'díp', 'com': 'com', 'vn': 'vi en', 'org': 'o gờ', 'io': 'ai ô', 'dev': 'đép'}
_UNITS = {'ms': 'mi li giây', 's': 'giây', 'GB': 'ghi ga bai', 'MB': 'mê ga bai', 'KB': 'ki lô bai',
          'GiB': 'ghi bi bai', 'MiB': 'mê bi bai', 'KiB': 'ki bi bai', 'kHz': 'ki lô héc', 'Hz': 'héc',
          'km': 'ki lô mét', 'cm': 'xen ti mét', 'mm': 'mi li mét', 'kg': 'ki lô gam', 'px': 'pích xeo',
          'USD': 'đô la', 'đ': 'đồng', 'VND': 'đồng', 'VNĐ': 'đồng', 'vnđ': 'đồng', 'vnd': 'đồng'}
_SYMBOLS = {'≤': ' không quá ', '≥': ' ít nhất ', '≈': ' khoảng ', '→': ', rồi ', '&': ' và ', '`': ' '}
_KEYS = {'ctrl': 'Control', 'cmd': 'Command', 'alt': 'Alt', 'shift': 'Shift', 'super': 'Super', 'win': 'Windows',
         'enter': 'Enter', 'esc': 'Escape', 'tab': 'Tab'}
_SHORTCUT = re.compile(r'(?i)\b(ctrl|cmd|alt|shift|super|win)((?:\s*\+\s*\w+)+)')
_QUOTES = re.compile(r'["“”„«»]|(?<![\w])[\'‘’]|[\'‘’](?![\w])')
_HOSTPORT = re.compile(r'\b((?:\d{1,3}\.){3}\d{1,3}|localhost|[a-z][\w-]*(?:\.[a-z][\w-]*)+):(\d{2,5})\b')
_IP = re.compile(r'(?<![\w.])((?:\d{1,3}\.){3}\d{1,3})(?![\w.]|\.\d)')
_PATH = re.compile(r'(?<![\w/])((?:~|\.{1,2})?/?[\w.-]+(?:/[\w.-]+)+/?)')
_EXT_RE = re.compile(r'(?<=[\w])\.([a-z][a-z0-9]{0,4})\b')
_FLAG = re.compile(r'(?<!\S)(--?)([A-Za-z][\w-]*)')
_WORD = re.compile(r'\b[^\W\d_]{2,}\b')


def _host(h: str) -> str:
    if re.fullmatch(r'(?:\d{1,3}\.){3}\d{1,3}', h):
        return ' chấm '.join(read_int(int(x)) for x in h.split('.'))
    labels = h.split('.')
    if len(labels) > 1:                                   # api.example.com: đọc mọi cấp, đuôi theo bảng (.vn, .io)
        labels[-1] = _EXT.get(labels[-1], labels[-1])
    return ' chấm '.join(labels)


def _speak_url(m: re.Match) -> str:
    host = m.group(1)
    tail = m.group(0)[len(m.group(0).rstrip('.,;:!?')):]  # dấu câu hết câu ngay sau URL: giữ lại
    host = host.rstrip('.,;:!?')
    hp = re.fullmatch(r'(.+):(\d{2,5})', host)
    if hp:
        return f'{_host(hp.group(1))} cổng {read_digits(hp.group(2))}{tail}'
    return _host(host) + tail


def _path(m: re.Match) -> str:
    p, tail = m.group(1), ''
    while p.endswith(('.', '/')):                          # dấu chấm hết câu sau đường dẫn: giữ lại, bỏ / cuối
        tail = ('.' if p.endswith('.') else '') + tail
        p = p[:-1]
    if not re.search(r'[A-Za-z]', p):
        return m.group(1)                                 # vd 1/2, 22/10: không phải đường dẫn
    name = {'~': 'thư mục nhà', '..': 'thư mục cha'}
    parts = [name.get(x, x) for x in p.split('/') if x and x != '.']
    if len(parts) == 2 and not p.startswith(('/', '~', '.')) and '.' not in p and all(x.isalpha() for x in parts):
        return f'{parts[0]} hoặc {parts[1]}{tail}'        # Python/venv
    lead = 'gạch chéo ' if p.startswith('/') else ''
    return lead + ' gạch chéo '.join(parts) + tail


def _caps(m: re.Match) -> str:
    w = m.group(0)
    if w.isupper() and not w.isascii():
        return w.lower()                                  # BẢN MÔ PHỎNG: chữ tiếng Việt viết hoa, không phải viết tắt
    return w


def _caps_runs(t: str) -> str:
    """Cụm ≥2 từ ASCII viết hoa toàn bộ, mỗi từ ≥4 chữ (vd HELLO WORLD) thì hạ thường; giữ API, HTTP, URL…"""
    return re.sub(r'\b[A-Z]{4,}(?:\s+[A-Z]{4,})+\b', lambda m: m.group(0).lower(), t)


def _date(m: re.Match) -> str:
    d, mo, y = int(m.group(1)), int(m.group(2)), m.group(3)
    if 1 <= d <= 31 and 1 <= mo <= 12:
        return f'{read_int(d)} tháng {read_int(mo)}' + (f' năm {read_int(int(y))}' if y else '')
    return f'{read_int(d)} trên {read_int(mo)}' + (f' trên {read_int(int(y))}' if y else '')


_SPACE_THOUSANDS = re.compile(r'(?<![\w.,])(\d{1,3})((?:[ \u00a0\u202f]\d{3})+)(?!\w|[.,]\d|[ \u00a0\u202f]\d)')


def _numbers(t: str) -> str:
    # T5.72: nhóm nghìn viết bằng khoảng trắng ("1 000 000", kể cả khoảng trắng không ngắt) là MỘT số, không phải
    # "1" rồi "000" "000" (trước đây đọc "một không không không…"). Rủi ro đã biết: hai số cạnh nhau mà số sau đúng 3 chữ
    # số ("trang 3 100 người") cũng bị ghép thành "ba nghìn một trăm" (test_first_cut ghi rõ).
    t = _SPACE_THOUSANDS.sub(lambda m: m.group(1) + re.sub(r'[ \u00a0\u202f]', '.', m.group(2)), t)
    t = re.sub(r'(?<![\w/.,])(\d{1,2})/(\d{1,2})(?:/(\d{2,4}))?(?![\w/])', _date, t)   # 22/10, 22/10/2026
    t = re.sub(rf'(?<![\w.,:])(\d{{1,2}}):(\d{{2}})(?![\w:])',
               lambda m: f'{read_int(int(m.group(1)))} giờ {read_int(int(m.group(2)))}'
               if int(m.group(1)) < 24 and int(m.group(2)) < 60 else m.group(0), t)
    t = re.sub(r'(?i)\b(mã|code|HTTP|status|cổng|port|lỗi)\s+(\d{3,5})\b',
               lambda m: f'{m.group(1)} {read_digits(m.group(2))}', t)        # mã 403, cổng 8765: đọc từng chữ số
    units = '|'.join(sorted(map(re.escape, _UNITS), key=len, reverse=True))
    t = re.sub(rf'(?<![\w.,])({_NUM})\s*[–-]\s*({_NUM})(?=\s*(?:%|{units})?(?![\w]))',
               lambda m: f'{m.group(1)} đến {m.group(2)}', t)               # 18–25đ, 1,6–4,0%
    t = re.sub(rf'(?<![\w.,])({_NUM})\s*%', lambda m: f'{m.group(1)} phần trăm', t)
    t = re.sub(rf'(?<![\w.,])({_NUM})\s*({units})(?![\w])',
               lambda m: f'{m.group(1)} {_UNITS[m.group(2)]}', t)
    t = re.sub(rf'\$\s*({_NUM})', lambda m: f'{m.group(1)} đô la', t)
    t = re.sub(r'(?<![\w.,])(\d+(?:[.,]\d+)*)(?![\w]|[.,]\d)', lambda m: _read_number(m.group(1)), t)
    return t


_ABBR_SPOKEN = [
    (re.compile(r'\b(?:TP|Tp)\.?\s*HCM\b'), 'thành phố Hồ Chí Minh'),
    (re.compile(r'\bHCM\b'), 'Hồ Chí Minh'),
    (re.compile(r'\b(?:TP|Tp)\.(?=\s)'), 'thành phố'),
    (re.compile(r'\bPGS\.(?=\s)'), 'phó giáo sư'),
    (re.compile(r'\bGS\.(?=\s)'), 'giáo sư'),
    (re.compile(r'\bThS\.(?=\s)'), 'thạc sĩ'),
    (re.compile(r'\bTS\.(?=\s)'), 'tiến sĩ'),
    (re.compile(r'\bBS\.(?=\s)'), 'bác sĩ'),
    (re.compile(r'\b[Vv][Dd][.:](?=\s)'), 'ví dụ'),
]
_VV = re.compile(r'(?<![\w.])(?:v\.v|etc)\.?(?![\w])')


def _abbr(t: str) -> str:
    """T5.77: viết tắt hay gặp đọc thành chữ ("TP. HCM" -> thành phố Hồ Chí Minh, "v.v." -> vân vân). "v.v." giữa câu
    (chữ sau viết thường) bỏ dấu chấm để không ngắt hơi; cuối câu giữ dấu chấm."""
    for rx, say in _ABBR_SPOKEN:
        t = rx.sub(say, t)

    def vv(m):
        rest = m.string[m.end():].lstrip()
        return 'vân vân.' if m.group(0).endswith('.') and not rest[:1].islower() else 'vân vân'
    return _VV.sub(vv, t)


def for_tts(text: str) -> str:
    """Chữ để ĐỌC (chữ hiện trên trang giữ nguyên): bỏ ký hiệu markdown, thay khối code, URL chỉ đọc tên máy (IP đọc
    từng cụm, cổng đọc từng chữ số), bỏ ngoặc kép, tên tệp/đường dẫn/cờ lệnh đọc bằng chữ, số/tiền/đơn vị/giờ đọc
    thành chữ tiếng Việt, chữ tiếng Việt viết hoa toàn bộ hạ thường, `_` trong định danh thành khoảng trắng."""
    t = _CODE_BLOCK.sub(f' {CODE_BLOCK_SPOKEN}. ', text)
    t = _LINK.sub(r'\1', t)
    t = _URL.sub(_speak_url, t)
    t = _INLINE_CODE.sub(r'\1', t)
    t = _LINE_MARK.sub('', t)
    t = _EMPH.sub('', t)
    t = re.sub(r"(?<=[^\W\d_])['’](?=[^\W\d_])", lambda m: m.group(0) if m.string[m.start() - 1].isascii()
               and m.string[m.end()].isascii() else ' ', t)   # Sổ'tay -> Sổ tay; giữ don't
    t = _QUOTES.sub('', t)
    for k, v in _SYMBOLS.items():
        t = t.replace(k, v)
    t = _abbr(t)
    t = _SHORTCUT.sub(lambda m: ' '.join(_KEYS.get(x.strip().lower(), x.strip())
                                         for x in (m.group(1) + m.group(2)).split('+')), t)   # Ctrl+S -> Control S
    t = re.sub(r'\s*—\s*|(?<=[^\W\d_])–(?=[^\W\d_])|\s+–\s+(?!\d)', ', ', t)          # gạch dài: ngắt hơi
    t = re.sub(r'(?<=\s)~(?=\s*\d)', 'khoảng ', t)
    t = _HOSTPORT.sub(lambda m: f'{_host(m.group(1))} cổng {read_digits(m.group(2))}', t)
    t = _IP.sub(lambda m: _host(m.group(1)), t)
    t = _PATH.sub(_path, t)
    t = _EXT_RE.sub(lambda m: f' chấm {_EXT.get(m.group(1), m.group(1))}', t)
    t = _FLAG.sub(lambda m: f'{"gạch gạch" if m.group(1) == "--" else "gạch"} {m.group(2)}', t)
    t = _SNAKE.sub(' ', t)
    t = _WORD.sub(_caps, t)
    t = _caps_runs(t)
    t = _numbers(t)
    t = re.sub(r'\s+([,.!?;:])', r'\1', t)
    t = re.sub(r'\s+', ' ', t).strip()
    return t if re.search(r'\w', t) else ''


# T5.70: lý do cắt mà SentenceSplitter báo qua on_cut (đúng nhánh code). hard_limit hiện không tới được (phần trước
# ≥ 15 ký tự luôn có khoảng trắng); giữ để nhánh phòng thủ vẫn có tên.
CUT_REASONS = ('newline', 'end_punct', 'first_comma', 'cap_comma', 'overlong_comma', 'hard_after_token', 'hard_space',
               'hard_limit', 'max_chars_comma', 'max_chars_space', 'max_chars_limit', 'flush')
CAP_COMMA_MIN = 15   # khi phải cắt câu đầu cho ngắn: dấu phẩy chỉ dùng nếu phần trước đủ dài (không cắt "Ừ,")
_END = '.!?…;'
_CLOSERS = '"\')]}”’»'
# T5.77: dấu chấm sau các chữ này không phải hết câu.
_ABBR_KEEP = {'tp', 'ts', 'ths', 'pgs', 'gs', 'bs', 'ks', 'mr', 'mrs', 'dr'}   # đứng trước tên: không bao giờ cắt
_ABBR_SOFT = {'v.v', 'vd', 'etc', 'e.g', 'i.e'}     # cắt chỉ khi chữ sau viết hoa hoặc xuống dòng (hết câu thật)
_LABELS = {'bước', 'mục', 'phần', 'câu', 'điều', 'ý', 'bài', 'chương', 'step', 'option'}   # chỉ khi đứng đầu câu
LONG_TOKEN = 20      # T5.77: từ dài cỡ này (URL, đường dẫn) vắt qua trần câu đầu thì không để đoạn đầu chỉ còn phần trước


def _dot_kind(b: str, i: int) -> str | None:
    """Dấu chấm ở b[i] (theo sau là khoảng trắng): 'keep' = không cắt (TP., TS., "Bước 1.", "1." đầu dòng), 'soft' =
    cắt chỉ khi chữ sau viết hoa (v.v., vd.), None = dấu kết câu bình thường."""
    start = max(b.rfind(' ', 0, i), b.rfind('\n', 0, i)) + 1
    tok = b[start:i].lstrip('(')
    low = tok.lower()
    if low in _ABBR_KEEP:
        return 'keep'
    if low in _ABBR_SOFT:
        return 'soft'
    if tok.isdigit() and len(tok) <= 3:
        before = b[:start].rstrip(' ')
        if not before or before.endswith('\n'):
            return 'keep'                                  # "1." đầu dòng / đầu đoạn: dấu danh sách
        label = before.split()[-1]
        head = before[:len(before) - len(label)].rstrip(' ')
        if label.lower() in _LABELS and (not head or head.endswith('\n') or head[-1] in _END):
            return 'keep'                                  # "Bước 1.", "\nMục 2." đầu câu; "thử lại lần 2." thì không
    return None


def _space_before(text: str, end: int) -> int:
    """T5.72: khoảng trắng cuối cùng trước `end` để cắt cứng, nhưng không cắt trong vòng hai từ ngay sau một số (số
    cùng đơn vị một hoặc hai chữ): lùi về trước cả cụm để không tách "1 000 | 000", "5 | GB", "87,5 phần | trăm".
    Không có chỗ nào như vậy thì trả chỗ cắt thường."""
    k = text.rfind(' ', 0, end)
    j = k
    while j > 0:
        w = text[:j].split()
        if not any(x[-1].isdigit() for x in w[-2:]):
            break
        j = text.rfind(' ', 0, j)
    return j if j > 0 else k


class SentenceSplitter:
    """Nhận chữ theo dòng chảy, trả các câu đã trọn để đọc ngay.

    - Cắt sau . ! ? … ; khi theo sau là khoảng trắng (nên không cắt "3.5", "config.toml", "v1.2"), và ở xuống dòng.
    - Câu đầu tiên còn được cắt sớm ở dấu phẩy đầu tiên nếu phần trước đã ≥ first_clause_min_chars ký tự (any_comma=True,
      T5.90: ở dấu phẩy đầu tiên có phần trước đủ dài, không chỉ dấu phẩy đầu).
    - Câu dài quá max_chars thì cắt ở dấu phẩy (hoặc khoảng trắng) gần nhất phía trước.
    - L-29 (b): câu đầu tiên không dài quá first_max_chars: cắt ở dấu phẩy cuối cùng trong giới hạn (phần trước
      ≥ CAP_COMMA_MIN ký tự). T4.59: không có dấu phẩy thì KHÔNG cắt giữa cụm từ ("trạng ‖ thái") mà chờ hết câu,
      trừ khi câu dài quá 2 × first_max_chars: khi đó mới cắt ở ranh giới từ trong giới hạn. VieNeu (L-37) ra byte
      đầu ~0,11 s bất kể độ dài; trần này chỉ còn giúp khi rơi xuống shop.
    - T5.77: không cắt sau viết tắt đứng trước tên (TP., TS.…), sau "Bước 1."/"Mục 2." ở đầu câu hay "1." đầu dòng; "v.v."/"vd."
      chỉ là hết câu khi chữ sau viết hoa. Cắt cứng không để đoạn đầu chỉ còn vài chữ trước một URL dài.
    - T5.70 (đo): on_cut(seg, reason, info) được gọi một lần cho mỗi đoạn trả ra, reason lấy đúng nhánh đã cắt (CUT_REASONS);
      info = {cut_index, buf_len, emitted_index}. Mặc định None: không đổi gì.
    """

    def __init__(self, first_clause_min_chars: int = 25, max_chars: int = 200, first_max_chars: int | None = None,
                 on_cut=None, any_comma: bool = False):
        self.first_min = first_clause_min_chars
        self.any_comma = any_comma       # T5.90: xét mọi dấu phẩy (mặc định chỉ dấu phẩy đầu tiên)
        self.max_chars = max_chars
        self.first_max = first_max_chars
        self.on_cut = on_cut
        self.buf = ''
        self.emitted = 0
        self._why: str | None = None     # nhánh vừa trả chỗ cắt (T5.70)

    def feed(self, delta: str) -> list[str]:
        self.buf += delta
        out = []
        while (cut := self._find_cut()) is not None:
            buf_len, why = len(self.buf), self._why
            got = self._take(cut)
            if got and self.on_cut:
                self.on_cut(got[0], why, {'cut_index': cut, 'buf_len': buf_len, 'emitted_index': self.emitted - 1})
            out += got
        return out

    def flush(self) -> list[str]:
        rest, self.buf = self.buf, ''
        got = self._clean(rest)
        if got and self.on_cut:
            self.on_cut(got[0], 'flush', {'cut_index': len(rest), 'buf_len': len(rest), 'emitted_index': self.emitted - 1})
        return got

    def _cut(self, at: int | None, why: str) -> int | None:
        self._why = why
        return at

    def _find_cut(self) -> int | None:
        cut = self._natural_cut()
        lim = self.first_max
        if self.emitted == 0 and lim and (cut is None and len(self.buf) > lim or cut is not None and cut > lim):
            head = self.buf[:lim + 1]
            k = head.rfind(', ')
            if k >= 0 and len(head[:k].strip()) >= CAP_COMMA_MIN:
                return self._cut(k + 1, 'cap_comma')
            hard = 2 * lim
            if cut is not None and cut <= hard or cut is None and len(self.buf) <= hard:
                return cut                                # chờ hết câu, không cắt giữa cụm từ
            k = self.buf.find(', ', lim, hard)            # câu quá dài: dấu phẩy đầu tiên sau trần, trước 2 × trần
            if k >= 0:
                return self._cut(k + 1, 'overlong_comma')
            s0 = self.buf.rfind(' ', 0, lim) + 1          # đầu từ chứa ký tự thứ lim
            e0 = self.buf.find(' ', lim)
            if len(self.buf[:s0].strip()) < CAP_COMMA_MIN and (e0 < 0 or e0 - s0 >= LONG_TOKEN):
                # T5.77: URL/đường dẫn dài vắt qua trần mà phần trước quá ngắn ("Tài liệu ở"): cắt SAU từ đó (for_tts
                # chỉ đọc tên miền), không cắt trong nó; chưa thấy hết từ thì chờ
                return self._cut(e0, 'hard_after_token') if e0 > 0 else None
            k = _space_before(head, len(head))
            return self._cut(k, 'hard_space') if k > 0 else self._cut(lim, 'hard_limit')
        return cut

    def _natural_cut(self) -> int | None:
        b = self.buf
        for i, ch in enumerate(b):
            if ch == '\n':
                return self._cut(i + 1, 'newline')
            if ch in _END:
                j = i + 1
                while j < len(b) and (b[j] in _END or b[j] in _CLOSERS):
                    j += 1
                if j < len(b) and b[j].isspace():
                    kind = _dot_kind(b, i) if ch == '.' and j == i + 1 else None
                    if kind == 'keep':
                        continue
                    if kind == 'soft':
                        k = j
                        while k < len(b) and b[k] == ' ':
                            k += 1
                        if k >= len(b):
                            return None  # chưa biết chữ sau viết hoa hay thường: chờ thêm
                        if b[k] != '\n' and not b[k].isupper():
                            continue
                    return self._cut(j, 'end_punct')
                if j >= len(b):
                    return None  # chưa biết ký tự sau: chờ thêm
        if self.emitted == 0:
            for m in re.finditer(r',\s', b):
                if len(b[:m.start()].strip()) >= self.first_min:
                    return self._cut(m.end(), 'first_comma')
                if not self.any_comma:
                    break                # mặc định: chỉ dấu phẩy đầu tiên
        if len(b) > self.max_chars:
            head = b[:self.max_chars]
            k = head.rfind(', ')
            if k > 0:
                return self._cut(k + 1, 'max_chars_comma')
            k = _space_before(head, len(head))
            return self._cut(k, 'max_chars_space') if k > 0 else self._cut(self.max_chars, 'max_chars_limit')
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

"""Chấm WER cho buổi nghiệm thu GĐ2 theo quy ước ở docs/spec/g2-owner-session.md mục 3.

- Chuẩn hoá: Unicode NFC, viết thường, bỏ dấu câu, gộp khoảng trắng, giữ dấu tiếng Việt.
- Một từ là một phần ngăn bằng khoảng trắng; cùng quy tắc cho câu chuẩn và câu nghe được.
- WER tổng = tổng (thay + bỏ + thêm) / tổng số từ chuẩn, không lấy trung bình tỷ lệ từng câu.

Không phụ thuộc thư viện ngoài. Trước khi thiết kế được duyệt, API có thể đổi.
"""
from __future__ import annotations

import csv
import re
import tomllib
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path


def normalize(s: str) -> list[str]:
    s = unicodedata.normalize('NFC', s).lower()
    s = re.sub(r'[^\w\s]|_', ' ', s)
    return s.split()


@dataclass
class Score:
    n: int        # số từ chuẩn
    s: int        # thay sai
    d: int        # bỏ
    i: int        # thêm sai
    ops: list[tuple[str, str | None, str | None]] = field(default_factory=list)  # (loại, từ chuẩn, từ nghe)

    @property
    def errors(self) -> int:
        return self.s + self.d + self.i

    @property
    def wer(self) -> float:
        return self.errors / self.n if self.n else 0.0


def align(ref: list[str], hyp: list[str]) -> Score:
    """Levenshtein theo từ, có truy vết. Hoà thì ưu tiên khớp/thay, rồi bỏ, rồi thêm."""
    R, H = len(ref), len(hyp)
    dp = [[0] * (H + 1) for _ in range(R + 1)]
    for r in range(R + 1):
        dp[r][0] = r
    for h in range(H + 1):
        dp[0][h] = h
    for r in range(1, R + 1):
        for h in range(1, H + 1):
            sub = dp[r - 1][h - 1] + (ref[r - 1] != hyp[h - 1])
            dp[r][h] = min(sub, dp[r - 1][h] + 1, dp[r][h - 1] + 1)
    ops = []
    r, h = R, H
    while r or h:
        if r and h and dp[r][h] == dp[r - 1][h - 1] + (ref[r - 1] != hyp[h - 1]):
            ops.append(('ok' if ref[r - 1] == hyp[h - 1] else 'sub', ref[r - 1], hyp[h - 1]))
            r, h = r - 1, h - 1
        elif r and dp[r][h] == dp[r - 1][h] + 1:
            ops.append(('del', ref[r - 1], None))
            r -= 1
        else:
            ops.append(('ins', None, hyp[h - 1]))
            h -= 1
    ops.reverse()
    return Score(R, sum(o[0] == 'sub' for o in ops), sum(o[0] == 'del' for o in ops),
                 sum(o[0] == 'ins' for o in ops), ops)


def score(reference: str, hypothesis: str) -> Score:
    return align(normalize(reference), normalize(hypothesis))


def _contains(seq: list[str], sub: list[str]) -> bool:
    return any(seq[k:k + len(sub)] == sub for k in range(len(seq) - len(sub) + 1)) if sub else False


def tech_terms(reference: str, prompt_terms: list[str]) -> list[str]:
    """Từ kỹ thuật có trong câu chuẩn = các mục trong initial_prompt của hồ sơ.

    Không đoán thêm theo kiểu "từ Latin không dấu", vì nhiều từ tiếng Việt cũng không dấu (trong, con, cho).
    """
    ref = normalize(reference)
    found = []
    for t in prompt_terms:
        nt = normalize(t)
        if nt and _contains(ref, nt) and ' '.join(nt) not in found:
            found.append(' '.join(nt))
    return found


def misheard_terms(reference: str, hypothesis: str, prompt_terms: list[str]) -> list[str]:
    hyp = normalize(hypothesis)
    return [t for t in tech_terms(reference, prompt_terms) if not _contains(hyp, t.split())]


# ---------- dữ liệu vào ----------

@dataclass
class Item:
    id: str
    profile: str
    reference: str


def load_tsv(path: Path) -> list[Item]:
    with open(path, encoding='utf-8', newline='') as f:
        rows = list(csv.DictReader(f, delimiter='\t'))
    return [Item(r['id'].strip(), r['profile'].strip(), r['reference'].strip()) for r in rows if r.get('id')]


@dataclass
class Profile:
    id: str
    name: str
    initial_prompt: str

    @property
    def terms(self) -> list[str]:
        return [t.strip().rstrip('.') for t in self.initial_prompt.split(',') if t.strip().rstrip('.')]


def load_profiles(manifest: Path) -> dict[str, Profile]:
    with open(manifest, 'rb') as f:
        d = tomllib.load(f)
    return {pid: Profile(pid, p.get('name', pid), p.get('initial_prompt', '')) for pid, p in d['profiles'].items()}


# ---------- tổng hợp ----------

def summarize(rows: list[dict]) -> dict:
    """rows: các câu đã chấm (có n, s, d, i, profile, misheard). Câu bỏ qua (skipped) không tính."""
    def agg(rs):
        n = sum(r['n'] for r in rs)
        s, d, i = (sum(r[k] for r in rs) for k in ('s', 'd', 'i'))
        return {'sentences': len(rs), 'words': n, 'sub': s, 'del': d, 'ins': i,
                'wer': round((s + d + i) / n, 4) if n else None}
    scored = [r for r in rows if not r.get('skipped')]
    out = {'overall': agg(scored), 'by_profile': {}, 'skipped': [r['id'] for r in rows if r.get('skipped')]}
    for p in dict.fromkeys(r['profile'] for r in scored):
        out['by_profile'][p] = agg([r for r in scored if r['profile'] == p])
    miss: dict[str, list[str]] = {}
    for r in scored:
        for t in r.get('misheard', []):
            miss.setdefault(t, []).append(r['id'])
    out['misheard_terms'] = miss
    return out


def score_row(item: Item, hypothesis: str, profile: Profile | None) -> dict:
    sc = score(item.reference, hypothesis)
    return {'id': item.id, 'profile': item.profile, 'reference': item.reference, 'hypothesis': hypothesis,
            'n': sc.n, 's': sc.s, 'd': sc.d, 'i': sc.i, 'wer': round(sc.wer, 4),
            'errors': [{'op': o, 'ref': a, 'hyp': b} for o, a, b in sc.ops if o != 'ok'],
            'misheard': misheard_terms(item.reference, hypothesis, profile.terms if profile else [])}


__all__ = ['normalize', 'align', 'score', 'Score', 'tech_terms', 'misheard_terms', 'Item', 'load_tsv',
           'Profile', 'load_profiles', 'summarize', 'score_row']

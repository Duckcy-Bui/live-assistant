"""T4.17/T4.21: chụp số tiền đã dùng của key ShopAIKey để đối soát với ledger (tiêu chí G2 "lệch ≤10%").

Shop chỉ có GET /v1/dashboard/billing/usage: tổng cộng dồn của cả KEY, đơn vị cent USD credit
(start_date/end_date bị bỏ qua).
L-43: Live Assistant dùng key riêng (~/.config/shopaikey/live-assistant.key), không còn chung với AB Slides (L-42).
Delta ở đây là của riêng Live Assistant nhưng vẫn là của CẢ KEY: gồm mọi agent/lần chạy dùng key này trong khoảng
chụp. Vì vậy mỗi lúc chỉ một lần chạy được GO (L-43), và chỉ chụp trước/sau khi không lần chạy nào khác gọi API.
Mỗi lần chụp đúng 1 GET, chỉ đọc, không đổi gì trên tài khoản. Không in, không ghi key.

Chụp (kèm tổng ledger theo trạng thái ngay lúc đó, đọc sqlite ở chế độ chỉ đọc):
  .venv/bin/python -m server.voice.spike.shop_usage --out before.json
  ... chạy bench ...
  .venv/bin/python -m server.voice.spike.shop_usage --out after.json
So sánh:
  .venv/bin/python -m server.voice.spike.shop_usage --diff before.json after.json
  .venv/bin/python -m server.voice.spike.shop_usage --diff before.json after.json --ledger-before 1421.93 --ledger-after 1756.2
--ledger-before/--ledger-after nhận số đ, hoặc file JSON có total_vnd/unknown_vnd (vd ledger_before của live_selftest).
Không truyền thì dùng tổng ledger đã chụp kèm trong before/after.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sqlite3
import sys
from pathlib import Path

import httpx

from server.voice.config import MAIN_ROOT, REPO_ROOT, TtsConfig, load_voice_config
from server.voice.tts.base import credit_to_vnd, read_shop_key

USAGE_PATH = '/v1/dashboard/billing/usage'
DIFF_NOTE = ('delta của cả key riêng Live Assistant (L-43: ~/.config/shopaikey/live-assistant.key), gồm mọi agent và '
             'lần chạy dùng key này trong khoảng chụp; chỉ quy cho một lần chạy khi không lần chạy nào khác gọi API')
LEDGER = MAIN_ROOT / 'server/brain/runtime-data/ledger.sqlite3'
TOLERANCE = 0.10   # G2: đồng hồ chi phí lệch ≤10% so với shop


def cents_to_vnd(cents: float) -> float:
    return cents / 100 * credit_to_vnd()


CONFIG = REPO_ROOT / 'config/config.toml'


def shop_config(path: Path | None = CONFIG) -> TtsConfig:
    """key_path và base_url lấy từ [tts] của config chung (L-24, L-42: key riêng của Live Assistant). Không có file
    thì dùng mặc định của TtsConfig. Chỉ đọc ĐƯỜNG DẪN, không đọc key ở đây."""
    return load_voice_config(path).tts if path and Path(path).exists() else TtsConfig()


def fetch_usage_cents(client: httpx.Client | None = None, key_provider=None, base_url: str | None = None,
                      config: Path | None = CONFIG) -> float:
    """Đúng 1 GET. Lỗi thì ném RuntimeError không chứa key."""
    cfg = shop_config(config)
    key = (key_provider or (lambda: read_shop_key(cfg.key_path)))()
    own = client is None
    client = client or httpx.Client(timeout=20.0)
    try:
        r = client.get((base_url or cfg.base_url).rstrip('/') + USAGE_PATH, headers={'Authorization': 'Bearer ' + key})
    except httpx.HTTPError as e:
        raise RuntimeError(f'không gọi được {USAGE_PATH}: {type(e).__name__}') from None
    finally:
        if own:
            client.close()
    if r.status_code != 200:
        raise RuntimeError(f'{USAGE_PATH}: HTTP {r.status_code}')
    try:
        return float(r.json()['total_usage'])
    except (ValueError, KeyError, TypeError):
        raise RuntimeError(f'{USAGE_PATH}: phản hồi không có total_usage') from None


def ledger_snapshot(path: Path = LEDGER, day: str | None = None) -> dict | None:
    """Tổng ledger của ngày theo trạng thái (chỉ đọc). Không có file thì None."""
    if not Path(path).exists():
        return None
    day = day or dt.date.today().isoformat()
    con = sqlite3.connect(f'file:{path}?mode=ro', uri=True)
    try:
        rows = con.execute('select status, count(*), sum(cast(amount as real)) from requests where day=? '
                           'group by status', (day,)).fetchall()
    finally:
        con.close()
    by = {s: {'count': n, 'vnd': round(v or 0.0, 4)} for s, n, v in rows}
    return {'day': day, 'by_status': by, 'total_vnd': round(sum(x['vnd'] for x in by.values()), 4),
            'unknown_vnd': by.get('unknown', {}).get('vnd', 0.0)}


def snapshot(client: httpx.Client | None = None, key_provider=None, ledger_path: Path | None = LEDGER,
             config: Path | None = CONFIG) -> dict:
    cents = fetch_usage_cents(client, key_provider, config=config)
    return {'at': dt.datetime.now().astimezone().isoformat(timespec='seconds'),   # giống `date -Is`
            'total_usage_cents': cents, 'vnd': round(cents_to_vnd(cents), 4), 'vnd_per_usd': credit_to_vnd(),
            'endpoint': USAGE_PATH, 'ledger': ledger_snapshot(ledger_path) if ledger_path else None}


def _ledger_value(arg, snap: dict) -> tuple[float | None, float | None]:
    """(total_vnd, unknown_vnd) từ tham số (số hoặc file JSON) hoặc từ ledger chụp kèm."""
    if arg is None:
        lg = snap.get('ledger') or {}
        return lg.get('total_vnd'), lg.get('unknown_vnd')
    p = Path(str(arg))
    if p.exists():
        d = json.loads(p.read_text())
        return d.get('total_vnd'), d.get('unknown_vnd')
    return float(arg), None


def diff(a: dict, b: dict, ledger_before=None, ledger_after=None) -> dict:
    shop = round(b['vnd'] - a['vnd'], 4)
    lb, ub = _ledger_value(ledger_before, a)
    la, ua = _ledger_value(ledger_after, b)
    out = {'from': a['at'], 'to': b['at'], 'shop_delta_vnd': shop,
           'note': DIFF_NOTE}
    if lb is not None and la is not None:
        led = round(la - lb, 4)
        out['ledger_delta_vnd'] = led
        out['diff_vnd'] = round(led - shop, 4)
        out['diff_pct'] = round((led - shop) / shop * 100, 2) if shop else None
        out['within_10pct'] = abs(led - shop) <= TOLERANCE * abs(shop) if shop else led == 0
        if ub is not None and ua is not None:
            unk = round(ua - ub, 4)
            known = round(led - unk, 4)
            out['ledger_unknown_delta_vnd'] = unk
            out['ledger_known_delta_vnd'] = known
            # unknown đang giữ ở mức trần: tiền thật nằm giữa known và known + unknown nếu ledger ước đúng phần known
            out['shop_minus_known_vnd'] = round(shop - known, 4)
            out['unknown_billed_ratio'] = round((shop - known) / unk, 3) if unk else None
    if a.get('ledger') and b.get('ledger'):
        sa, sb = a['ledger']['by_status'], b['ledger']['by_status']
        out['ledger_delta_by_status'] = {
            s: {'count': sb.get(s, {}).get('count', 0) - sa.get(s, {}).get('count', 0),
                'vnd': round(sb.get(s, {}).get('vnd', 0.0) - sa.get(s, {}).get('vnd', 0.0), 4)}
            for s in sorted(set(sa) | set(sb))}
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description='Chụp/so số tiền đã dùng của key ShopAIKey (1 GET mỗi lần chụp).')
    ap.add_argument('--out', type=Path, help='chụp: ghi JSON ra file này')
    ap.add_argument('--diff', nargs=2, type=Path, metavar=('BEFORE', 'AFTER'))
    ap.add_argument('--ledger-before')
    ap.add_argument('--ledger-after')
    ap.add_argument('--no-ledger', action='store_true', help='không chụp kèm ledger')
    ap.add_argument('--config', type=Path, default=CONFIG, help='lấy [tts].key_path/base_url từ file này')
    a = ap.parse_args(argv)
    if a.diff:
        res = diff(json.loads(a.diff[0].read_text()), json.loads(a.diff[1].read_text()), a.ledger_before,
                   a.ledger_after)
        print(json.dumps(res, ensure_ascii=False, indent=1))
        return 0
    if not a.out:
        ap.error('cần --out hoặc --diff')
    snap = snapshot(ledger_path=None if a.no_ledger else LEDGER, config=a.config)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(snap, ensure_ascii=False, indent=1))
    print(json.dumps({k: v for k, v in snap.items() if k != 'ledger'}, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    sys.exit(main())

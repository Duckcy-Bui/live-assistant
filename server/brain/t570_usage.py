"""GET usage đúng một key, không retry/redirect; import không đọc key/mở mạng."""
from datetime import datetime
from decimal import Decimal
import asyncio
import json
import os
from pathlib import Path
import stat

import httpx

from .ledger import money
from .t570_finalize import validate_usage

KEY_PATH = '~/.config/shopaikey/live-assistant.key'
USAGE_URL = 'https://api.shopaikey.com/v1/dashboard/billing/usage'


class UsageError(ValueError):
    pass


class PinnedKey:
    """Cùng reader cho POST provider và GET usage; không xuất stamp/hash/nội dung.

    Chỉ đọc tại lời gọi có slot hợp lệ, không đọc trong constructor/catalog.
    Tests đổi HOME sang thư mục tạm, không mở key thật.
    """
    def __init__(self, slot, key_path=KEY_PATH, *, inherited_stamp=None):
        if key_path != KEY_PATH:
            raise ValueError('T570_single_key_only')
        self.slot, self.path = slot, Path(key_path).expanduser()
        self._stamp = tuple(inherited_stamp) if inherited_stamp is not None else None
        self._value = None

    def __call__(self):
        self.slot.require()
        try:
            fd = os.open(self.path, os.O_RDONLY | os.O_NOFOLLOW)
            try:
                before = os.fstat(fd)
                if (not stat.S_ISREG(before.st_mode) or before.st_nlink != 1 or
                        stat.S_IMODE(before.st_mode) != 0o600 or before.st_uid != os.getuid() or
                        not 0 < before.st_size <= 4096):
                    raise UsageError('key_file_invalid')
                raw = os.read(fd, 4097)
                after = os.fstat(fd)
                stamp = lambda s: (s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns)
                if stamp(before) != stamp(after):
                    raise UsageError('key_changed')
                value = raw.decode('ascii').strip()
                if not value or any(c.isspace() for c in value):
                    raise UsageError('key_invalid')
                if self._stamp is not None and (self._stamp != stamp(after) or
                        (self._value is not None and self._value != value)):
                    raise UsageError('key_changed')
                self._stamp, self._value = stamp(after), value
            finally:
                os.close(fd)
        except (OSError, UnicodeError):
            raise UsageError('key_unavailable') from None
        self.slot.require()
        return value


class ShopUsage:
    def __init__(self, *, slot, key_reader, day, credit_to_vnd, transport=None, now=None):
        self.slot, self.key_reader, self.day = slot, key_reader, day
        self.rate = money(credit_to_vnd)
        if self.rate <= 0:
            raise ValueError('usage_exchange_invalid')
        self.transport = transport
        self.now = now or (lambda: datetime.now().astimezone().isoformat())
        self.failed = False

    async def __call__(self):
        if self.failed:
            raise UsageError('usage_already_failed_no_retry')
        try:
            return await self._snapshot()
        except BaseException:
            self.failed = True
            raise

    async def _snapshot(self):
        # Slot và ngày kiểm trước đọc key, rồi kiểm lại sau response.
        self.slot.require()
        day = self.day()
        if day != self.slot.record['day']:
            raise UsageError('day_changed')
        key = self.key_reader()
        try:
            async with asyncio.timeout(15), httpx.AsyncClient(transport=self.transport, trust_env=False,
                    follow_redirects=False, timeout=15) as client:
                async with client.stream('GET', USAGE_URL,
                        headers={'Authorization':'Bearer ' + key}) as response:
                    if response.status_code != 200:
                        raise UsageError('usage_http_' + str(response.status_code))
                    raw = bytearray()
                    async for chunk in response.aiter_bytes():
                        raw.extend(chunk)
                        if len(raw) > 65536:
                            raise UsageError('usage_too_large')
            self.slot.require()
            if self.day() != day:
                raise UsageError('day_changed')
            if self.key_reader() != key:
                raise UsageError('key_changed')
            body = json.loads(raw, parse_float=Decimal)
            cents = money(body['total_usage'])
            sample = dict(at=self.now(), day=day, day_basis='local_window_cumulative_key',
                          scope='live-assistant-key', key_path=KEY_PATH,
                          credit_to_vnd=str(self.rate), total_usage_cents=str(cents),
                          total_vnd=str(cents / 100 * self.rate))
            return validate_usage(sample, day=day, key_path=KEY_PATH, credit_to_vnd=self.rate)
        except UsageError:
            raise
        except Exception:
            # Không đính response/body/request/str(exc), kể cả exception chain.
            raise UsageError('usage_failed') from None

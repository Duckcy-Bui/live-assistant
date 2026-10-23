"""Sổ tiền SQLite dùng chung tiến trình; không lưu lời nói/ảnh/key."""
import asyncio
from contextlib import contextmanager
from datetime import datetime
from decimal import Decimal
from pathlib import Path
import sqlite3
import re
from zoneinfo import ZoneInfo

from .observe_budget import ObserveAccounting, Clock
from .memory_budget import MemoryAccounting


def money(value):
    amount = Decimal(str(value))
    if not amount.is_finite() or amount < 0:
        raise ValueError("Số tiền không hợp lệ")
    return amount


class BudgetLedger(ObserveAccounting, MemoryAccounting):
    def __init__(self, path: Path, cap_vnd=20000, *, day=None, clock=None, observe_policy=None, memory_policy=None):
        self.clock = clock or Clock()
        self.observe_policy = observe_policy
        self.memory_policy = memory_policy
        self.path = Path(path)
        self.cap = money(cap_vnd)
        self.day = day or (lambda: datetime.now(ZoneInfo("Asia/Bangkok")).date().isoformat())
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as conn:
            conn.execute("PRAGMA journal_mode=WAL")
            conn.execute("CREATE TABLE IF NOT EXISTS requests (id TEXT PRIMARY KEY, day TEXT NOT NULL, "
                         "reserved TEXT NOT NULL, amount TEXT NOT NULL, status TEXT NOT NULL, bucket TEXT)")
            if "bucket" not in {row[1] for row in conn.execute("PRAGMA table_info(requests)")}:
                conn.execute("ALTER TABLE requests ADD COLUMN bucket TEXT")
            # Metadata bucket sau promote không được cộng ngược vào trần nền.
            # Bảng phụ giữ schema requests cũ; hàng cũ vẫn có admission như trước.
            conn.execute('CREATE TABLE IF NOT EXISTS unlimited_bucket_requests (id TEXT PRIMARY KEY)')
            self._init_observe(conn)
            self._init_memory(conn)
            conn.execute('CREATE TABLE IF NOT EXISTS request_providers '
                         '(id TEXT PRIMARY KEY, provider TEXT NOT NULL, model TEXT NOT NULL)')

    @contextmanager
    def _connect(self):
        conn = sqlite3.connect(self.path, timeout=5)
        try:
            with conn:
                yield conn
        finally:
            conn.close()

    async def reserve(self, request_id, upper_vnd, *, bucket=None, bucket_cap=40):
        return await self.reserve_with_reason(request_id, upper_vnd, bucket=bucket, bucket_cap=bucket_cap) == 'reserved'

    async def reserve_hedge(self, request_id, upper_vnd, *, on_deferred=None, bucket=None):
        if bucket is None:
            # Giữ nguyên call contract khi không có metadata lượt (T5.63 off).
            return await self.reserve_with_reason(request_id, upper_vnd, unsent_on_cancel=True) == 'reserved'
        return await self.reserve_with_reason(request_id, upper_vnd, bucket=bucket, bucket_cap=None, unsent_on_cancel=True) == 'reserved'

    async def reserve_with_reason(self, request_id, upper_vnd, *, bucket=None, bucket_cap=40, unsent_on_cancel=False):
        """Lý do admission lấy trong cùng giao dịch, không suy đoán từ snapshot sau đó."""
        amount, day = money(upper_vnd), self.day()
        if not isinstance(request_id, str) or not request_id or len(request_id) > 128:
            raise ValueError("request_id không hợp lệ")
        task = asyncio.create_task(asyncio.to_thread(self._reserve, request_id, amount, day, bucket, None if bucket_cap is None else money(bucket_cap)))
        try:
            return await asyncio.shield(task)
        except asyncio.CancelledError:
            # SQLite có thể commit sau khi caller huỷ. Hedge còn ở admission chắc
            # chắn chưa gửi HTTP (L-47); các caller khác vẫn giữ unknown như cũ.
            def completed(result):
                if not result.cancelled() and result.exception() is None and result.result() == 'reserved':
                    if unsent_on_cancel: self.settle(request_id, 0, 'final')
                    else: self.mark_unknown(request_id)
            task.add_done_callback(completed)
            raise

    def _reserve(self, request_id, amount, day, bucket, bucket_cap):
        with self._connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            if conn.execute("SELECT 1 FROM requests WHERE id=?", (request_id,)).fetchone():
                return 'duplicate'  # Không cho cùng id gọi upstream lần hai.
            total = sum((money(r[0]) for r in conn.execute("SELECT amount FROM requests WHERE day=?", (day,))), Decimal(0))
            if amount > 0 and (total >= self.cap or total + amount > self.cap or not self._admit_general(conn, amount, day)):
                return 'budget'
            if amount > 0 and bucket is not None and bucket_cap is not None:
                subtotal = sum((money(r[0]) for r in conn.execute(
                    "SELECT r.amount FROM requests r WHERE r.bucket=? AND NOT EXISTS "
                    "(SELECT 1 FROM unlimited_bucket_requests u WHERE u.id=r.id)", (bucket,))), Decimal(0))
                if subtotal + amount > bucket_cap:
                    return 'speculative_cap'
            conn.execute("INSERT INTO requests VALUES (?,?,?,?,?,?)", (request_id, day, str(amount), str(amount), "reserved", bucket))
            if bucket is not None and bucket_cap is None:
                conn.execute('INSERT INTO unlimited_bucket_requests VALUES (?)', (request_id,))
            self._stamp_request(conn, request_id)
            return 'reserved'

    def settle(self, request_id, vnd, status="estimated"):
        if status not in {"estimated", "final"}:
            raise ValueError("status không hợp lệ")
        amount = money(vnd)
        with self._connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            row = conn.execute("SELECT amount,status FROM requests WHERE id=?", (request_id,)).fetchone()
            if row is None:
                raise ValueError("Chưa reserve request")
            if row[1] == "final" or row[1] == status:
                if money(row[0]) != amount:
                    raise ValueError("Sự kiện settle trùng id nhưng khác tiền")
                return
            conn.execute("UPDATE requests SET amount=?,status=? WHERE id=?", (str(amount), status, request_id))

    def mark_unknown(self, request_id):
        with self._connect() as conn:
            conn.execute("UPDATE requests SET status='unknown' WHERE id=? AND status='reserved'", (request_id,))

    def tag_provider(self, request_id, provider, model):
        """Metadata trước admission để request commit muộn vẫn có đúng nguồn tiền."""
        if (not isinstance(request_id, str) or not 1 <= len(request_id) <= 128
                or provider not in {'shopaikey', 'fixture_backup'}
                or not isinstance(model, str) or not re.fullmatch(r'[A-Za-z0-9_.:-]{1,128}', model)):
            raise ValueError('Metadata nhà cung cấp không hợp lệ')
        with self._connect() as conn:
            conn.execute('BEGIN IMMEDIATE')
            old = conn.execute('SELECT provider,model FROM request_providers WHERE id=?', (request_id,)).fetchone()
            if old is not None and old != (provider, model):
                raise ValueError('Không đổi nhà cung cấp của request đã gắn')
            conn.execute('INSERT OR IGNORE INTO request_providers VALUES (?,?,?)', (request_id, provider, model))

    def snapshot(self, day=None):
        selected_day = self.day() if day is None else day
        with self._connect() as conn:
            rows = conn.execute("SELECT id,amount,status FROM requests WHERE day=?", (selected_day,)).fetchall()
        total = sum((money(r[1]) for r in rows), Decimal(0))
        return {"day": selected_day, "total_vnd": float(total), "cap_vnd": float(self.cap),
                "warn": total >= self.cap * Decimal("0.8"), "blocked": total >= self.cap,
                "unknown_vnd": float(sum((money(r[1]) for r in rows if r[2] in {"reserved", "unknown"}), Decimal(0))),
                "requests": {r[0]: {"vnd": float(money(r[1])), "status": r[2]} for r in rows}}

    def cost_snapshot(self, request_ids):
        """Dòng của phiên qua nửa đêm + tổng giờ trượt toàn ledger; chỉ đọc metadata."""
        ids = list(request_ids)
        rows = []
        with self._connect() as conn:
            for offset in range(0, len(ids), 500):
                chunk = ids[offset:offset + 500]
                marks = ','.join('?' for _ in chunk)
                rows.extend(conn.execute(f'SELECT r.id,r.amount,r.status,p.provider,p.model FROM requests r '
                    f'LEFT JOIN request_providers p ON p.id=r.id WHERE r.id IN ({marks})', chunk))
            hour = self._rolling_amount(conn, 3600)
        return {'hour_rate': float(hour), 'requests': {
            rid: {'vnd': amount, 'status': status, 'provider': provider, 'model': model}
            for rid, amount, status, provider, model in rows}}


class TurnBudgetGate:
    """L-22/L-27: cùng bucket cho mọi revision/LLM/TTS của một lượt, trước promote."""
    def __init__(self, ledger, bucket, cap_vnd=40, *, speculative=True):
        self.ledger, self.bucket, self.cap = ledger, bucket, cap_vnd
        self.speculative = speculative
        self._promoted = asyncio.Event()
        if not speculative: self._promoted.set()

    async def reserve(self, request_id, upper_vnd):
        return await self.ledger.reserve(request_id, upper_vnd,
                                         bucket=self.bucket, bucket_cap=self.cap if self.speculative else None)

    async def reserve_hedge(self, request_id, upper_vnd, *, on_deferred=None):
        """L-46: chỉ hoãn admission vì trần soạn sẵn; promote không bỏ trần ngày."""
        if not self.speculative:
            return await self.ledger.reserve_hedge(request_id, upper_vnd, bucket=self.bucket)
        reason = await self.ledger.reserve_with_reason(
            request_id, upper_vnd, bucket=self.bucket, bucket_cap=self.cap, unsent_on_cancel=True)
        if reason != 'speculative_cap':
            return reason == 'reserved'
        if on_deferred: on_deferred()
        # Event không mất tín hiệu nếu promote xảy ra trong khi SQLite đang chạy.
        await self._promoted.wait()
        return await self.ledger.reserve_hedge(request_id, upper_vnd, bucket=self.bucket)

    def settle(self, request_id, vnd, status):
        return self.ledger.settle(request_id, vnd, status)

    def mark_unknown(self, request_id):
        return self.ledger.mark_unknown(request_id)

    def promote(self):
        self.speculative = False
        self._promoted.set()

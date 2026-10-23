"""Ngân sách harness T5.70: ngày + run + arm, không thay sổ sản phẩm."""
import asyncio
from decimal import Decimal

from .ledger import money


class ExperimentBudget:
    def __init__(self, ledger, *, run_cap=1500, arm_cap=750):
        self.ledger = ledger
        self.run_cap, self.arm_cap = money(run_cap), money(arm_cap)
        if not 0 < self.run_cap <= 1500 or not 0 < self.arm_cap <= 750:
            raise ValueError('invalid_experiment_cap')
        self.day = ledger.day()
        self.reason = None
        self.admission_guard = None
        self.owners, self.inflight = {}, {}
        self.lock = asyncio.Lock()
        self.shop_baseline = None
        self.shop_delta = Decimal(0)
        self.checkpoint_ids = set()

    def stop(self, reason):
        if self.reason is None:
            self.reason = reason

    def totals(self):
        rows = self.ledger.cost_snapshot(self.owners)['requests']
        amounts = {rid: money(row['vnd']) for rid, row in rows.items()}
        for rid, amount in self.inflight.items():
            amounts.setdefault(rid, amount)
        total = sum(amounts.values(), Decimal(0))
        extra = sum((amount for rid, amount in amounts.items() if rid not in self.checkpoint_ids), Decimal(0))
        arms = {arm: sum((v for rid, v in amounts.items() if self.owners[rid] == arm), Decimal(0))
                for arm in ('A', 'B')}
        return max(total, self.shop_delta + extra), arms, rows

    def checkpoint(self, snapshot):
        """Adapter usage phải xác nhận ngày/phạm vi; số gốc credit quy đổi trước khi gọi."""
        try:
            if snapshot['day'] != self.day or self.ledger.day() != self.day:
                raise ValueError('day_changed')
            if snapshot['scope'] != 'live-assistant-key':
                raise ValueError('usage_scope')
            value = money(snapshot['total_vnd'])
            _, _, rows = self.totals()
            if self.inflight or any(r['status'] == 'reserved' for r in rows.values()):
                raise ValueError('checkpoint_pending')
            if any(r['status'] == 'unknown' for r in rows.values()):
                raise ValueError('unknown')
            if self.shop_baseline is None:
                if self.owners:
                    raise ValueError('baseline_after_requests')
                self.shop_baseline = value
            delta = value - self.shop_baseline
            if delta < self.shop_delta or delta < 0:
                raise ValueError('usage_decreased')
            total = sum((money(r['vnd']) for r in rows.values()), Decimal(0))
            if delta > total:
                raise ValueError('shop_excess_unattributed')
            self.shop_delta = delta
            self.checkpoint_ids = set(self.owners)
            if delta >= self.run_cap:
                raise ValueError('shop_cap')
        except (KeyError, TypeError, ValueError):
            self.stop('usage_checkpoint_failed')
            raise

    def arm(self, name):
        if name not in {'A', 'B'}:
            raise ValueError('invalid_arm')
        return ArmLedger(self, name)


class ArmLedger:
    def __init__(self, run, arm):
        self.run, self.arm = run, arm

    def __getattr__(self, name):
        return getattr(self.run.ledger, name)

    async def reserve(self, rid, upper, **kwargs):
        return await self.reserve_with_reason(rid, upper, **kwargs) == 'reserved'

    async def reserve_hedge(self, rid, upper, **kwargs):
        options={k:v for k,v in kwargs.items() if k!='on_deferred'}
        if 'bucket' in options:options['bucket_cap']=None
        options['unsent_on_cancel']=True
        return await self.reserve_with_reason(rid, upper, **options) == 'reserved'

    async def reserve_with_reason(self, rid, upper, **kwargs):
        amount = money(upper)
        run = self.run
        async with run.lock:
            if run.admission_guard is not None:
                try:run.admission_guard()
                except ValueError:
                    run.stop('parent_stop_requested')
                    return 'budget'
            if run.ledger.day() != run.day:
                run.stop('day_changed')
            exposure, arms, rows = run.totals()
            if rid in rows or rid in run.inflight:
                return 'duplicate'
            if amount > 0 and (run.reason or run.shop_baseline is None):
                return 'budget'
            if amount > 0 and (exposure + amount > run.run_cap or arms[self.arm] + amount > run.arm_cap):
                run.stop('experiment_cap')
                return 'budget'
            run.owners[rid] = self.arm
            run.inflight[rid] = amount  # Kể cả SQLite commit sau khi caller bị hủy.
            try:
                result = await run.ledger.reserve_with_reason(rid, amount, **kwargs)
            except BaseException:
                run.stop('admission_interrupted')
                raise
            else:
                run.inflight.pop(rid, None)
                if result != 'reserved':
                    run.owners.pop(rid, None)
                if result == 'budget':
                    run.stop('daily_cap')
                return result

    def settle(self, rid, value, status='estimated'):
        self.run.ledger.settle(rid, value, status)
        self.run.inflight.pop(rid, None)
        total, arms, _ = self.run.totals()
        if total >= self.run.run_cap or arms[self.arm] >= self.run.arm_cap:
            self.run.stop('settled_cap')

    def mark_unknown(self, rid):
        self.run.ledger.mark_unknown(rid)
        self.run.inflight.pop(rid, None)
        self.run.stop('unknown')

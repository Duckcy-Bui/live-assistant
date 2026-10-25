"""Ngân sách harness T5.70: ngày + run + arm, không thay sổ sản phẩm."""
import asyncio
from decimal import Decimal

from .ledger import money
from .t570_study import limits


def observe_usage(budget, value):
    """Lưu high-water riêng với mẫu cuối; caller lưu mẫu trước khi xử lý error_code.

    Không ghi/đối soát lại ledger, không bỏ unknown và không xoá lý do đã dừng.
    shop_delta giữ nghĩa bảo thủ khi chuyển trạng thái child → parent T5.70.
    """
    value = money(value)
    baseline = budget.shop_baseline
    if baseline is None:
        raise ValueError('usage_baseline_missing')
    previous = getattr(budget, 'shop_last_value', None)
    basis = 'last_sample' if previous is not None else 'restored_high_water'
    if previous is None:
        previous = baseline + budget.shop_delta
    delta = value - baseline
    budget.shop_delta = max(budget.shop_delta, delta)
    budget.shop_last_value = value
    return dict(baseline_vnd=str(baseline), previous_total_vnd=str(previous),
                comparison_basis=basis,
                final_total_vnd=str(value), final_delta_vnd=str(delta),
                max_seen_total_vnd=str(baseline + budget.shop_delta),
                max_seen_delta_vnd=str(budget.shop_delta),
                warnings=['usage_decreased'] if value < previous else [],
                error_code='usage_below_baseline' if delta < 0 else None)


class ExperimentBudget:
    def __init__(self, ledger, *, run_cap=2000, arm_cap=1000, study=None):
        self.ledger = ledger
        self.run_cap, self.arm_cap = money(run_cap), money(arm_cap)
        max_run,max_arm,self.arms=limits(study)
        self.study=study
        if not 0 < self.run_cap <= max_run or not 0 < self.arm_cap <= max_arm:
            raise ValueError('invalid_experiment_cap')
        self.day = ledger.day()
        self.reason = None
        self.admission_guard = None
        self.owners, self.inflight = {}, {}
        self.lock = asyncio.Lock()
        self.shop_baseline = None
        # High-water mark của cửa sổ; giảm usage không trả lại headroom.
        self.shop_delta = Decimal(0)
        self.shop_last_value = None
        # Usage tổng không xác nhận được request nào hấp thụ phần vượt ledger.
        # Giữ phần này suốt cửa sổ, không tự giải phóng bằng checkpoint mới.
        self.shop_excess_vnd = Decimal(0)
        self.usage_checkpoints = []
        self.checkpoint_ids = set()
        self.exposure_vnd = Decimal(0)  # High-water admission; không phải chi phí thực.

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
                for arm in self.arms}
        self.exposure_vnd = max(self.exposure_vnd, total + self.shop_excess_vnd,
                                self.shop_delta + extra)
        return self.exposure_vnd, arms, rows

    def checkpoint(self, snapshot):
        """Adapter usage phải xác nhận ngày/phạm vi; số gốc credit quy đổi trước khi gọi."""
        try:
            if snapshot['day'] != self.day or self.ledger.day() != self.day:
                raise ValueError('day_changed')
            if snapshot['scope'] != 'live-assistant-key':
                raise ValueError('usage_scope')
            value = money(snapshot['total_vnd'])
            _, _, rows = self.totals()
            if self.shop_baseline is None:
                if self.owners or self.inflight:
                    raise ValueError('baseline_after_requests')
                self.shop_baseline = value
            observed = observe_usage(self, value)
            self.usage_checkpoints.append(observed)
            if observed['error_code']:
                raise ValueError(observed['error_code'])
            # Dù pending/unknown chặn tiếp, mẫu vừa thấy vẫn thuộc max_seen.
            if self.inflight or any(r['status'] == 'reserved' for r in rows.values()):
                raise ValueError('checkpoint_pending')
            if any(r['status'] == 'unknown' for r in rows.values()):
                raise ValueError('unknown')
            total = sum((money(r['vnd']) for r in rows.values()), Decimal(0))
            if value - self.shop_baseline > total:
                # Shop có thể ghi tạm rồi hiệu chỉnh; chốt sai lệch ở mẫu cuối.
                # Admission vẫn tính max_seen, không lấy ledger thấp hơn để nới quỹ.
                observed['warnings'].append('shop_excess_unattributed')
            self.shop_excess_vnd = max(self.shop_excess_vnd, value - self.shop_baseline - total)
            # Floor = ledger hiện tại + phần vượt chưa có bằng chứng gán request.
            # Đánh dấu cohort đã đọc KHÔNG được xoá floor này khi shop đứng/giảm.
            self.checkpoint_ids = set(self.owners)
            observed['shop_excess_vnd'] = str(self.shop_excess_vnd)
            observed['exposure_vnd'] = str(self.totals()[0])
            if self.shop_delta >= self.run_cap:
                self.stop('shop_cap')
                raise ValueError('shop_cap')
        except (KeyError, TypeError, ValueError):
            self.stop('usage_checkpoint_failed')
            raise

    def arm(self, name):
        if name not in self.arms:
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
                if result == 'reserved':
                    # Ghim cả reservation trước khi caller có thể settle thấp hơn.
                    run.totals()
                else:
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

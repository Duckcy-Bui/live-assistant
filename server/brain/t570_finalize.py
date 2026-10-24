"""Kết thúc harness T5.70 qua cổng inject; chưa nối CLI, chưa chạy thật.

Không tự mở/tắt server, đọc key hay gọi HTTP. Controller do live binding sau này
cấp phải ngừng nhận lượt MỚI nhưng cho LLM/TTS đã nhận đọc/phát nốt.
"""
from decimal import Decimal
import math
import re

from .ledger import money
from .t570_budget import observe_usage
from .runner_t570 import drain_clean


# Chỉ các mã đóng được xuất; không serialize nội dung lỗi HTTP/key không tin cậy.
_USAGE_ERROR_CODES = frozenset({
    'day_changed', 'usage_invalid', 'usage_scope', 'usage_scope_mismatch',
    'usage_window_day_mismatch', 'usage_exchange_changed', 'usage_conversion_mismatch',
    'usage_timestamp_missing', 'usage_baseline_missing', 'usage_below_baseline',
    'usage_failed', 'usage_too_large', 'usage_already_failed_no_retry',
    'checkpoint_pending', 'unknown', 'baseline_after_requests', 'shop_cap',
    'shutdown_not_confirmed', 'key_changed', 'key_unavailable', 'key_invalid',
    'key_file_invalid',
})


def safe_error_code(exc):
    code = exc.args[0] if len(exc.args) == 1 else None
    if isinstance(code, str) and (code in _USAGE_ERROR_CODES or
            re.fullmatch(r'usage_http_[1-5][0-9]{2}', code)):
        return code
    return 'unexpected_error'


def settle_offsets(value):
    """Lịch GET sau shutdown phải nằm trong plan được GO, không tự chọn 30/120 s."""
    if not isinstance(value, (list, tuple)) or not value:
        raise ValueError('settle_schedule_missing')
    previous = -1
    result = []
    for offset in value:
        if (isinstance(offset, bool) or not isinstance(offset, (int, float)) or
                not math.isfinite(offset) or offset < 0 or offset <= previous):
            raise ValueError('settle_schedule_invalid')
        result.append(float(offset))
        previous = offset
    if result[0] != 0:
        raise ValueError('after_shutdown_snapshot_required')
    return tuple(result)


def validate_usage(sample, *, day, key_path, credit_to_vnd):
    """Chỉ lấy metadata an toàn từ adapter đã xác nhận đường key/ngày cửa sổ.

    day ở đây là ngày cửa sổ chạy theo ledger; không gọi nó là ngày hóa đơn shop.
    Endpoint usage là tổng cộng dồn của key, không phân ngày theo tham số GET.
    Adapter HTTP phải gắn metadata từ client/key cố định, không tin JSON shop để
    xác định scope/key_path. Không nhận hoặc lưu giá trị key trong cấu trúc này.
    """
    if not isinstance(sample, dict):
        raise ValueError('usage_invalid')
    if sample.get('scope') != 'live-assistant-key' or sample.get('key_path') != key_path:
        raise ValueError('usage_scope_mismatch')
    if sample.get('day') != day or sample.get('day_basis') != 'local_window_cumulative_key':
        raise ValueError('usage_window_day_mismatch')
    if money(sample.get('credit_to_vnd')) != money(credit_to_vnd):
        raise ValueError('usage_exchange_changed')
    cents = money(sample.get('total_usage_cents'))
    value = cents / Decimal(100) * money(credit_to_vnd)
    if money(sample.get('total_vnd')) != value:
        raise ValueError('usage_conversion_mismatch')
    at = sample.get('at')
    if not isinstance(at, str) or not at:
        raise ValueError('usage_timestamp_missing')
    return {k: sample[k] for k in ('at', 'scope', 'key_path', 'day', 'day_basis',
                                   'credit_to_vnd', 'total_usage_cents', 'total_vnd')}


class RunFinalizer:
    """Một lần kết thúc, không retry; artifact được save trước/sau từng bước.

    controller.stop_new_turns(): chỉ đóng đường tạo lượt mới, không cancel stream.
    controller.shutdown(): chỉ gọi sau drain sạch; trả {stopped: true} khi đã
    đóng listener/server của CHÍNH harness. Không kill tiến trình khác.
    driver.drain(): pending/reserved/engine/speech của mọi phiên thuộc run.
    usage(): đúng một GET, không retry; day/key/exchange đã xác nhận như trên.
    wait_until(offset): đợi mốc tính từ shutdown sạch, dùng timer inject.
    save(): lưu report do caller giữ; callback đồng bộ, lỗi ghi phải nổi ra ngoài.

    Nếu drain chưa sạch hoặc shutdown lỗi, không chụp usage như đã kết thúc và
    KHÔNG cấp lại slot. Bản live phải giữ controller sống để lead xử lý tiếp.
    """
    def __init__(self, *, budget, driver, controller, usage, wait_until, save,
                 key_path, credit_to_vnd, offsets):
        if key_path != '~/.config/shopaikey/live-assistant.key':
            raise ValueError('T570_single_key_only')
        self.budget, self.driver, self.controller = budget, driver, controller
        self.usage, self.wait_until, self.save = usage, wait_until, save
        self.key_path, self.credit_to_vnd = key_path, money(credit_to_vnd)
        if self.credit_to_vnd <= 0:
            raise ValueError('usage_exchange_invalid')
        self.offsets = settle_offsets(offsets)
        self.started = False

    async def finish(self, report):
        if self.started:
            raise ValueError('finalization_already_started')
        self.started = True
        state = report['financial_finalization'] = {
            'state': 'STOPPING_ADMISSION', 'snapshots': [], 'warnings': [],
            'may_release_slot': False, 'reconciled': False,
            'billing_window_complete': None,
        }
        self.save()
        phase = 'stop_new_turns'
        try:
            await self.controller.stop_new_turns()
            phase = 'drain'
            clean = state['drain'] = await self.driver.drain()
            self.save()
            if not drain_clean(clean):
                state.update(state='BLOCKED_DRAIN', reason='pending_or_reserved')
                self.budget.stop('finalization_pending')
                self.save()
                return state
            phase = 'shutdown'
            shutdown = state['shutdown'] = await self.controller.shutdown()
            if not isinstance(shutdown, dict) or shutdown.get('stopped') is not True:
                raise ValueError('shutdown_not_confirmed')
            state['state'] = 'POST_SHUTDOWN_USAGE'
            self.save()
            if self.budget.shop_baseline is None:
                raise ValueError('usage_baseline_missing')
            for offset in self.offsets:
                phase = 'settle_wait'
                await self.wait_until(offset)
                if self.budget.ledger.day() != self.budget.day:
                    raise ValueError('day_changed')
                phase = 'usage'
                sample = validate_usage(await self.usage(), day=self.budget.day,
                                        key_path=self.key_path, credit_to_vnd=self.credit_to_vnd)
                # Một GET đi qua nửa đêm cũng không được dùng để đối soát tiếp.
                if self.budget.ledger.day() != self.budget.day:
                    raise ValueError('day_changed')
                value = money(sample['total_vnd'])
                observed = observe_usage(self.budget, value)
                state['snapshots'].append({'offset_s': offset, **sample, **observed})
                state.update({k: observed[k] for k in ('baseline_vnd', 'final_total_vnd',
                    'final_delta_vnd', 'max_seen_total_vnd', 'max_seen_delta_vnd')})
                state['warnings'].extend(dict(code=code, offset_s=offset,
                    previous_total_vnd=observed['previous_total_vnd'], total_vnd=str(value),
                    comparison_basis=observed['comparison_basis'])
                    for code in observed['warnings'])
                # Mẫu giảm (kể cả dưới baseline) phải được lưu trước khi báo lỗi.
                self.save()
                if observed['error_code']:
                    raise ValueError(observed['error_code'])
                if self.budget.shop_delta >= self.budget.run_cap:
                    self.budget.stop('shop_cap')
                # Không dừng lịch settle vì usage giảm hoặc cap đã chạm.
                # Cap giữ đóng admission; mẫu cuối vẫn cần để đối soát.

            rows = self.budget.ledger.cost_snapshot(self.budget.owners)['requests']
            ledger = sum((money(row['vnd']) for row in rows.values()), Decimal(0))
            unknown = sum((money(row['vnd']) for row in rows.values()
                           if row['status'] in {'unknown', 'reserved'}), Decimal(0))
            unknown_count = sum(row['status'] in {'unknown', 'reserved'} for row in rows.values())
            delta = value - self.budget.shop_baseline
            error = ledger - delta
            arithmetic = abs(error) <= delta * Decimal('.10') if delta else ledger == 0
            # Hai snapshot bằng nhau chỉ là quan sát, KHÔNG chứng minh shop hết ghi trễ.
            state.update(state='SNAPSHOTS_COMPLETE', ledger_vnd=str(ledger),
                         shop_delta_vnd=str(delta), diff_vnd=str(error),
                         diff_pct=str(error / delta * 100) if delta else None,
                         unknown_count=unknown_count, unknown_vnd=str(unknown),
                         within_10pct_arithmetic=arithmetic,
                         run_error=self.budget.reason,
                         snapshots_equal=(len(state['snapshots']) >= 2 and
                             money(state['snapshots'][-2]['total_vnd']) == value),
                         eligible_for_reconciliation_review=(unknown_count == 0 and
                             arithmetic and self.budget.reason is None))
            # Không tự cấp slot/đánh dấu nghiệm thu: lead kiểm cửa sổ shop và cohort.
            self.save()
            return state
        except Exception as exc:
            self.budget.stop('finalization_error')
            state.update(state='BLOCKED_ERROR', error_phase=phase, error_type=type(exc).__name__,
                         error_code=safe_error_code(exc))
            # Không ghi str(exc): lỗi transport có thể chứa header/URL hoặc nội dung.
            self.save()
            return state

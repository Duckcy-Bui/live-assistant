"""Chờ readiness theo contract18/lead21:18; không warmup lại hoặc retry run."""
import asyncio

from .t570_startup import measurement_readiness


class ReadinessBlocked(ValueError):
    def __init__(self, reason, checks):
        super().__init__(reason)
        self.reason, self.checks = reason, checks


async def wait_readiness(fetch, *, clock=None, sleep=asyncio.sleep):
    clock = clock or asyncio.get_running_loop().time
    began = clock()
    checks = []

    async def read(path, deadline):
        remaining = deadline - clock()
        if remaining <= 0:
            raise ReadinessBlocked('readiness_timeout', checks)
        try:
            status, state = await asyncio.wait_for(fetch(path), remaining)
        except Exception:
            raise ReadinessBlocked('readiness_read_failed', checks) from None
        if clock() > deadline:
            raise ReadinessBlocked('readiness_timeout', checks)
        if not isinstance(state, dict):
            raise ReadinessBlocked('readiness_invalid', checks)
        checks.append({'path':path,'http_status':status,'elapsed_s':round(clock()-began,3)})
        return status, state

    ready_deadline = began + 180
    while True:
        status, state = await read('/ready', ready_deadline)
        if status == 200:
            if state.get('ready') is not True:
                raise ReadinessBlocked('ready_response_invalid', checks)
            break
        if status != 503:
            raise ReadinessBlocked('ready_http_error', checks)
        await sleep(min(1, max(0, ready_deadline-clock())))

    status, state = await read('/health', ready_deadline)
    if status != 200:
        raise ReadinessBlocked('health_http_error', checks)
    result = measurement_readiness(state)
    if result['ok']:
        return {**result, 'checks':checks}
    worker = state.get('vieneu') or {}
    if not isinstance(worker, dict) or worker.get('state') != 'restarting':
        raise ReadinessBlocked('voice_not_ready', checks)
    restart_deadline = clock()+30
    while clock() < restart_deadline:
        await sleep(min(1, max(0, restart_deadline-clock())))
        if clock() >= restart_deadline:
            break
        status, state = await read('/health', restart_deadline)
        if status != 200:
            raise ReadinessBlocked('health_http_error', checks)
        result = measurement_readiness(state)
        checks[-1].update(result)
        if result['ok']:
            return {**result, 'checks':checks}
        worker = state.get('vieneu') or {}
        if not isinstance(worker, dict) or worker.get('state') != 'restarting':
            raise ReadinessBlocked('voice_not_ready', checks)
    raise ReadinessBlocked('worker_restart_timeout', checks)

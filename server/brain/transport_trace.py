"""HTTP transport metadata only; never inspect httpcore trace info/exception.

connect_tcp includes DNS in the backend; DNS cannot be timed separately here.
response_headers.complete means parsed headers, not the first byte on the wire.
No inference of reuse from absent connection hooks (e.g. MockTransport).
"""
import math

PHASES = frozenset({'connect_tcp', 'tls', 'request_headers', 'request_body', 'response_headers'})
STATES = frozenset({'started', 'complete', 'failed'})
EVENTS = {
    f'{prefix}.{operation}.{state}': (phase, state)
    for prefix, operation, phase in (
        ('connection', 'connect_tcp', 'connect_tcp'),
        ('connection', 'start_tls', 'tls'),
        *((protocol, operation, phase) for protocol in ('http11', 'http2') for operation, phase in (
            ('send_request_headers', 'request_headers'),
            ('send_request_body', 'request_body'),
            ('receive_response_headers', 'response_headers'))),
    )
    for state in STATES
}


def safe_phase(value):
    """Closed schema at the engine/log boundary, including hostile fixture providers."""
    if not isinstance(value, dict): return None
    phase, state = value.get('phase'), value.get('phase_state')
    if not isinstance(phase, str) or phase not in PHASES or not isinstance(state, str) or state not in STATES:
        return None
    elapsed, duration = value.get('elapsed_ms'), value.get('phase_ms')
    def finite(v):
        try:return type(v) in (int, float) and math.isfinite(v) and 0 <= v <= 86_400_000
        except OverflowError:return False
    if not finite(elapsed) or (duration is not None and (not finite(duration) or duration > elapsed)):
        return None
    return dict(phase=phase, phase_state=state, elapsed_ms=elapsed, phase_ms=duration)


class TransportTrace:
    def __init__(self, callback, clock, start):
        self.callback, self.clock, self.start = callback, clock, start
        self.started, self.seen = {}, set()

    async def __call__(self, name, info):
        # info may hold request headers, key, host/IP, stream or exception: DO NOT READ.
        if not isinstance(name, str) or name not in EVENTS: return
        phase, state = EVENTS[name]
        if (phase, state) in self.seen: return  # bounded <= 15 events/attempt
        try:
            elapsed = (self.clock() - self.start) * 1000
            duration = None if state == 'started' or phase not in self.started else elapsed-self.started[phase]
            event = safe_phase(dict(phase=phase, phase_state=state, elapsed_ms=elapsed, phase_ms=duration))
            if event is None: return
            self.seen.add((phase, state))
            if state == 'started': self.started[phase] = elapsed
            self.callback(event)
        except Exception:
            # Diagnostic failure cannot cancel HTTP, drain, usage or settlement.
            pass

"""L-35: dòng tiền theo lượt, không lưu nội dung; ledger là nguồn tiền duy nhất."""
from dataclasses import dataclass
from decimal import Decimal


@dataclass
class CostRun:
    turn: int | None
    revision: int | None = None
    discarded: bool = False
    finished: bool = False
    model: str | None = None
    provider: str | None = None
    fallback_tried: bool = False


class TrackedGate:
    def __init__(self, gate, tracker, run, kind):
        self.gate, self.tracker, self.run, self.kind = gate, tracker, run, kind

    async def reserve(self, request_id, upper_vnd):
        # Ghi trước await: SQLite có thể commit ngay cả khi caller đã bị huỷ.
        self.tracker.register(request_id, self.run, self.kind)
        return await self.gate.reserve(request_id, upper_vnd)

    async def reserve_hedge(self, request_id, upper_vnd, *, on_deferred=None):
        self.tracker.register(request_id, self.run, self.kind)
        reserve = getattr(self.gate, 'reserve_hedge', None)
        if reserve is None: return await self.gate.reserve(request_id, upper_vnd)
        return await reserve(request_id, upper_vnd, on_deferred=on_deferred)

    def settle(self, *args): return self.gate.settle(*args)
    def mark_unknown(self, *args): return self.gate.mark_unknown(*args)
    def promote(self): return self.gate.promote()


class CostTracker:
    def __init__(self, ledger, request_ids, exchange, *, provider_metadata=False):
        self.ledger, self.request_ids = ledger, request_ids
        self.exchange = Decimal(str(exchange))
        self.provider_metadata = provider_metadata
        self.requests = {}
        self.turns = {}
        self.last_turn = None

    def touch(self, turn):
        if turn is not None:
            self.turns.setdefault(turn, {'completed': False, 'model': None})
            self.last_turn = turn

    def run(self, turn, revision=None):
        self.touch(turn)
        return CostRun(turn, revision)

    def register(self, rid, run, kind):
        self.request_ids.add(rid)
        self.requests.setdefault(rid, {'run': run, 'kind': kind})

    def trace(self, event):
        info = self.requests.get(event.get('attempt_id'))
        if info is None or info['kind'] != 'llm': return
        if event['type'] in {'attempt_start', 'attempt_end'}:
            info.update({k: event[k] for k in ('model', 'source', 'provider', 'usage', 'usage_basis', 'outcome') if k in event})
        if event['type'] == 'attempt_start' and event.get('provider') not in {None, 'shopaikey'}:
            info['run'].fallback_tried = True
        if event['type'] == 'attempt_selected':
            info['run'].model = event['model']
            info['run'].provider = event.get('provider')

    def voice(self, event):
        rid = event.get('tts_request_id')
        if not rid: return None
        info = self.requests.get(rid)
        if info is None:
            self.register(rid, self.run(event.get('turn_id')), 'tts')
            info = self.requests[rid]
        # Giữ mapping draft gốc; event đến sau khi draft khác đã mở không được chuyển lượt.
        if info['run'].turn is None and event.get('turn_id') is not None:
            info['run'].turn = event['turn_id']
        info.update({k: event[k] for k in ('engine', 'model', 'cost_status', 'vnd', 'billing_assumed') if k in event})
        return info['run'].turn

    def text_sent(self, event):
        info = self.requests.get(event.get('tts_request_id'))
        turn = info['run'].turn if info is not None else event.get('turn_id')
        if type(turn) is not int: return None
        self.touch(turn)
        self.turns[turn]['tts_text_sent'] = True
        return turn

    def promote(self, run):
        if not self.provider_metadata: return
        self.touch(run.turn)
        if run.turn is not None:
            self.turns[run.turn]['answer_run'] = run

    def answer_source(self, run):
        if not self.provider_metadata: return {}
        provider = run.provider if run is not None else None
        return {'provider': provider,
                'provider_is_fallback': None if provider is None else provider != 'shopaikey'}

    def turn_metadata(self, turn):
        if not self.provider_metadata: return {}
        # Gồm mọi revision; run quan sát có thể được gắn turn sau khi LLM xong.
        return {'fallback_tried': any(info['run'].turn == turn and info['run'].fallback_tried
                                      for info in self.requests.values())}

    def assistant_metadata(self, run):
        return {**{'answered_' + k: v for k, v in self.answer_source(run).items()},
                **self.turn_metadata(run.turn)}

    def finish(self, run, *, promoted):
        run.finished = True
        run.discarded = not promoted
        self.touch(run.turn)
        if run.turn is not None and promoted:
            self.promote(run)
            self.turns[run.turn].update(completed=True, model=run.model)

    def rows(self, ledger_rows, only=None):
        result = {}
        grouped = {}
        for rid, info in self.requests.items():
            turn = info['run'].turn
            if only is None or turn in only: grouped.setdefault(turn, []).append((rid, info))
        for turn, meta in self.turns.items():
            if only is not None and turn not in only: continue
            llm, tts, discarded = Decimal(0), Decimal(0), Decimal(0)
            attempts, engines, statuses, providers, tts_requests = [], {}, [], {}, []
            for rid, info in grouped.get(turn, ()):
                run = info['run']
                row = ledger_rows.get(rid)
                if row is None:
                    # Piper có thể báo 0đ mà không cần reserve; không suy đoán request thiếu event.
                    if info.get('kind') == 'tts' and info.get('vnd') == 0 and info.get('cost_status') == 'final':
                        row = {'vnd': 0, 'status': 'final'}
                    else:
                        continue  # reserve bị từ chối: không coi là HTTP tính tiền.
                amount = Decimal(str(row['vnd']))
                status = row['status']
                statuses.append(status)
                if run.discarded: discarded += amount
                if info['kind'] == 'llm':
                    llm += amount
                    provider = row.get('provider') or info.get('provider') or 'unknown'
                    bucket = providers.setdefault(provider, {'vnd': Decimal(0), 'requests': 0,
                                                             'estimated': False, 'unknown': False})
                    bucket['vnd'] += amount; bucket['requests'] += 1
                    bucket['estimated'] |= status == 'estimated'
                    bucket['unknown'] |= status in {'reserved', 'unknown'}
                    usage = info.get('usage')
                    attempts.append({'request_id': rid, 'model': info.get('model'), 'provider': provider,
                        'source': info.get('source'), 'revision': run.revision,
                        'input_tokens': (usage['input_tokens'] + usage.get('cache_read_tokens', 0) +
                                         usage.get('cache_write_tokens', 0)) if usage is not None else None,
                        'output_tokens': usage['output_tokens'] if usage is not None else None,
                        'usage_basis': info.get('usage_basis'), 'vnd': float(amount),
                        'cost_status': status, 'discarded': run.discarded})
                else:
                    tts += amount
                    name = info.get('engine') or 'unknown'
                    tts_requests.append({'request_id': rid, 'engine': name,
                                         'vnd': float(amount), 'cost_status': status})
                    bucket = engines.setdefault(name, {'vnd': Decimal(0), 'requests': 0, 'estimated': False, 'unknown': False})
                    bucket['vnd'] += amount; bucket['requests'] += 1
                    bucket['estimated'] |= status == 'estimated'
                    bucket['unknown'] |= status in {'reserved', 'unknown'}
            for bucket in engines.values():
                bucket['credit_usd'] = float(bucket['vnd'] / self.exchange)
                bucket['vnd'] = float(bucket['vnd'])
            for bucket in providers.values(): bucket['vnd'] = float(bucket['vnd'])
            total = llm + tts
            def tokens(key):
                return sum(a[key] for a in attempts) if all(a[key] is not None for a in attempts) else None
            result[turn] = {'turn': turn, 'completed': meta['completed'], 'llm_model': meta['model'],
                **self.answer_source(meta.get('answer_run')), **self.turn_metadata(turn),
                'tts_text_sent': meta.get('tts_text_sent', False),
                'models': list(dict.fromkeys(a['model'] for a in attempts if a['model'] is not None)),
                'input_tokens': tokens('input_tokens'), 'output_tokens': tokens('output_tokens'),
                'llm_attempts': attempts, 'llm_vnd': float(llm), 'llm_by_provider': providers,
                'tts_vnd': float(tts), 'tts_by_engine': engines, 'tts_requests': tts_requests,
                'discarded_vnd': float(discarded), 'total_vnd': float(total),
                'credit_usd': float(total / self.exchange), 'estimated': 'estimated' in statuses,
                'unknown': any(s in {'reserved', 'unknown'} for s in statuses)}
        return result

    def snapshot(self, *, turn=None, include_rows=False):
        daily = self.ledger.snapshot()
        costs = self.ledger.cost_snapshot(self.request_ids)
        selected = self.last_turn if turn is None else turn
        rows = self.rows(costs['requests'], only=None if include_rows else {selected})
        total = sum((Decimal(r['vnd']) for r in costs['requests'].values()), Decimal(0))
        message = {'type': 'cost', 'currency': 'VND', 'session': float(total),
            'today': daily['total_vnd'], 'day_cap': daily['cap_vnd'],
            'hour_rate': costs['hour_rate'], 'hour_window_s': 3600,
            'last': rows.get(selected),
            'unknown_vnd': daily['unknown_vnd'], 'includes_reservations': True,
            'credit_to_vnd': float(self.exchange),
            'includes_hedge': any(i.get('source') == 'hedge' for i in self.requests.values()),
            'includes_cancelled_drafts': any(i['run'].discarded for i in self.requests.values())}
        message['rows'] = list(rows.values()) if include_rows else None
        return message

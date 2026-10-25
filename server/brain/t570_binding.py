"""Factories cho harness T5.70; không tự mở server, tải model hay lấy key/giá."""
import asyncio
from copy import copy, deepcopy
from dataclasses import replace
from functools import partial

from .async_provider import AsyncProvider
from .t570_study import definition

from .runtime import RuntimeFactory
from .t570_plan import require_voice_hooks
from .t570_plan import canonical, digest
from .t570_tts_guard import TtsMeasurementGuard
from .stt_metadata import SttMeasurements
from .t570_provider_policy import ProviderFailures


class RuntimeBinding:
    def __init__(self, config, pricing, budget, catalogs, voice_factory, *, provider_factory=None,
                 health_reader=None, environment=None, study=None, key_reader=None, voice_condition_factory=None):
        self.config, self.budget, self.catalogs = config, budget, catalogs
        self.study=study
        self.settings=definition(study['id'])['conditions'] if study is not None else None
        if study is not None and (canonical(study)!=canonical(definition(study['id'])) or set(catalogs)!=set(self.settings)):
            raise ValueError('condition_manifest_changed')
        if self.settings and any(s['stt_hint_ms'] for s in self.settings.values()) and voice_condition_factory is None:
            raise ValueError('condition_voice_factory_required')
        self.voice_factories={}
        self.prefixes={}
        self.base_voice_factory = voice_factory
        self.active = None
        self.health_reader = health_reader
        self.environment = environment
        self.last_activity_mono = None
        self.gaps = []
        self.readiness_checks = []
        self.tts_guard = TtsMeasurementGuard(budget)
        self.provider_failures = ProviderFailures(budget)
        self.stt_measurements = SttMeasurements()
        self.voice_origins = {}
        self.sessions, self.speeches, self.events = [], {}, []
        self.payloads = []
        self.pricing_version = pricing.get('pricing_version')
        self.pricing_sha256 = digest(canonical(pricing))
        self.starts, self.ends = set(), set()
        self.factories = {}
        for arm in catalogs:
            selected_config=config
            if self.settings is None:
                kwargs = {} if provider_factory is None else {'provider_factory':provider_factory}
            else:
                setting=self.settings[arm]
                brain=deepcopy(config.brain);brain['cache_system_prompt']=setting['cache_system_prompt']
                if 'max_output_tokens' in setting:
                    cap=setting['max_output_tokens']
                    brain['policy']={**brain.get('policy',{}),'max_output_tokens':cap}
                    selected_config=replace(config,brain=brain,policy=replace(config.policy,max_output_tokens=cap))
                else:
                    selected_config=replace(config,brain=brain)
                prefixes=tuple(p.system_prompt for p in catalogs[arm].profiles.values()) if setting['cache_system_prompt'] else ()
                self.prefixes[arm]=prefixes
                # Inject the B prefix BEFORE provider construction. No key read here.
                if provider_factory is None:
                    if not callable(key_reader):raise ValueError('condition_pinned_key_required')
                    create=partial(AsyncProvider,key_reader=key_reader,key_path=brain['key_path'],
                        model_requests=brain.get('model_requests',{}),model_key_paths=brain['model_key_paths'],
                        system_cache_prefixes=prefixes)
                else:
                    create=partial(provider_factory,system_cache_prefixes=prefixes)
                kwargs={'provider_factory':create}
                self.voice_factories[arm]=(voice_condition_factory(setting['stt_hint_ms'])
                    if voice_condition_factory is not None else voice_factory)
            factory = RuntimeFactory(selected_config, pricing, ledger=budget.arm(arm), trace=lambda event: None, **kwargs)
            factory.catalog = catalogs[arm]  # B chỉ ở RAM, không sửa profiles main.
            self.factories[arm] = factory

    async def select(self, pair, arm, catalog, ledger, collector):
        if any(brain.engine.pending for brain, _ in self.sessions):
            raise ValueError('previous_arm_still_active')
        if any(not task.done() for task in self.speeches.values()):
            raise ValueError('previous_speech_still_active')
        if catalog is not self.catalogs[arm] or ledger.arm != arm:
            raise ValueError('arm_binding_mismatch')
        self.active = None
        self.tts_guard.check_complete('before_pair')
        if self.budget.reason:
            raise ValueError('measurement_stopped')
        from .t570_startup import measurement_readiness
        try:
            health = await asyncio.to_thread(self.health_reader)
            readiness = measurement_readiness(health)
        except Exception:
            readiness = {'ok':False, 'why':['health_read_error']}
        self.readiness_checks.append({'pair':pair.get('pair'), 'case_id':pair['case_id'],
                                      'arm':arm, **readiness})
        if not readiness['ok']:
            self.budget.stop('voice_not_ready_before_pair')
            raise ValueError('voice_not_ready_before_pair')
        if self.environment is not None:
            try:
                await self.environment.check('before_pair',health)
            except Exception:
                self.budget.stop('environment_not_clean')
                raise
        if self.budget.reason:
            raise ValueError('measurement_stopped')
        now = asyncio.get_running_loop().time()
        self.gaps.append({'pair':pair.get('pair'),'arm':arm,'case_id':pair['case_id'],
                          'gap_s':None if self.last_activity_mono is None else now-self.last_activity_mono})
        self.active = (pair, arm, collector)

    def voice_factory(self, hooks):
        from server.voice.textnorm import SentenceSplitter
        from server.voice.speaker import SpeechStream
        if self.active is None:
            raise ValueError('no_arm_selected')
        pair, arm, _ = self.active
        origin = dict(pair=pair.get('pair'), case_id=pair['case_id'], arm=arm, session_id=None)
        old_emit = hooks.emit
        async def emit(event):
            self.last_activity_mono = asyncio.get_running_loop().time()
            # Trước app lọc event khi phiên đã dừng: tiền/notice muộn vẫn được nhìn thấy.
            self.tts_guard.observe(event, origin)
            self.stt_measurements.observe(event, origin)
            await old_emit(event)
        owned_hooks = copy(hooks)
        owned_hooks.emit = emit
        voice = self.voice_factories.get(arm,self.base_voice_factory)(owned_hooks)
        if self.settings is not None:
            expected=self.settings[arm]['stt_hint_ms']
            if (voice.session.cfg.vad.stt_hint_ms!=expected or voice.session.cfg.stt.shared_lock is not False):
                self.budget.stop('condition_voice_mismatch')
                raise ValueError('condition_voice_mismatch')
        self.voice_origins[id(voice)] = origin
        require_voice_hooks(SentenceSplitter, SpeechStream, voice.session)
        voice.session.speech_telemetry = self.active[2]
        return voice

    def brain_factory(self, ctx, voice):
        if self.active is None:
            raise ValueError('no_arm_selected')
        pair, arm, collector = self.active
        origin = self.voice_origins.setdefault(id(voice), dict(
            pair=pair.get('pair'),case_id=pair['case_id'],arm=arm))
        origin['session_id'] = ctx.id
        brain = self.factories[arm](ctx, voice)
        selected = {}
        stream_runs = {}
        request_tasks = {}
        opening_run = None
        old_trace = brain.engine.trace
        def trace(event):
            self.last_activity_mono = asyncio.get_running_loop().time()
            rid = event.get('attempt_id')
            info = brain.costs.requests.get(rid)
            run = info['run'] if info else None
            if event['type'] == 'attempt_start':
                self.starts.add(rid)
                request_tasks[asyncio.current_task()] = rid
            if event['type'] == 'attempt_end':
                self.ends.add(rid)
                request_tasks.pop(asyncio.current_task(), None)
            if event['type'] == 'attempt_selected' and run is not None: selected[id(run)] = rid
            self.events.append({**event, 'arm':arm, 'case_id':pair['case_id'], 'session_id':ctx.id,
                                'turn':run.turn if run else None, 'revision':run.revision if run else None})
            if event['type'] == 'final_audio_timeout': self.budget.stop('final_audio_timeout')
            old_trace(event)
        brain.engine.trace = trace
        # Chỉ hash tham số fixture trước khi trả NGUYÊN generator của provider.
        # Không bọc yield/finally: vòng đời stream/drain vẫn do engine quản lý.
        def instrument(method):
            def call(model, prompt, **kwargs):
                rid = request_tasks.get(asyncio.current_task())
                if rid is None:
                    self.budget.stop('payload_request_unbound')
                    raise ValueError('payload_request_unbound')
                prefix=None
                if self.settings is not None and self.settings[arm]['cache_system_prompt']:
                    system=kwargs.get('system','')
                    prefix=max((p for p in self.prefixes[arm] if system==p or system.startswith(p+'\n\n')),key=len,default=None)
                    if prefix is None:
                        self.budget.stop('condition_cache_prefix_missing')
                        raise ValueError('condition_cache_prefix_missing')
                if self.settings is not None and 'max_output_tokens' in self.settings[arm]:
                    if kwargs.get('max_tokens')!=self.settings[arm]['max_output_tokens']:
                        self.budget.stop('condition_output_cap_mismatch')
                        raise ValueError('condition_output_cap_mismatch')
                image = kwargs.get('image')
                self.payloads.append(dict(attempt_id=rid,arm=arm,case_id=pair['case_id'],session_id=ctx.id,
                    model=model,max_tokens=kwargs.get('max_tokens'),
                    system_sha256=digest(kwargs.get('system','').encode()),
                    prompt_sha256=digest(prompt.encode()),
                    image_sha256=None if image is None else digest(image),
                    history_sha256=digest(canonical(kwargs.get('history',()))),
                    pricing_version=self.pricing_version,pricing_sha256=self.pricing_sha256))
                if self.settings is not None:
                    self.payloads[-1].update(condition=arm,cache_system_prompt=self.settings[arm]['cache_system_prompt'],
                        cache_prefix_sha256=digest(prefix.encode()) if prefix else None,
                        cache_prefix_bytes=len(prefix.encode()) if prefix else 0,
                        stt_hint_ms=self.settings[arm]['stt_hint_ms'])
                return method(model,prompt,**kwargs)
            return call
        provider = brain.engine.provider
        if self.settings is not None and tuple(getattr(provider,'system_cache_prefixes',()))!=self.prefixes[arm]:
            self.budget.stop('condition_provider_prefix_mismatch')
            raise ValueError('condition_provider_prefix_mismatch')
        for method_name in ('stream','stream_with_deadlines'):
            method = getattr(provider,method_name,None)
            if callable(method): setattr(provider,method_name,instrument(method))
        old_session_trace = brain.trace
        def session_trace(event):
            if event['type'] == 'final_audio_timeout': self.budget.stop('final_audio_timeout')
            old_session_trace(event)
        brain.trace = session_trace
        def telemetry(event):
            if event['ev'] == 'stream_start':
                stream_runs[event['stream_id']] = opening_run
            run = stream_runs.get(event['stream_id'])
            collector({**event, 'session_id':ctx.id, 'winner_attempt_id':selected.get(id(run)),
                       'revision':run.revision if run else None})
        voice.session.speech_telemetry = telemetry
        old_speak = voice.speak
        def speak(*args, **kwargs):
            nonlocal opening_run
            opening_run = getattr(kwargs.get('budget'), 'run', None)
            try:
                stream = old_speak(*args, **kwargs)
                self.speeches[stream] = asyncio.create_task(stream.done())
                return stream
            finally:
                opening_run = None
        voice.speak = speak
        old_send = ctx.send
        async def send(msg):
            self.tts_guard.observe(msg, origin)
            if msg.get('type') == 'notice':
                if msg.get('code') == 'provider_error':
                    draft = brain.draft
                    self.provider_failures.observe(origin,
                        draft.event.get('turn') if draft is not None else None,
                        draft.error if draft is not None else None)
                elif msg.get('code') == 'llm_drain_incomplete':
                    self.budget.stop(msg['code'])
            await old_send(msg)
        ctx.send = send
        self.sessions.append((brain, voice))
        return brain

    async def drain(self, timeout_s=120):
        """Poll trạng thái, không timeout/cancel task HTTP hoặc TTS đang thu."""
        deadline = asyncio.get_running_loop().time() + timeout_s
        while True:
            for _, voice in self.sessions:
                stream = voice.session.stream
                if stream is not None and stream not in self.speeches:
                    self.speeches[stream] = asyncio.create_task(stream.done())
            rows = self.budget.ledger.cost_snapshot(self.budget.owners)['requests']
            pending = self.starts - self.ends
            reserved = [r for r in rows.values() if r['status'] == 'reserved']
            active = any(brain.engine.pending for brain, _ in self.sessions)
            # STT/callback đã nhận có thể chưa tạo attempt_start. Không chụp sạch
            # chỉ vì engine và sổ tiền đang rỗng trong khe này.
            draft_pending = any(getattr(brain, 'draft', None) is not None and
                not brain.draft.task.done() for brain, _ in self.sessions)
            voice_pending = any(
                any(not task.done() for task in getattr(voice.session, '_tasks', ())) or
                getattr(voice.session, 'state', 'idle') in {'user_speaking', 'thinking', 'speaking'}
                for _, voice in self.sessions)
            speech_pending = any(not task.done() for task in self.speeches.values())
            if not pending and not reserved and not active and not speech_pending and not draft_pending and not voice_pending:
                self.tts_guard.check_complete('drain_clean')
                break
            if asyncio.get_running_loop().time() >= deadline:
                self.budget.stop('drain_deadline')
                break
            await asyncio.sleep(.02)
        for task in self.speeches.values():
            if task.done() and not task.cancelled() and task.exception():
                self.budget.stop('speech_completion_error')
        return {'pending_ids':sorted(pending), 'reserved_count':len(reserved),
                'reserved_vnd':sum(float(r['vnd']) for r in reserved),
                'engine_pending':active, 'speech_pending':speech_pending,
                'draft_pending':draft_pending, 'voice_pending':voice_pending}

    def validate_fixture(self, row):
        pair, arm, collector = self.active
        if self.tts_guard.invalid(row):
            return 'tts_measurement_invalid'
        if row.get('id') != pair['case_id'] or row.get('mode') != pair['mode']:
            return 'case_binding_mismatch'
        if row.get('model') != self.config.policy.light_model:
            return 'unexpected_model'
        sid, turn = row.get('session_id'), row.get('turn')
        events = [e for e in collector.rows if e.get('session_id') == sid and e.get('turn_id') == turn]
        if not all(any(e['ev'] == kind for e in events) for kind in ('delta','cut','segment','end')):
            return 'fixture_telemetry_incomplete'
        return None

"""Entrypoint thư viện WS T5.70. CLI qua GO JSON/SHA; test inject mọi I/O ngoài.

    EntryPorts.fixture(...) chỉ dành test. Không có --run/--allow-live ở đây.
    Giá ghim raw/binding; một GET public trước key/voice, không tự đổi snapshot.
"""
import asyncio
from contextlib import closing
from dataclasses import dataclass
from decimal import Decimal
import importlib.util
from pathlib import Path
import secrets
import sqlite3

import httpx

from .async_provider import AsyncProvider
from .bench_t478 import Journal, now
from .ledger import money
from .config import load_config
from .runner_t570 import QACaseDriver, execute
from .t570_binding import RuntimeBinding
from .t570_budget import ExperimentBudget
from .t570_study import validate_study, conditions, warmups
from .t570_controller import HarnessController, private_qa_api, uvicorn_server
from .t570_finalize import RunFinalizer, settle_offsets
from .t570_provider_policy import POLICY as PROVIDER_ERROR_POLICY
from .t570_plan import canonical, digest, verify_pins
from .t570_slot import RunSlot
from .t570_startup import prepare_real_voice, measurement_readiness, tts_privacy_fields, VoiceStartupError, harness_config, HARNESS_TTS_OVERRIDE, HARNESS_FEATURE_OVERRIDE, HARNESS_LLM_OVERRIDE
from .t570_readiness import wait_readiness, ReadinessBlocked
from .t570_environment import EnvironmentGuard, probe_environment
from .t570_usage import PinnedKey, ShopUsage, KEY_PATH
from .t570_pricing import (price_fields, verify_price_plan, artifact_paths, create_fence,
                           verify_parent_fence, verify_inherited_price, check_live_price, run_paths)

LIVE_ENTRYPOINT_ENABLED = True
SHARED_SLOT = 'data/api-run-slot.json'
APPROVED_SETTLE_S = [0,30,120]


def execution_plan(plan, *, port, settle_s, pricing, pricing_raw, config, output, fence):
    """Tham số phải được lead GO theo SHA mới; không tự điền lịch settle."""
    if type(port) is not int or not 1024 <= port <= 65535 or port == 8770:
        raise ValueError('dedicated_port_required')
    result = {k:v for k,v in plan.items() if k != 'sha256'}
    result['run_paths'] = run_paths(config.root, output, fence)
    result['execution'] = dict(port=port, settle_s=list(settle_offsets(settle_s)),
        **price_fields(config, pricing_raw, pricing), day_basis='local_window_cumulative_key',
        shared_slot=SHARED_SLOT)
    result['sha256'] = digest(canonical(result))
    return result


def ledger_admission(ledger):
    """Reserved mọi ngày đều chặn startup; unknown cũ vẫn nằm trong tiền ngày."""
    with closing(sqlite3.connect(ledger.path.resolve().as_uri() + '?mode=ro', uri=True)) as conn:
        pending = conn.execute("SELECT count(*) FROM requests WHERE status='reserved'").fetchone()[0]
        rows = conn.execute('SELECT amount FROM requests WHERE day=?', (ledger.day(),)).fetchall()
    return dict(reserved_count=pending,
        remaining=ledger.cap - sum((money(row[0]) for row in rows), Decimal(0)))


@dataclass
class EntryPorts:
    prepare_voice: object = prepare_real_voice
    server_factory: object = uvicorn_server
    connect: object = None
    usage_transport: object = None
    key_reader: object = None
    provider_factory: object = None
    environment_probe: object = probe_environment
    readiness_waiter: object = wait_readiness
    pricing_transport: object = None
    fixture_mode: bool = False

    def validate(self):
        if not self.fixture_mode:
            if not LIVE_ENTRYPOINT_ENABLED:
                raise ValueError('live_entrypoint_closed_pending_review_GO')
            return
        if (self.prepare_voice is prepare_real_voice or self.server_factory is uvicorn_server or
                self.environment_probe is probe_environment or
                not all(callable(x) for x in (self.connect,self.key_reader,self.provider_factory)) or
                not isinstance(self.usage_transport,httpx.MockTransport) or
                not isinstance(self.pricing_transport,httpx.MockTransport)):
            raise ValueError('fixture_requires_all_external_ports_fake')


class WSExperiment:
    """Một instance/một lần chạy; giữ handles khi BLOCKED để caller xử lý.

    Không có finally tự hủy task/stream hoặc trả slot. Riêng voice chưa sẵn
    sàng trước server thì đóng supervisor của mình và ghi kết quả vào journal. Startup và
    kết thúc dùng journal riêng; report execute vẫn giữ 60 đích/8 prelude UNRUN
    nếu bị chặn. Các lỗi chỉ ghi type/phase, không ghi nội dung ngoại lệ.
    """
    def __init__(self, config, pricing, plan, catalogs, ledger, *, ports=None, pricing_raw=None):
        self.config,self.pricing,self.plan,self.catalogs,self.ledger=config,pricing,plan,catalogs,ledger
        self.ports=ports or EntryPorts()
        self.pricing_raw=pricing_raw
        self.slot=self.voice=self.binding=self.controller=self.startup=None
        self.environment=EnvironmentGuard(self.ports.environment_probe)
        self.started=False
        self.budget=None
        self.admission_guard=None
        self.stop_requested=False

    async def request_stop(self):
        self.stop_requested=True
        if self.budget is not None:self.budget.stop('parent_stop_requested')
        if self.controller and self.controller.gate:await self.controller.stop_new_turns()

    async def run(self, *, output, go_ref, expected_plan, clean_before, inherited_slot=None,
                  defer_settle=False, approval=None, fence=None, inherited_pricing=None):
        self.ports.validate()  # trước mkdir, DB/key/network/model
        if self.started: raise ValueError('experiment_already_started')
        self.started=True
        plan=self.plan
        if (not go_ref.strip() or expected_plan != plan.get('sha256') or
                expected_plan != digest(canonical({k:v for k,v in plan.items() if k!='sha256'}))):
            raise ValueError('GO_or_plan_mismatch')
        study=validate_study(plan)
        settings=conditions(plan)
        if set(self.catalogs)!=set(settings):raise ValueError('condition_catalogs_changed')
        if study is not None:
            actual={a:{k:digest(p.system_prompt.encode()) for k,p in cat.profiles.items()}
                    for a,cat in self.catalogs.items()}
            if actual!=plan['catalogs']:raise ValueError('condition_catalogs_changed')
        verify_pins(self.config.root,plan)
        if not self.ports.fixture_mode and load_config(self.config.path) != self.config:
            raise ValueError('config_object_differs_from_pinned_file')
        execution=plan.get('execution',{})
        if (execution.get('day_basis') != 'local_window_cumulative_key' or
                execution.get('shared_slot') != SHARED_SLOT):
            raise ValueError('execution_plan_missing_or_changed')
        verify_price_plan(self.config, plan, self.pricing_raw, self.pricing)
        offsets=settle_offsets(execution.get('settle_s'))
        if plan.get('harness_tts_override') != HARNESS_TTS_OVERRIDE:
            raise ValueError('harness_tts_override_not_pinned')
        if canonical(plan.get('harness_feature_override')) != canonical(HARNESS_FEATURE_OVERRIDE):
            raise ValueError('harness_feature_override_not_pinned')
        if canonical(plan.get('harness_llm_override')) != canonical(HARNESS_LLM_OVERRIDE):
            raise ValueError('harness_llm_override_not_pinned')
        history={'mode':'product_unchanged','max_history_turns':self.config.session_policy.max_history_turns,
                 'max_context_chars':self.config.session_policy.max_context_chars}
        if canonical(plan.get('history_policy')) != canonical(history):
            raise ValueError('history_policy_not_pinned')
        if canonical(plan.get('provider_error_policy')) != canonical(PROVIDER_ERROR_POLICY):
            raise ValueError('provider_error_policy_not_pinned')
        effective_config=harness_config(self.config)
        if study is not None:
            from copy import deepcopy
            from dataclasses import replace
            voice=deepcopy(effective_config.voice)
            voice['vad']={**voice.get('vad',{}),'stt_hint_ms':0}
            voice['stt']={**voice.get('stt',{}),'shared_lock':False}
            if voice['vad'].get('early_stt_ms',450)!=450:raise ValueError('early_stt_changed')
            effective_config=replace(effective_config,voice=voice)
        if (effective_config.policy.hedge_enabled is not False or
                effective_config.brain.get('policy',{}).get('hedge_enabled') is not False or
                any(getattr(effective_config.session_policy,n)!=history[n]
                    for n in ('max_context_chars','max_history_turns'))):
            raise ValueError('harness_llm_or_history_policy_changed')
        if not self.ports.fixture_mode:
            if list(offsets)!=APPROVED_SETTLE_S or not defer_settle:
                raise ValueError('live_requires_parent_finalization')
            from .t570_approval import ApprovalFile
            if not isinstance(approval,ApprovalFile):raise ValueError('GO_file_required')
            grant=approval.verify(plan,self.ledger.day())
            if grant['go_ref']!=go_ref:raise ValueError('GO_ref_mismatch')
        if (any(getattr(effective_config.session_policy,name) is not False or
                    effective_config.brain.get('policy',{}).get(name) is not False
                    for name in HARNESS_FEATURE_OVERRIDE) or
                self.config.brain['key_path'] != KEY_PATH or self.config.tts['key_path'] != KEY_PATH or
                any(path != KEY_PATH for path in self.config.brain['model_key_paths'].values())):
            raise ValueError('measurement_features_or_key_changed')
        if not self.ports.fixture_mode and self.ledger.path.resolve()!=Path(self.config.cost['ledger_path']).resolve():
            raise ValueError('shared_ledger_required')
        if self.ledger.cap != money(self.config.cost['daily_vnd']) or self.ledger.cap > 20000:
            raise ValueError('daily_cap_changed')
        output,fence=artifact_paths(self.config, plan, output, fence, child=inherited_slot is not None)
        if inherited_slot is not None:
            verify_parent_fence(fence, plan, inherited_slot, go_ref)
            verify_inherited_price(plan, inherited_pricing)
        data=Path(self.config.main_root)/'data'
        if data.is_symlink():
            raise ValueError('shared_data_symlink')
        data.mkdir(mode=0o700,parents=True,exist_ok=True)
        state={'task':'T5.70','state':'PREFLIGHT','plan_sha256':expected_plan,
               'go_ref':go_ref,'at':now(),'slot_released':False}
        self.startup=Journal(output.with_name(output.name+'.startup.json'),state)
        phase='slot'
        server_start_attempted=False
        budget=ExperimentBudget(self.ledger,run_cap=plan['max_run_vnd'],arm_cap=plan['max_arm_vnd'],study=study)
        self.budget=budget
        budget.admission_guard=self.admission_guard
        if self.stop_requested:budget.stop('parent_stop_requested')
        try:
            admission=ledger_admission(self.ledger)
            self.slot=inherited_slot or RunSlot(Path(self.config.main_root)/SHARED_SLOT,day=self.ledger.day)
            if inherited_slot is None:
                state['slot']=self.slot.acquire(go_ref=go_ref,plan_sha256=expected_plan,
                    port=execution['port'],ledger_day=budget.day,
                    clean_before=(clean_before is True and admission['reserved_count']==0),
                    daily_remaining_vnd=admission['remaining'],max_run_vnd=budget.run_cap,study=study)
            else:
                self.slot.require()
                if (self.slot.record['plan_sha256']!=expected_plan or self.slot.record['go_ref']!=go_ref
                        or admission['reserved_count'] or self.slot.record['pid']==__import__('os').getpid()):
                    raise ValueError('inherited_slot_invalid')
                state['slot']={k:v for k,v in self.slot.record.items() if k!='owner'}
            self.startup.save()
            # Trước khi warmup cũng phải có fence bền, không startup lại sau lỗi.
            runtime=data/('t570-'+expected_plan[:12])
            runtime.mkdir(mode=0o700,exist_ok=False)
            state['environment_checks']=self.environment.checks
            await self.environment.check('before_startup')
            phase='pricing';state['pricing_gate']={};self.startup.save()
            if inherited_slot is None:
                create_fence(fence, plan, go_ref)
                self.pricing=await check_live_price(self.config, plan, self.slot, state['pricing_gate'],
                                                   transport=self.ports.pricing_transport)
            else:
                state['pricing_gate']={**inherited_pricing,'pricing_binding':execution['pricing_binding']}
            self.startup.save()
            reader=self.ports.key_reader or PinnedKey(self.slot)
            phase='voice_startup';state['state']='VOICE_STARTUP';self.startup.save()
            self.voice=await self.ports.prepare_voice(effective_config,reader,runtime)
            health=await asyncio.to_thread(self.voice.health)
            self.voice.readiness=measurement_readiness(health)
            state['voice_readiness']=self.voice.readiness
            self.startup.save()
            if not self.voice.readiness['ok'] and (health.get('vieneu') or {}).get('state')!='restarting':
                raise ValueError('voice_not_ready')
            self.slot.require()
            provider_factory=self.ports.provider_factory
            if study is None and provider_factory is None:
                provider_factory=lambda: AsyncProvider(key_reader=reader,
                    model_requests=self.config.brain.get('model_requests',{}),
                    model_key_paths=self.config.brain['model_key_paths'])
            self.binding=RuntimeBinding(effective_config,self.pricing,budget,self.catalogs,
                self.voice.factory,provider_factory=provider_factory,health_reader=self.voice.health,
                environment=self.environment,study=plan.get('study'),key_reader=reader,
                voice_condition_factory=getattr(self.voice,'condition_factory',None))
            from server.app.ws import AppConfig, create_app
            cfg=AppConfig(port=execution['port'],health=self.voice.health,
                fixtures_dir=None,web_dir=None,session_ttl_s=600,
                privacy={'llm':'ShopAIKey (Claude)',**tts_privacy_fields(effective_config)},
                features={'barge_in':not self.config.voice.get('half_duplex',True),
                          'end_of_turn_ms':self.config.voice.get('end_of_turn_silence_ms',5000)},
                settings_defaults={'tts_voice':None,'voice_commands':False,
                                   'light_model':self.config.policy.light_model})
            cfg.frame={**cfg.frame,'jpeg_quality':.9,'max_edge':1280}
            def app_factory():
                return create_app(cfg,self.binding.voice_factory,self.binding.brain_factory)
            self.controller=HarnessController(slot=self.slot,app_factory=app_factory,
                driver=self.binding,server_factory=self.ports.server_factory)
            # Server shutdown chỉ xong sau khi supervisor của harness đã dừng.
            server_shutdown=self.controller.shutdown
            async def shutdown():
                result=await server_shutdown()
                if result.get('stopped') is True:
                    closed=await self.voice.close()
                    if not isinstance(closed,dict) or closed.get('stopped') is not True:
                        return {'stopped':False,'reason':'voice_shutdown_unconfirmed'}
                    self.controller.shutdown_mono=asyncio.get_running_loop().time()
                return result
            self.controller.shutdown=shutdown
            phase='server_startup';state['state']='SERVER_STARTUP';self.startup.save()
            server_start_attempted=True  # Sau đây có thể có ASGI/task, không tự stop worker khi lỗi.
            await self.controller.start(plan_sha256=expected_plan)
            await self.controller.stop_new_turns()
            phase='readiness_wait'
            transport=httpx.ASGITransport(app=self.controller.gate) if self.ports.fixture_mode else None
            async def fetch(path):return await self.controller.readiness_get(path,transport=transport)
            readiness=await self.ports.readiness_waiter(fetch)
            self.voice.readiness=readiness
            state['voice_readiness_after_server']=readiness
            self.startup.save()
            if not readiness['ok']: raise ValueError('voice_readiness_lost')
            self.slot.require()
            self.controller.gate.accepting=True
            phase='ws_binding'
            from websockets.asyncio.client import connect
            api=private_qa_api(self.config.root/'bench/live_selftest.py',controller=self.controller,
                               connect=self.ports.connect or connect)
            spec=importlib.util.spec_from_file_location('_t570_limits_'+secrets.token_hex(8),
                                                       self.config.root/'bench/limits_selftest.py')
            limits=importlib.util.module_from_spec(spec);spec.loader.exec_module(limits)
            audio_turns=warmups(plan)+list(plan['pairs'])
            audio=api.preload_audio([(p['case_id'],p['mode']) for p in audio_turns],'coral')
            driver=QACaseDriver(api,limits,self.binding,audio)
            driver.offline_fixture=self.ports.fixture_mode
            driver.approval_verified=not self.ports.fixture_mode
            usage=ShopUsage(slot=self.slot,key_reader=reader,day=self.ledger.day,
                credit_to_vnd=self.config.cost['credit_to_vnd'],transport=self.ports.usage_transport)
            phase='execute';state['state']='EXECUTING';self.startup.save()
            report=await execute(plan,self.catalogs,budget,driver,usage,output=output,
                fence=runtime/'execute.started.json',expected_plan=expected_plan,go_ref=go_ref)
            report['pricing_gate']=dict(state['pricing_gate'])
            journal=Journal.__new__(Journal);journal.path=output;journal.data=report
            if defer_settle:
                await self.controller.stop_new_turns()
                report['child_shutdown']=await self.controller.shutdown()
                # Cost/settle muộn trong shutdown phải theo con sang cha.
                report['ledger_requests']=self.ledger.cost_snapshot(budget.owners)['requests']
                report['budget_state']={'day':budget.day,'owners':dict(budget.owners),
                    'shop_baseline':None if budget.shop_baseline is None else str(budget.shop_baseline),
                    'shop_delta':str(budget.shop_delta),'reason':budget.reason}
                report['financial_finalization']='PENDING_PARENT_EXIT_GPU_SOCKET_CHECK'
                report['environment_checks']=self.environment.checks
                journal.save()
                state['state']='CHILD_STOPPED' if report['child_shutdown'].get('stopped') else 'BLOCKED'
                self.startup.save()
                return report
            phase='finalization'
            finalizer=RunFinalizer(budget=budget,driver=driver,controller=self.controller,
                usage=usage,wait_until=self.controller.wait_until,save=journal.save,
                key_path=KEY_PATH,credit_to_vnd=self.config.cost['credit_to_vnd'],offsets=offsets)
            state['finalization']=await finalizer.finish(report)
            state['state']='FINISHED' if state['finalization']['state']=='SNAPSHOTS_COMPLETE' else 'BLOCKED'
            self.startup.save()
            return report
        except Exception as exc:
            if isinstance(exc,ReadinessBlocked):
                state['readiness_wait']={'ok':False,'why':[exc.reason],'checks':exc.checks}
            if not server_start_attempted:
                if isinstance(exc, VoiceStartupError):
                    state['voice_close']={'phase':'before_server','requested':True,**exc.cleanup}
                    state['voice_startup_error_type']=exc.error_type
                elif self.voice is not None:
                    state['voice_close']={'stopped':False,'phase':'before_server','requested':True}
                    self.startup.save()
                    try:
                        closed=await self.voice.close()
                        state['voice_close']['stopped']=isinstance(closed,dict) and closed.get('stopped') is True
                    except Exception as close_exc:
                        state['voice_close']['error_type']=type(close_exc).__name__
            elif phase=='readiness_wait' and self.binding is not None and not self.binding.sessions:
                # Chưa cho WS nào vào: chỉ dọn startup OWNED, không có stream để hủy.
                await self.controller.stop_new_turns()
                state['voice_close']=await self.controller.shutdown()
            if self.controller and self.controller.gate:
                await self.controller.stop_new_turns()
            budget.stop('entrypoint_error')
            state.update(state='BLOCKED',error_phase=phase,error_type=type(exc).__name__)
            self.startup.save()
            return {'state':'BLOCKED','startup':state}

"""Điều phối quan sát ưu tiên thấp. Không stream JSON ra UI/TTS, không tạo user turn giả."""
import asyncio
from dataclasses import dataclass, replace
import hashlib
import json
import math
from uuid import uuid4

from .observe_budget import ObserveGate
from .cost_tracker import TrackedGate
from .observe_policy import ObservePolicy
from .observe_prompt import system_prompt, parse_decision, label_key
from .providers import ProviderError


def digest(value):
    return hashlib.sha256(value if isinstance(value,bytes) else value.encode()).hexdigest()


def signature(meta):
    keys=('source_epoch','baseline_id','revision')
    if not isinstance(meta,dict) or any(type(meta.get(k)) is not int or meta[k]<0 for k in keys): return None
    return tuple(meta[k] for k in keys)


@dataclass
class Candidate:
    meta: dict
    received: float
    profile: object
    key: tuple


class Observer:
    def __init__(self, brain, policy=None, *, autowake=True):
        self.brain=brain
        self.policy=policy or ObservePolicy()
        self.ledger=brain.engine.budget
        self.clock=self.ledger.clock
        self.enabled=False
        self.paused_reason=None
        self.retry_at_ms=None
        self.visible=False
        self.pending=None
        self.latest_key=None
        self.accepted_key=None
        self.task=None
        self.wake=None
        self.autowake=autowake
        self.user_busy=False
        self.user_last=self.assistant_last=self.clock.mono()
        self.labels=[]  # Chỉ RAM; ledger lưu băm để chống lặp qua restart.

    def config(self):
        p=self.policy
        return {'enabled':self.enabled,'available':self.brain.policy.observe,'paused_reason':self.paused_reason,'retry_at_ms':self.retry_at_ms,
                'change_bp_min':p.change_bp,'small_total_bp_min':p.small_change_bp,
                'tile_bp_min':p.tile_change_bp,'grid':p.grid,'stable_ms_min':p.stable_ms,
                'stable_delta_bp':p.stable_delta_bp,'stable_samples':p.stable_samples,
                'candidate_min_gap_ms':p.candidate_min_gap_ms}

    def _permissions(self):
        b=self.brain
        return (b.policy.observe and self.enabled and self.visible and not b.closed and b.ctx.active and
                b.ctx.controls.get('listen')=='on' and b.ctx.controls.get('vision')=='on' and
                bool((getattr(b.ctx,'sharing',None) or {}).get('active')))

    def _idle(self):
        b=self.brain
        return (not self.user_busy and not (getattr(b,'memory',None) and b.memory.busy) and not b.engine.busy and not b.engine.poisoned and
                not (b.draft and not b.draft.finished) and getattr(b.voice,'state',None)=='idle')

    def _valid(self,candidate,*,idle=True):
        return (self._permissions() and self.latest_key==candidate.key and
                self.brain.profile.id==candidate.profile.id and not self.user_busy and
                (not idle or self._idle()))

    def _content_changed(self, change_bp, tile_bp):
        p=self.policy
        return change_bp>=p.change_bp or (change_bp>=p.small_change_bp and tile_bp>=p.tile_change_bp)

    def _metadata(self,meta,*,require_change=True):
        if signature(meta) is None or meta.get('visible') is not True: return False
        for name in ('change_bp','tile_max_bp','stable_ms'):
            value=meta.get(name)
            if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value) or value<0:
                return False
        p=self.policy
        return (meta['change_bp']<=10000 and meta['tile_max_bp']<=10000 and meta['stable_ms']>=p.stable_ms and
                (not require_change or self._content_changed(meta['change_bp'],meta['tile_max_bp'])))

    def _same_candidate_frame(self,c,original,latest):
        """T5.86: JPEG khác chỉ được dùng khi số đo bám đúng ảnh đã gửi LLM."""
        if latest is None or getattr(original,'epoch',None)!=getattr(latest,'epoch',None): return False
        if digest(latest.jpeg)==digest(original.jpeg): return True
        seq=getattr(original,'seq',None)
        if type(seq) is not int or seq<0: return False
        meta=getattr(latest,'observe',None)
        if signature(meta)!=c.key or not self._metadata(meta,require_change=False): return False
        expected=dict(zip(('source_epoch','baseline_id','revision'),c.key),seq=seq)
        ref=meta.get('candidate_ref')
        if (not isinstance(ref,dict) or set(ref)!=set(expected) or
            any(type(v) is not int or v<0 for v in ref.values()) or ref!=expected): return False
        values=[]
        for name in ('candidate_change_bp','candidate_tile_max_bp'):
            v=meta.get(name)
            if type(v) is not int or not 0<=v<=10000:
                return False
            values.append(v)
        return not self._content_changed(*values)

    def _fresh(self,frame):
        confirmed=getattr(frame,'last_confirmed_mono',None)
        return (isinstance(confirmed,(int,float)) and not isinstance(confirmed,bool) and math.isfinite(confirmed)
                and 0<=self.clock.mono()-confirmed<=self.policy.frame_max_age_s)

    async def on_client(self,msg):
        kind=msg.get('type')
        if kind=='observe_set':
            if type(msg.get('enabled')) is not bool: return
            await self.reset('toggle',disable=True)
            self.enabled=msg['enabled'] and self.brain.policy.observe
            self.visible=False
            await self.brain.ctx.set_observe(**self.config())
        elif kind=='observe_invalidate':
            key=signature(msg)
            if key is None or (self.latest_key is not None and key<self.latest_key): return
            self.latest_key=key
            self.visible=msg.get('visible') is True
            self.pending=None
            await self.cancel('frame_changed')
        elif kind=='observe_candidate':
            if not self.enabled or not self._metadata(msg): return
            key=signature(msg)
            if self.latest_key is not None and key<self.latest_key: return
            if key==self.accepted_key: return
            if self.pending and key==self.pending.key: return
            if self.task and not self.task.done() and key==self.latest_key: return
            await self.cancel('new_candidate')
            self.visible=True
            self.latest_key=key
            self.accepted_key=key
            self.pending=Candidate(dict(msg),self.clock.mono(),self.brain.profile,key)
            await self.tick()

    async def voice_event(self,ev):
        kind=ev.get('type')
        if kind in {'user.speech_start','user.speech_resume','user.utterance_partial'}:
            self.user_busy=True
            self.user_last=self.clock.mono()
            await self.cancel('barge_in')
        elif kind in {'user.utterance','user.utterance_rejected'}:
            self.user_busy=False
            self.user_last=self.clock.mono()
        elif kind=='assistant.speech_done':
            self.assistant_last=self.clock.mono()

    async def reset(self,reason,*,disable=False):
        was_enabled=self.enabled
        pending=self.pending
        self.pending=None
        await self.cancel(reason)
        if pending: await self._reset_page(pending,reason)
        self.latest_key=None
        self.accepted_key=None
        self.visible=False
        self.user_busy=False
        self.user_last=self.clock.mono()
        if disable: self.enabled=False
        if disable:
            self.paused_reason=None
            self.retry_at_ms=None
        if disable and was_enabled:
            await self.brain.ctx.send({'type':'observe_config',**self.config()})

    async def cancel(self,reason):
        if self.wake and self.wake is not asyncio.current_task(): self.wake.cancel()
        self.wake=None
        task=self.task
        if task and task is not asyncio.current_task() and not task.done():
            self.cancel_reason=reason
            task.cancel()
            await asyncio.gather(task,return_exceptions=True)
        self.task=None

    async def tick(self):
        if self.task and not self.task.done(): return
        c=self.pending
        if c is None or not self.enabled: return
        now=self.clock.mono()
        age=now-c.received
        if age>self.policy.candidate_ttl_s:
            self.pending=None
            await self._reset_page(c,'expired')
            return
        snap=self.ledger.observe_snapshot(self.policy)
        delay=max(0,self.policy.user_quiet_s-(now-self.user_last),
                  self.policy.assistant_quiet_s-(now-self.assistant_last),
                  snap['view_wait_s'],snap['speech_wait_s'])
        if self._valid(c) and delay<=0 and not snap['active']:
            self.pending=None
            self.cancel_reason='cancelled'
            self.task=asyncio.create_task(self._run(c))
        elif self.autowake:
            if self.wake and self.wake is not asyncio.current_task(): self.wake.cancel()
            # Khi bận, sự kiện final/speech_done sẽ tick lại; vẫn bỏ candidate quá hạn.
            remaining=self.policy.candidate_ttl_s-age
            wait=min(delay,remaining) if delay>0 else remaining
            self.wake=asyncio.create_task(self._wake(max(.001,wait+.001)))

    async def _wake(self,delay):
        await asyncio.sleep(delay)
        self.wake=None
        await self.tick()

    async def _reset_page(self,c,reason):
        reset=getattr(self.brain.ctx,'observe_reset',None)
        if reset is not None:
            await reset(c.meta['baseline_id'],reason,source_epoch=c.meta['source_epoch'],revision=c.meta['revision'])

    async def _frame(self,c,group_id,*,reference=None):
        if not self._valid(c) or not self.ledger.observe_frame(group_id,self.policy): return None
        try:
            frame=await asyncio.wait_for(self.brain.ctx.request_frame('observe',timeout=self.policy.frame_timeout_s,
                source_epoch=c.meta['source_epoch'],baseline_id=c.meta['baseline_id'],revision=c.meta['revision']),
                self.policy.frame_timeout_s)
        except TimeoutError:
            return None
        if frame is None or not self._valid(c): return None
        meta=getattr(frame,'observe',None)
        if (signature(meta)!=c.key or not self._metadata(meta,require_change=reference is None) or
            not self._fresh(frame)): return None
        if reference is not None and not self._same_candidate_frame(c,reference,frame): return None
        return frame

    def image_key(self,frame,profile): return digest(profile.id+':'+digest(frame.jpeg))

    def mark_question_frame(self,frame,profile):
        if self.brain.policy.observe and frame is not None:
            self.ledger.mark_observe_seen('image',self.image_key(frame,profile))

    def _trace(self,group_id,outcome):
        self.brain.trace({'type':'observe_end','observe_id':group_id,'outcome':outcome,'at_ms':self.clock.wall()*1000})

    async def _run(self,c):
        b,p=self.brain,self.policy
        group_id=str(uuid4())
        speech=None; result=None; llm=None; turn=None; label=None
        outcome='skipped'; admitted=False; eligible_ms=self.clock.wall()*1000
        cost_run=b.costs.run(None)
        try:
            if not self._valid(c): return
            if not b.engine.policy.light_model.startswith('claude-haiku-'): return
            admitted=self.ledger.begin_observe(group_id,p)
            if not admitted:
                snap=self.ledger.observe_snapshot(p)
                daily=self.ledger.snapshot()
                upper=p.llm_reserve_vnd+p.tts_reserve_vnd
                exhausted=(snap['observe_vnd']+snap['held_vnd']+upper>p.observe_vnd or
                           snap['hour_vnd']+snap['held_vnd']+upper>p.hour_vnd or
                           daily['total_vnd']+snap['held_vnd']+upper>daily['cap_vnd'])
                limited=snap['rate_limit_wait_s']>0
                self.paused_reason='budget' if exhausted else 'rate_limit' if limited else None
                wait=max(snap['rate_limit_wait_s'],snap['view_wait_s'],snap['speech_wait_s'])
                self.retry_at_ms=(self.clock.wall()+wait)*1000 if self.paused_reason=='rate_limit' else None
                await b.ctx.set_observe(**self.config())
                return
            if self.paused_reason is not None:
                self.paused_reason=None
                self.retry_at_ms=None
                await b.ctx.set_observe(**self.config())
            frame=await self._frame(c,group_id)
            if frame is None: return
            image_key=self.image_key(frame,c.profile)
            if self.ledger.observe_seen('image',image_key,p.window_s):
                outcome='duplicate_image'; return
            system=system_prompt(c.profile.id,p)
            if len(system.encode())>p.max_prompt_bytes: return
            meta=frame.observe
            visual=meta.get('visual_idle_ms')
            suggest=(isinstance(visual,(int,float)) and not isinstance(visual,bool) and math.isfinite(visual) and
                     visual>=p.stuck_after_s*1000 and self.clock.mono()-self.user_last>=p.stuck_after_s)
            prompt=json.dumps({'ho_so':c.profile.id,'duoc_goi_y':suggest,
                               'da_nhac':[label for profile,label in self.labels if profile==c.profile.id][-p.max_recent_labels:]},ensure_ascii=False)
            chunks=[]
            async def collect(delta):
                chunks.append(delta)
                if sum(map(len,chunks))>p.max_sentence_chars+p.max_label_chars+256: raise ProviderError('observe_json_overflow')
            self.ledger.mark_observe_seen('image',image_key)
            gate=ObserveGate(self.ledger,group_id,'llm',p,lambda:self._valid(c,idle=False),b.request_ids.add)
            gate=TrackedGate(gate,b.costs,cost_run,'llm')
            llm=await b.engine.generate(prompt,on_text=collect,system=system,image=frame.jpeg,history=(),budget=gate,
                policy=replace(b.engine.policy,hedge_enabled=False,max_output_tokens=p.max_output_tokens))
            self.ledger.finish_observe_llm(group_id)
            decision=parse_decision(llm.text,p)
            if decision is None: outcome='invalid_json'; return
            if decision['quyet_dinh']=='im': outcome='silent'; return
            label=label_key(decision['dau_hieu'])
            label_hash=digest(c.profile.id+':'+label)
            if self.ledger.observe_seen('label',label_hash,p.window_s): outcome='duplicate_label'; return
            if not self._valid(c): return
            latest=b.ctx.latest_frame()
            if not self._same_candidate_frame(c,frame,latest): outcome='frame_changed'; return
            if not self._fresh(latest):
                again=await self._frame(c,group_id,reference=frame)
                if again is None: outcome='frame_changed'; return
            if not self._valid(c): return
            turn=b.ctx.next_turn()
            cost_run.turn=turn; b.costs.touch(turn)
            gate=ObserveGate(self.ledger,group_id,'tts',p,lambda:self._valid(c,idle=False),b.request_ids.add)
            speech=b.voice.speak(turn,prefetch=True,budget=TrackedGate(gate,b.costs,cost_run,'tts'))
            speech.feed_sentence(decision['cau']); speech.end()
            # JSON hoàn chỉnh và chốt quyền trước promote; không giả turn_final_ms của người dùng.
            if not self._valid(c,idle=False): return
            await b.ctx.send({'type':'assistant_text','turn':turn,'delta':decision['cau'],
                              'source':'observe','observe_id':group_id})
            await speech.promote()
            result=await speech.done()
            outcome='spoken' if result.spoken_text else 'unplayed'
        except asyncio.CancelledError:
            outcome=self.cancel_reason
            raise
        except Exception:
            outcome='error'
        finally:
            if speech is not None:
                if result is None:
                    await speech.cancel(self.cancel_reason if outcome in {'barge_in','cancelled','frame_changed','new_candidate'} else outcome)
                    result=await speech.done()
                if result.spoken_text:
                    self.ledger.mark_observe_seen('label',digest(c.profile.id+':'+label))
                    self.labels.append((c.profile.id,label)); self.labels=self.labels[-40:]
                    b.history.append({'turn':turn,'role':'assistant','text':result.spoken_text,
                        'profile':c.profile.id,'kind':'observe','source':'observe','interrupted':not result.completed})
                    b.history=b.history[-40:]
                timing=dict(speech.timing)
                timing.update(observe_eligible_ms=eligible_ms,llm_first_text_ms=llm.first_text_ms if llm else None)
                await b.ctx.send({'type':'assistant_done','turn':turn,'text':result.spoken_text,'source':'observe',
                    'observe_id':group_id,'model':llm.model if llm else None,'with_frame':True,
                    'interrupted':not result.completed,'timing':timing,
                    **b.costs.assistant_metadata(cost_run),
                    **{k:getattr(result,k,None) for k in ('sentences_total','sentences_played','deferred','failed_segs',
                                                        'seg_status','unplayed_segs','reason')}})
                b.costs.finish(cost_run,promoted=True)
                self.assistant_last=self.clock.mono()
            if admitted:
                self.ledger.close_observe(group_id)
                await b._send_cost(turn)
            await self._reset_page(c,outcome)
            self._trace(group_id,outcome)

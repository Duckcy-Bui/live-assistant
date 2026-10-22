"""Setup T4.55 thật trên transport; không truyền đáp án/metadata ẩn cho model."""
import asyncio


async def run_limit_case(api, case, mode, report, *, audio_source, audio_cache, jpeg_quality,
                         after_prelude, admitted):
    cid=case['id']; before=[]; prelude=None
    kwargs=dict(audio_source=audio_source,audio_cache=audio_cache,jpeg_quality=jpeg_quality)
    async def ask(c, target, *, send_frame):
        return await api.run_case(c.page,target,mode,c.profile,c.inbox,send_frame=send_frame,**kwargs)
    async def initial(c):
        nonlocal prelude
        try:
            prelude=await api.run_case(c.page,api.limits_prelude(case),'key',c.profile,c.inbox,**kwargs)
        except (TimeoutError,ConnectionError) as exc:
            prelude={'id':'previous-image','mode':'key','error':type(exc).__name__}
        prelude.update(phase='previous_image',scored=False,parent_case=cid,session_id=c.session_id)
        report['prelude_results'].append(prelude)
        if not await after_prelude(prelude):
            return {'id':cid,'mode':mode,'error':prelude['error'],'no_target_turn':True}
        if prelude.get('error') or prelude.get('interrupted') or not prelude.get('answer'):
            return {'id':cid,'mode':mode,'status':'UNRUN','scored':False,
                    'error':'prelude_failed','no_target_turn':True}
        if not admitted():
            return {'id':cid,'mode':mode,'error':'budget_after_prelude','no_target_turn':True}
        return None
    options={'controls':{'vision':'off','listen':'on'},'sharing':{'active':False}} if cid=='L01' else {}
    async with api.page_connection(report,**options) as c:
        sid=c.session_id
        if cid in ('L02','L03'):
            failure=await initial(c)
            if failure:
                failure.update(actual_setup=c.page.snapshot_setup(),setup_before_question=list(c.page.setup_events),
                               session_id=sid)
                return failure
        if cid=='L02':
            await c.page.send({'type':'controls','vision':'paused','by':'page'})
            while True:
                msg=await asyncio.wait_for(c.inbox.get(),3)
                if isinstance(msg,dict) and msg.get('type')=='controls' and msg.get('vision')=='paused':
                    c.page.setup_events.append({'direction':'received','message':msg}); break
            c.page.local_image=case['image']
            c.page.setup_events.append({'direction':'local_only','image':case['image'],
                                       'action':'change_window_while_paused','frame_sent':False})
        before=list(c.page.setup_events)
        if cid=='L03':
            # Không session_stop: máy chủ giữ lịch sử, xoá frame khi WS đóng.
            c.stop_on_exit=False
            last_turn=prelude['turn']
        else:
            result=await ask(c,case,send_frame=cid not in ('L01','L02'))
            result.update(session_id=sid,scored=True,setup_before_question=before,
                          welcome_controls=c.welcome.get('controls'),
                          context_prelude_turn=prelude.get('turn') if prelude else None)
            return result
    await asyncio.sleep(.05) # chờ handler disconnect bỏ frame trước handshake resume
    async with api.page_connection(report,resume={'session_id':sid,'last_turn':last_turn},
            controls={'vision':'off','listen':'on'},sharing={'active':False}) as c:
        result=await ask(c,case,send_frame=False)
        result.update(session_id=c.session_id,scored=True,resumed=c.welcome['resumed'],
            setup_before_question=before+[{'direction':'local_only','action':'disconnect_without_session_stop'}]
                +list(c.page.setup_events), welcome_controls=c.welcome.get('controls'),
            context_prelude_turn=last_turn,
            no_new_frame_after_resume=c.page.frame_seq==-1)
        return result

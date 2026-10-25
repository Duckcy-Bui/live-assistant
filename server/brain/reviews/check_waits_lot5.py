"""Owner lô5: AST assertion/policy + phản ví dụ reset hạn trong fixture, offline."""
import ast
import asyncio
import json
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT))
BASE='2ba116c993235b0201458caf37318e11ad914e0e'
FILES=('after_text_deadline','fallback','runtime','session','t570_full_schedule')
EXCLUDED={'observe','probe_t540','commands','cancel_cost','money_pipeline','t570_entrypoint',
          'finish_reason','t4100_review','observe_cursor','tts_request_metadata','t570_stop',
          'app_adapter','approval_nonblocking','t570_pipeline','t570_provider_policy','vision_context'}


def calls(tree, predicate):
    return sorted(ast.dump(n,include_attributes=False) for n in ast.walk(tree)
                  if isinstance(n,ast.Call) and predicate(n.func))


def check_source():
    assert len(EXCLUDED)==16 and not EXCLUDED.intersection(FILES)
    result={}
    for name in FILES:
        p=f'server/brain/test_{name}.py'
        old=ast.parse(subprocess.check_output(['git','show',BASE+':'+p],cwd=ROOT,text=True))
        new=ast.parse((ROOT/p).read_text())
        assertions=lambda f:isinstance(f,ast.Attribute) and (f.attr.startswith('assert') or f.attr=='fail')
        a,b=calls(old,assertions),calls(new,assertions)
        assert a==b,p
        policy=lambda f:(isinstance(f,ast.Name) and f.id in {'Policy','SessionPolicy','replace'})
        assert calls(old,policy)==calls(new,policy),p
        if name in {'after_text_deadline','fallback','t570_full_schedule'}:
            assert ast.dump(old)==ast.dump(new),p
        result[p]={'assertions_unchanged':len(a),'policy_calls_unchanged':len(calls(old,policy)),
                   'comment_only':name in {'after_text_deadline','fallback','t570_full_schedule'}}
    return result


async def check_original_deadline():
    from server.brain import test_session as F
    from server.brain.testing_timers import ManualTimers
    rows=[]
    for reset in (False,True):
        case=F.SessionTests('test_l25_promote_does_not_reset_first_text_deadline')
        case.setUp();await case.asyncSetUp()
        steps=[]; original_sleep=ManualTimers._sleep_until;original_advance=ManualTimers.advance
        async def sleep(clock,deadline):
            # Phản ví dụ: hạn đầu bị dời từ .4 đến .5 sau draft già100ms.
            await original_sleep(clock,.5 if reset and deadline==.4 else deadline)
        def advance(clock,seconds): steps.append(seconds);original_advance(clock,seconds)
        try:
            with patch.object(ManualTimers,'_sleep_until',sleep),patch.object(ManualTimers,'advance',advance),patch.object(F,'FIXTURE_TIMEOUT_S',10):
                try: await case.test_l25_promote_does_not_reset_first_text_deadline();timed_out=False
                except TimeoutError: timed_out=True
            assert steps[:2]==[.1,.301],steps # Không được PASS vì chưa tới promote/SQLite.
            assert timed_out is reset,(reset,timed_out)
            rows.append({'reset_fixture':reset,'reached_advances':steps[:2],'watchdog_rejected':timed_out})
        finally:
            await case.asyncTearDown();case.doCleanups()
    return rows


if __name__=='__main__':
    source=check_source()
    result={'source':source,'original_deadline':asyncio.run(check_original_deadline())}
    Path(sys.argv[1]).write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(result,ensure_ascii=False))

import copy
import importlib.util
import io
import json
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location("team_up", Path(__file__).with_name("team_up.py"))
t = importlib.util.module_from_spec(spec)
spec.loader.exec_module(t)


class FakeHerdr:
    def __init__(self, sessions, *, missing=(), bad_flags=(), status="idle"):
        self.calls = []
        self.sessions = sessions
        self.bad_flags = set(bad_flags)
        self.agents = [{"name": n, "agent": a["kind"], "pane_id": a["pane"], "cwd": a["cwd"],
                        "workspace_id": a["pane"].split(":")[0], "agent_status": status,
                        "agent_session": {"value": a["session_id"]}}
                       for n, a in sessions["agents"].items() if a.get("enabled") and n not in missing]
        self.shells = set()
        self.shell_info = {}
        self.next = 20

    def read(self, pane):
        self.calls.append(("agent", "read", pane))
        return ""

    def visible(self, pane):
        return self.read(pane)

    def call(self, *args, **kwargs):
        self.calls.append(args)
        if args[:2] == ("workspace", "list"):
            return {"workspaces": [{"label": "live-assistant", "workspace_id": "w3"}]}
        if args[:2] == ("agent", "list"):
            return {"agents": copy.deepcopy(self.agents)}
        if args[:2] == ("pane", "process-info"):
            pane = args[-1]
            if pane in self.shells:
                ps = [{"pid": 1, "argv": ["/bin/zsh"]}]
            else:
                a = next(a for a in self.agents if a["pane_id"] == pane)
                record = self.sessions["agents"][a["name"]]
                ps = [{"pid": 2, "argv": [a["agent"]] + ([] if a["name"] in self.bad_flags else record["launch_args"])}]
            return {"process_info": {"shell_pid": 1, "foreground_processes": ps}}
        if args[:2] == ("pane", "get"):
            pane = args[2]
            if pane in self.shells:
                return {"pane": self.shell_info[pane]}
            found = next((a for a in self.agents if a["pane_id"] == pane), None)
            return {"pane": found} if found else {"error": {"code": "pane_not_found"}}
        if args[:2] == ("tab", "create"):
            self.next += 1
            pane = f"w3:p{self.next}"
            self.shells.add(pane)
            self.shell_info[pane] = {"pane_id": pane, "workspace_id": "w3", "agent": None,
                                     "cwd": args[args.index("--cwd") + 1]}
            return {"root_pane": {"pane_id": pane}}
        if args[:2] == ("agent", "send-keys"):
            self.shells.add(args[2])
            old = next(a for a in self.agents if a['pane_id'] == args[2])
            self.shell_info[args[2]] = {**old, 'agent': None, 'agent_session': None, 'name': None}
            self.agents = [a for a in self.agents if a["pane_id"] != args[2]]
            return {}
        if args[:2] == ("agent", "rename"):
            next(a for a in self.agents if a['pane_id'] == args[2])['name'] = args[3]
            return {}
        if args[:2] == ("agent", "start"):
            name, pane = args[2], args[args.index("--pane") + 1]
            a = self.sessions["agents"][name]
            self.bad_flags.discard(name)
            self.shells.discard(pane)
            self.agents.append({"name": name, "pane_id": pane, "workspace_id": pane.split(":")[0],
                                "agent": a["kind"], "agent_status": "idle", "cwd": a["cwd"],
                                "agent_session": {"value": a["session_id"]}})
            return {}
        if args[:2] == ("agent", "prompt"):
            return {}
        raise AssertionError(args)


class TeamUpTests(unittest.TestCase):
    def setUp(self):
        self.config, self.sessions, _ = t.load_config(Path(__file__).parent / "fixtures/team-up-legacy/team.toml")

    def test_plan_preserves_exact_resume_flags(self):
        a = self.sessions["agents"]["la-brain"]
        argv = t.resume_args(a)
        self.assertEqual(argv[:2], ["resume", a["session_id"]])
        self.assertIn("gpt-6-astra", argv)
        self.assertIn("--dangerously-bypass-approvals-and-sandbox", argv)

    def test_correct_working_agents_untouched_and_verify_never_read(self):
        h = FakeHerdr(self.sessions, status="working")
        t.restore(h, self.config, self.sessions, lambda: None)
        self.assertFalse(any(c[:2] in {("agent", "start"), ("agent", "send-keys")} for c in h.calls))
        self.assertNotIn("w1:pN", repr(h.calls))

    def test_working_missing_flags_blocks_without_interrupt(self):
        h = FakeHerdr(self.sessions, bad_flags=("la-brain",), status="working")
        with self.assertRaises(t.Blocked):
            t.restore(h, self.config, self.sessions, lambda: None)
        self.assertFalse(any(c[:2] == ("agent", "send-keys") for c in h.calls))

    def test_wrong_session_blocks_only_that_agent(self):
        h = FakeHerdr(self.sessions)
        h.agents[0]["agent_session"]["value"] = "wrong"
        with self.assertRaises(t.Blocked):
            t.restore(h, self.config, self.sessions, lambda: None)
        self.assertFalse(any(c[:2] == ("pane", "process-info") and c[-1] == h.agents[0]["pane_id"]
                             for c in h.calls))
        self.assertTrue(any(c[:2] == ("agent", "prompt") for c in h.calls))

    def test_no_access_to_w2_even_matching_session(self):
        h = FakeHerdr(self.sessions)
        h.agents[0]["pane_id"] = "w2:p1"
        with self.assertRaises(t.Blocked):
            t.choose_agent("la-po", self.sessions["agents"]["la-po"], h.agents, "w3")

    def test_restart_idle_same_session_and_wait_lock(self):
        h = FakeHerdr(self.sessions, bad_flags=("la-brain",))
        with patch.object(t.time, "sleep") as sleep, patch.dict(t.os.environ, {"HERDR_PANE_ID": "service"}):
            t.restore(h, self.config, self.sessions, lambda: None)
        sleep.assert_any_call(self.config["lock_wait_s"])
        starts = [c for c in h.calls if c[:2] == ("agent", "start")]
        self.assertEqual(len(starts), 1)
        self.assertIn(self.sessions["agents"]["la-brain"]["session_id"], starts[0])

    def test_missing_lead_new_pane_in_project_workspace(self):
        h = FakeHerdr(self.sessions, missing=("la-lead",))
        t.restore(h, self.config, self.sessions, lambda: None)
        calls = [c for c in h.calls if c[:2] == ("tab", "create")]
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0][3], "w3")
        self.assertTrue(self.sessions["agents"]["la-lead"]["pane"].startswith("w3:"))

    def test_trust_dialog_must_include_expected_folder(self):
        self.assertTrue(t.trusted_dialog("Trust this folder /project? Yes, I trust", "/project"))
        self.assertFalse(t.trusted_dialog("Trust this folder /other? Yes, I trust", "/project"))
        self.assertFalse(t.trusted_dialog("permission /project", "/project"))

    def test_duplicate_identity_rejected(self):
        h = FakeHerdr(self.sessions)
        h.agents.append(copy.deepcopy(h.agents[0]))
        with self.assertRaises(t.Blocked):
            t.choose_agent("la-po", self.sessions["agents"]["la-po"], h.agents, "w3")

    def test_later_config_override_is_not_accepted(self):
        a = self.sessions["agents"]["la-brain"]
        argv = a["launch_args"] + ["-c", "model_reasoning_effort=low"]
        self.assertFalse(t.flags_present(argv, a["launch_args"]))

    def test_unrelated_lead_occupant_blocks(self):
        h = FakeHerdr(self.sessions, missing=("la-lead",))
        h.agents.append({"pane_id": "w1:pH", "agent_session": {"value": "other"}, "name": "other"})
        with self.assertRaises(t.Blocked):
            t.restore(h, self.config, self.sessions, lambda: None)
        self.assertFalse(any(c[:2] == ("tab", "create") for c in h.calls))

    def test_claude_trust_transition_uses_only_down_enter(self):
        a = self.sessions["agents"]["la-voice"]
        class TrustHerdr:
            state = "blocked"
            keys = []
            def read(self, pane):
                return f'Trust this folder {a["cwd"]}? Yes, I trust'
            visible = read
            def call(self, *args):
                if args[:2] == ("pane", "get"):
                    return {"pane": {"agent": "claude", "agent_status": self.state,
                                     "agent_session": {"value": a["session_id"]}}}
                if args[:2] == ("agent", "send-keys"):
                    self.keys.append(args[3:]); self.state = "idle"; return {}
                return {"process_info": {"foreground_processes": [{"argv": ["claude", *a["launch_args"]]}]}}
        h = TrustHerdr()
        t.wait_ready(h, "la-voice", "w3:p3", a, sleep=lambda _: None)
        self.assertEqual(h.keys, [("down", "enter")])


class Clock:
    now = 0
    def __call__(self):
        return self.now
    def sleep(self, seconds):
        self.now += seconds


FORK_ID = "f0000000-0000-4000-8000-000000000001"
OTHER_ID = "f0000000-0000-4000-8000-000000000002"


class ForkHerdr(FakeHerdr):
    def __init__(self, sessions, name="la-po", *, mismatch=False, pid_changed=False):
        super().__init__(sessions, bad_flags=(name,))
        self.name = name
        self.old_id = sessions["agents"][name]["session_id"]
        self.forked = False
        self.mismatch = mismatch
        self.pid_changed = pid_changed
        self.locked = False

    def read(self, pane):
        self.calls.append(("agent", "read", pane))
        return ("This conversation is open in another app\n[f] Fork"
                if self.locked and pane == self.sessions['agents'][self.name]['pane'] else "")

    def rollouts(self, pid, **kw):
        assert pid == 2
        return {self.old_id: 1, FORK_ID: 2} if self.forked else {self.old_id: 1}

    def call(self, *args, **kwargs):
        if args[:2] == ("agent", "send-keys") and args[3:] == ("f",):
            self.calls.append(args)
            self.forked = True
            self.locked = False
            agent = next(a for a in self.agents if a["pane_id"] == args[2])
            agent["agent_session"]["value"] = OTHER_ID if self.mismatch else FORK_ID
            agent["agent_status"] = "idle"
            return {}
        result = super().call(*args, **kwargs)
        if args[:2] == ("agent", "start") and args[2] == self.name:
            self.locked = True
            next(a for a in self.agents if a["name"] == self.name)["agent_status"] = "blocked"
            return {"error": {"code": "agent_not_ready"}}
        if args[:2] == ("pane", "process-info") and self.forked and self.pid_changed:
            result["process_info"]["foreground_processes"][0]["pid"] = 3
        return result


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        self.config, self.sessions, _ = t.load_config(Path(__file__).parent / "fixtures/team-up-legacy/team.toml")
        self.logs, self.saved = [], []

    def save(self):
        self.saved.append(copy.deepcopy(self.sessions))

    def restore(self, h):
        with patch.object(t.time, "sleep"), patch.dict(t.os.environ, {"HERDR_PANE_ID": "service"}):
            return t.restore(h, self.config, self.sessions, self.save, log=self.logs.append)

    def test_first_agent_working_missing_flags_does_not_block_later_restarts(self):
        h = FakeHerdr(self.sessions, bad_flags=("la-po", "la-frontend"))
        h.agents[0]["agent_status"] = "working"
        with self.assertRaises(t.Blocked): self.restore(h)
        starts = [c[2] for c in h.calls if c[:2] == ("agent", "start")]
        self.assertEqual(starts, ["la-frontend"])
        self.assertTrue(any(line.startswith("BLOCKED: la-po:") for line in self.logs))
        prompt = next(c[-1] for c in h.calls if c[:2] == ("agent", "prompt"))
        self.assertIn("BLOCKED: la-po", prompt)
        self.assertFalse(any(c[:2] == ("agent", "send-keys") and c[2] == self.sessions['agents']['la-po']['pane'] for c in h.calls))

    def test_bad_identity_does_not_block_missing_later_agent(self):
        h = FakeHerdr(self.sessions, missing=("la-qa",))
        h.agents[0]['agent_session']['value'] = OTHER_ID
        with self.assertRaises(t.Blocked): self.restore(h)
        self.assertTrue(any(c[:3] == ("agent", "start", "la-qa") for c in h.calls))
        self.assertNotIn("w1:pN", repr(h.calls))

    def test_blocked_lead_is_not_prompted_but_other_agents_resume(self):
        h = FakeHerdr(self.sessions, bad_flags=("la-lead", "la-frontend"))
        next(a for a in h.agents if a['name']=='la-lead')['agent_status']='working'
        with self.assertRaises(t.Blocked): self.restore(h)
        self.assertTrue(any(c[:3] == ("agent", "start", "la-frontend") for c in h.calls))
        self.assertFalse(any(c[:2] == ("agent", "prompt") for c in h.calls))

    def test_every_claude_role_restarts_with_exact_saved_launch_args(self):
        names=("la-voice", "la-frontend", "la-lead")
        expected={name:t.resume_args(copy.deepcopy(self.sessions['agents'][name])) for name in names}
        h=FakeHerdr(self.sessions,bad_flags=names)
        with patch.object(t.subprocess, 'run') as run:
            self.restore(h)
        run.assert_not_called()  # Không systemctl/kill/lsof khi không cần.
        starts=[c for c in h.calls if c[:2]==('agent','start')]
        self.assertEqual({c[2] for c in starts},set(names))
        for command in starts:
            self.assertEqual(list(command[command.index('--')+1:]),expected[command[2]])

    def test_codex_lock_after_start_forks_and_persists_verified_id_once(self):
        h=ForkHerdr(self.sessions)
        with patch.object(t,'codex_rollouts',side_effect=h.rollouts): self.restore(h)
        spec=self.sessions['agents']['la-po']
        self.assertEqual(spec['session_id'],FORK_ID)
        self.assertEqual(sum(c[:2]==('agent','send-keys') and c[3:]==('f',) for c in h.calls),1)
        self.assertTrue(any(s['agents']['la-po']['session_id']==FORK_ID for s in self.saved))
        self.assertTrue(any('FORK: la-po:' in line and FORK_ID in line and h.old_id in line for line in self.logs))
        self.assertTrue(any(c[:2]==('agent','prompt') for c in h.calls))

    def test_existing_codex_locked_with_correct_flags_also_recovers(self):
        h=ForkHerdr(self.sessions);h.bad_flags.clear();h.locked=True
        h.agents[0]['agent_status']='blocked'
        with patch.object(t,'codex_rollouts',side_effect=h.rollouts):self.restore(h)
        self.assertEqual(self.sessions['agents']['la-po']['session_id'],FORK_ID)
        self.assertFalse(any(c[:2]==('agent','start') for c in h.calls))

    def test_latest_open_rollout_wins_and_json_save_keeps_other_records(self):
        h=ForkHerdr(self.sessions)
        before=copy.deepcopy(self.sessions['agents']['la-voice'])
        def reader(pid,**kw):
            return {h.old_id:1,OTHER_ID:2,FORK_ID:3} if h.forked else {h.old_id:1}
        with patch.object(t,'codex_rollouts',side_effect=reader):self.restore(h)
        saved=json.loads(json.dumps(self.saved[-1]))
        self.assertEqual(saved['agents']['la-po']['session_id'],FORK_ID)
        self.assertEqual(saved['agents']['la-voice'],before)
        self.assertFalse(saved['agents']['la-verify']['enabled'])

    def test_equal_newest_rollout_times_fail_closed(self):
        h=ForkHerdr(self.sessions)
        def reader(pid,**kw):
            return {FORK_ID:3,OTHER_ID:3} if h.forked else {h.old_id:1}
        with patch.object(t,'codex_rollouts',side_effect=reader):
            with self.assertRaises(t.Blocked):self.restore(h)
        self.assertEqual(self.sessions['agents']['la-po']['session_id'],h.old_id)

    def test_lsof_failure_is_per_agent_and_does_not_kill_shared_daemon(self):
        h=ForkHerdr(self.sessions);h.bad_flags.add('la-frontend')
        with patch.object(t,'codex_rollouts',side_effect=t.Blocked('lsof failed')):
            with self.assertRaises(t.Blocked):self.restore(h)
        self.assertTrue(any(c[:3]==('agent','start','la-frontend') for c in h.calls))
        self.assertFalse(any('kill' in str(c) or 'app-server' in str(c) for c in h.calls))

    def test_start_timeout_checks_existing_pane_without_duplicate_start(self):
        class Slow(ForkHerdr):
            def call(self,*args,**kw):
                result=super().call(*args,**kw)
                if args[:3]==('agent','start',self.name):
                    raise t.subprocess.TimeoutExpired('herdr',40)
                return result
        h=Slow(self.sessions)
        with patch.object(t,'codex_rollouts',side_effect=h.rollouts):self.restore(h)
        self.assertEqual(sum(c[:3]==('agent','start','la-po') for c in h.calls),1)
        self.assertEqual(self.sessions['agents']['la-po']['session_id'],FORK_ID)

    def test_fork_waits_for_metadata_to_match_before_persisting(self):
        h=ForkHerdr(self.sessions);h.bad_flags.clear();h.locked=True
        h.agents[0]['agent_status']='blocked'
        spec=self.sessions['agents']['la-po'];clock=Clock();stale=[]
        # Snapshot đầu sau f còn ID cũ: chưa lưu cho tới vòng sau có metadata mới.
        original=h.call
        def call(*args,**kw):
            result=original(*args,**kw)
            if args[:2]==('pane','get'):
                result=copy.deepcopy(result)
                if h.forked and not stale:
                    result['pane']['agent_session']['value']=h.old_id
                    stale.append(True)
            return result
        h.call=call
        t.wait_ready(h,'la-po',spec['pane'],spec,timeout=6,sleep=clock.sleep,clock=clock,
                     session_reader=h.rollouts,save=self.save,log=self.logs.append)
        self.assertEqual(spec['session_id'],FORK_ID)
        self.assertEqual(len(self.saved),1)
        self.assertEqual(clock.now,2)

    def test_claude_cannot_trigger_codex_fork_dialog(self):
        h=FakeHerdr(self.sessions)
        a=next(a for a in h.agents if a['name']=='la-voice');a['agent_status']='blocked'
        h.read=lambda pane:'This conversation is open in another app'
        with self.assertRaises(t.Blocked):self.restore(h)
        self.assertFalse(any(c[:2]==('agent','send-keys') for c in h.calls))

    def test_only_lock_dialog_allows_exit_when_codex_flags_are_missing(self):
        h=ForkHerdr(self.sessions);h.locked=True;h.agents[0]['agent_status']='blocked'
        with patch.object(t,'codex_rollouts',side_effect=h.rollouts):self.restore(h)
        starts=[c for c in h.calls if c[:3]==('agent','start','la-po')]
        self.assertEqual(len(starts),1)
        spec=self.sessions['agents']['la-po']
        self.assertEqual(list(starts[0][starts[0].index('--')+1:]),['resume',h.old_id,*spec['launch_args']])

    def test_fork_save_failure_logs_recoverable_id_and_continues_other_agents(self):
        h=ForkHerdr(self.sessions);h.bad_flags.add('la-frontend')
        failed=[]
        def save():
            if self.sessions['agents']['la-po']['session_id']==FORK_ID and not failed:
                failed.append(True)
                raise OSError('do not log this raw error')
        with patch.object(t,'codex_rollouts',side_effect=h.rollouts), patch.object(t.time,'sleep'):
            with self.assertRaises(t.Blocked):
                t.restore(h,self.config,self.sessions,save,log=self.logs.append)
        self.assertTrue(any(FORK_ID in line and 'chưa lưu' in line for line in self.logs))
        self.assertTrue(any(c[:3]==('agent','start','la-frontend') for c in h.calls))
        self.assertNotIn('do not log this raw error',repr(self.logs))

    def test_own_calling_pane_is_not_interrupted_to_fix_flags(self):
        h=FakeHerdr(self.sessions,bad_flags=('la-po','la-frontend'))
        pane=self.sessions['agents']['la-po']['pane']
        with patch.dict(t.os.environ,{'HERDR_PANE_ID':pane}),patch.object(t.time,'sleep'):
            with self.assertRaises(t.Blocked):
                t.restore(h,self.config,self.sessions,self.save,log=self.logs.append)
        self.assertFalse(any(c[:2]==('agent','send-keys') and c[2]==pane for c in h.calls))
        self.assertTrue(any(c[:3]==('agent','start','la-frontend') for c in h.calls))

    def test_protected_agent_identity_does_not_stop_restoring_others(self):
        h=FakeHerdr(self.sessions,missing=('la-frontend',))
        h.agents[0]['pane_id']='w2:p1'
        with self.assertRaises(t.Blocked):self.restore(h)
        self.assertTrue(any(c[:3]==('agent','start','la-frontend') for c in h.calls))
        controls=[c for c in h.calls if c[:2] not in {('agent','list'),('workspace','list')}]
        self.assertNotIn('w2:p1',repr(controls))

    def test_lock_dialog_with_unknown_status_is_recoverable(self):
        h=ForkHerdr(self.sessions);h.bad_flags.clear();h.locked=True
        h.agents[0]['agent_status']='unknown'
        with patch.object(t,'codex_rollouts',side_effect=h.rollouts):self.restore(h)
        self.assertEqual(self.sessions['agents']['la-po']['session_id'],FORK_ID)

    def test_no_fork_without_a_persistence_callback(self):
        h=ForkHerdr(self.sessions);h.bad_flags.clear();h.locked=True
        h.agents[0]['agent_status']='blocked';spec=self.sessions['agents']['la-po']
        with self.assertRaises(t.Blocked): t.wait_ready(h,'la-po',spec['pane'],spec)
        self.assertFalse(any(c[:2]==('agent','send-keys') for c in h.calls))

    def test_same_lock_after_fork_is_blocked_without_second_fork(self):
        class StillLocked(ForkHerdr):
            def call(self,*args,**kwargs):
                result=super().call(*args,**kwargs)
                if args[:2]==('agent','send-keys') and args[3:]==('f',):
                    self.locked=True
                    next(a for a in self.agents if a['name'] == self.name)['agent_status']='blocked'
                return result
        h=StillLocked(self.sessions)
        with patch.object(t,'codex_rollouts',side_effect=h.rollouts):
            with self.assertRaises(t.Blocked):self.restore(h)
        self.assertEqual(sum(c[:2]==('agent','send-keys') and c[3:]==('f',) for c in h.calls),1)

    def test_plan_only_even_with_watchdog_flag_never_constructs_herdr(self):
        out=io.StringIO()
        with patch('sys.argv',['team_up.py','--start-watchdog','--config',str(Path(__file__).parent / 'fixtures/team-up-legacy/team.toml')]),patch('sys.stdout',out),patch.object(t,'Herdr') as herdr,patch.object(t.subprocess,'run') as run:
            t.main()
        self.assertEqual(json.loads(out.getvalue())['mode'],'plan')
        self.assertEqual(len(json.loads(out.getvalue())['agents']),6)
        herdr.assert_not_called();run.assert_not_called()

    def test_apply_from_unreviewed_worktree_is_rejected_before_any_effect(self):
        unreviewed=Path(__file__).resolve().parents[1]/'.scratch/unreviewed/ops/sessions.json'
        with patch.object(t,'load_config',return_value=(self.config,self.sessions,unreviewed)),patch('sys.argv',['team_up.py','--apply']),patch.dict(t.os.environ,{'HERDR_ENV':'1'}),patch.object(t,'Herdr') as herdr,patch.object(t.subprocess,'run') as run:
            with self.assertRaises(t.Blocked):t.main()
        herdr.assert_not_called();run.assert_not_called()

    def test_wrong_fork_metadata_blocks_only_that_agent_and_preserves_old_id(self):
        h=ForkHerdr(self.sessions,mismatch=True)
        h.bad_flags.add('la-frontend')
        with patch.object(t,'codex_rollouts',side_effect=h.rollouts):
            with self.assertRaises(t.Blocked): self.restore(h)
        self.assertEqual(self.sessions['agents']['la-po']['session_id'],h.old_id)
        self.assertTrue(any(c[:3]==('agent','start','la-frontend') for c in h.calls))

    def test_pid_changes_after_fork_is_rejected(self):
        h=ForkHerdr(self.sessions,pid_changed=True)
        with patch.object(t,'codex_rollouts',side_effect=h.rollouts):
            with self.assertRaises(t.Blocked): self.restore(h)
        self.assertEqual(self.sessions['agents']['la-po']['session_id'],h.old_id)

    def test_no_rollout_after_fork_times_out_without_second_fork_or_kill(self):
        h=ForkHerdr(self.sessions);h.bad_flags.clear();h.locked=True
        h.agents[0]['agent_status']='blocked'
        spec=self.sessions['agents']['la-po'];clock=Clock()
        with self.assertRaises(t.Blocked), patch.object(t.subprocess,'run') as run:
            t.wait_ready(h,'la-po',spec['pane'],spec,timeout=3,sleep=clock.sleep,clock=clock,
                         session_reader=lambda *a,**kw:{h.old_id:1},save=self.save,log=self.logs.append)
        self.assertEqual(clock.now,3)
        run.assert_not_called()
        self.assertEqual(self.sessions['agents']['la-po']['session_id'],h.old_id)
        keys=[c[3:] for c in h.calls if c[:2]==('agent','send-keys')]
        self.assertEqual(keys,[('f',)])

    def test_lock_phrase_in_ready_transcript_cannot_send_f_into_prompt(self):
        h=FakeHerdr(self.sessions)
        h.read=lambda pane:'This conversation is open in another app [f] Fork'
        spec=self.sessions['agents']['la-po']
        t.wait_ready(h,'la-po',spec['pane'],spec)
        self.assertFalse(any(c[:2]==('agent','send-keys') for c in h.calls))

    def test_generic_dialog_is_not_forked_and_later_agent_still_restarts(self):
        h=FakeHerdr(self.sessions,bad_flags=('la-frontend',))
        h.agents[0]['agent_status']='blocked'
        h.read=lambda pane:'Please approve a tool call'
        with self.assertRaises(t.Blocked):self.restore(h)
        self.assertFalse(any(c[:2]==('agent','send-keys') and c[3:]==('f',) for c in h.calls))
        self.assertTrue(any(c[:3]==('agent','start','la-frontend') for c in h.calls))

    def test_codex_app_server_is_never_used_as_fork_pid(self):
        spec=self.sessions['agents']['la-po']
        class Daemon:
            def call(self,*a):
                return {'process_info':{'foreground_processes':[{'pid':999,'argv':['codex','app-server',*spec['launch_args']]}]}}
        with self.assertRaises(t.Blocked): t.codex_pid(Daemon(),spec['pane'],spec)


class RolloutTests(unittest.TestCase):
    def setUp(self):
        scratch=Path(__file__).resolve().parents[1]/'.scratch'
        scratch.mkdir(exist_ok=True)
        self.tmp=tempfile.TemporaryDirectory(dir=scratch)
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)/'sessions';self.root.mkdir()

    def file(self,session,mtime):
        p=self.root/f'rollout-2026-10-23T07-45-00-{session}.jsonl'
        p.write_text('KHÔNG đọc nội dung fixture này')
        os.utime(p,ns=(mtime,mtime));return p

    def test_lsof_scoped_pid_filters_foreign_paths_and_reads_metadata_only(self):
        a=self.file(FORK_ID,1);b=self.file(OTHER_ID,2)
        outside=self.root.parent/f'rollout-2026-10-23T07-45-00-{t.LEAD_ID}.jsonl';outside.write_text('not ours')
        raw=f'p7\nn{a}\nn{b}\nn{outside}\np999\nn{self.file(t.LEAD_ID,3)}\n'
        with patch.object(t.subprocess,'run',return_value=SimpleNamespace(returncode=0,stdout=raw)) as run, patch.object(Path,'read_text',side_effect=AssertionError('không đọc hội thoại')):
            found=t.codex_rollouts(7,sessions_root=self.root)
        self.assertEqual(found,{FORK_ID:1,OTHER_ID:2})
        self.assertEqual(run.call_args.args[0],['lsof','-nP','-a','-p','7','-Fpn'])

    def test_missing_lsof_or_permission_error_is_not_a_guessed_session(self):
        with patch.object(t.subprocess,'run',side_effect=FileNotFoundError):
            with self.assertRaises(t.Blocked):t.codex_rollouts(7,sessions_root=self.root)
        with patch.object(t.subprocess,'run',return_value=SimpleNamespace(returncode=2,stdout='p7')):
            with self.assertRaises(t.Blocked):t.codex_rollouts(7,sessions_root=self.root)

    def test_symlink_rollout_cannot_rebind_session(self):
        real=self.file(FORK_ID,1);link=self.root/f'rollout-2026-10-23T07-45-00-{OTHER_ID}.jsonl'
        link.symlink_to(real)
        with patch.object(t.subprocess,'run',return_value=SimpleNamespace(returncode=0,stdout=f'p7\nn{link}\n')):
            self.assertEqual(t.codex_rollouts(7,sessions_root=self.root),{})


class WaitTests(unittest.TestCase):
    def setUp(self):
        self.config, self.sessions, _ = t.load_config(Path(__file__).parent / "fixtures/team-up-legacy/team.toml")
        self.clock = Clock()
        self.logs = []
        self.notifications = []

    def run_wait(self, h):
        t.wait_for_herdr(h, self.config, self.sessions, self.logs.append, clock=self.clock,
                        sleep=self.clock.sleep, notify=lambda: self.notifications.append(1) or True)

    def test_missing_server_waits_exact_twenty_minutes_and_notifies_once(self):
        class Missing:
            def server_ready(self, **kw): return False
            def call(self, *args, **kw): raise AssertionError("Không gọi agent khi server vắng")
        with self.assertRaises(t.Blocked): self.run_wait(Missing())
        self.assertEqual(self.clock.now, 1200)
        self.assertEqual(self.notifications, [1])
        self.assertTrue(self.logs[-1].startswith("BLOCKED:"))

    def test_late_server_and_changed_topology_must_stabilize(self):
        clock = self.clock
        class Starting(FakeHerdr):
            snapshots = 0
            def server_ready(self, **kw): return clock.now >= 15
            def call(self, *args, **kw):
                result = super().call(*args, **kw)
                if args[:2] == ("agent", "list"):
                    self.snapshots += 1
                    if self.snapshots <= 4:
                        result["agents"] = result["agents"][:self.snapshots]
                return result
        h = Starting(self.sessions)
        self.run_wait(h)
        self.assertGreaterEqual(self.clock.now, 40)
        self.assertEqual(self.notifications, [1])
        self.assertTrue(all(c[:2] in {("workspace", "list"), ("agent", "list")} for c in h.calls))
        self.assertTrue(self.logs[-1].startswith("READY:"))

    def test_server_ready_still_observes_restore_grace(self):
        h = FakeHerdr(self.sessions)
        h.server_ready = lambda **kw: True
        self.run_wait(h)
        self.assertEqual(self.clock.now, 20)
        self.assertEqual(self.notifications, [])

    def test_changing_topology_blocks_without_mutations(self):
        self.config["herdr_wait_s"] = 30
        class Changing(FakeHerdr):
            count = 0
            def server_ready(self, **kw): return True
            def call(self, *args, **kw):
                result = super().call(*args, **kw)
                if args[:2] == ("agent", "list"):
                    self.count += 1
                    result["agents"][0]["pane_id"] = f"w3:p{self.count + 100}"
                return result
        h = Changing(self.sessions)
        with self.assertRaises(t.Blocked): self.run_wait(h)
        self.assertEqual(self.clock.now, 30)
        self.assertTrue(all(c[:2] in {("workspace", "list"), ("agent", "list")} for c in h.calls))

    def test_cli_timeouts_are_bounded_by_remaining_deadline(self):
        clock = self.clock
        class Slow:
            def server_ready(self, timeout_s):
                clock.sleep(timeout_s)
                raise t.subprocess.TimeoutExpired("herdr", timeout_s)
        with self.assertRaises(t.Blocked): self.run_wait(Slow())
        self.assertEqual(self.clock.now, 1200)

    def test_notification_failure_is_not_fatal(self):
        with patch.object(t.subprocess, "run", side_effect=FileNotFoundError):
            self.assertFalse(t.notify_open_herdr())

    def test_wait_larger_than_twenty_minutes_is_rejected(self):
        self.config["herdr_wait_s"] = 1201
        with self.assertRaises(t.Blocked): self.run_wait(object())
        self.assertEqual(self.clock.now, 0)


if __name__ == "__main__":
    unittest.main()

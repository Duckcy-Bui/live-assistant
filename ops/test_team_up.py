import copy
import importlib.util
from pathlib import Path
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
        self.next = 20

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
            return {"pane": next(a for a in self.agents if a["pane_id"] == args[2])}
        if args[:2] == ("tab", "create"):
            self.next += 1
            pane = f"w3:p{self.next}"
            self.shells.add(pane)
            return {"root_pane": {"pane_id": pane}}
        if args[:2] == ("agent", "send-keys"):
            self.shells.add(args[2])
            self.agents = [a for a in self.agents if a["pane_id"] != args[2]]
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
        self.config, self.sessions, _ = t.load_config(Path(__file__).with_name("team.toml"))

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

    def test_wrong_session_blocks_before_any_mutation(self):
        h = FakeHerdr(self.sessions)
        h.agents[0]["agent_session"]["value"] = "wrong"
        with self.assertRaises(t.Blocked):
            t.restore(h, self.config, self.sessions, lambda: None)
        self.assertTrue(all(c[:2] in {("workspace", "list"), ("agent", "list")} for c in h.calls))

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


class WaitTests(unittest.TestCase):
    def setUp(self):
        self.config, self.sessions, _ = t.load_config(Path(__file__).with_name("team.toml"))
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

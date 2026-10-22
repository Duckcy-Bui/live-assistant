import importlib.util
import json
import re
from datetime import datetime, timedelta
from pathlib import Path
import subprocess

import pytest

OPS = Path(__file__).resolve().parents[1] / "ops"
SPEC = importlib.util.spec_from_file_location("watchdog", OPS / "watchdog.py")
wd = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(wd)
NOW = datetime.fromisoformat("2026-10-22T19:00:00+07:00")
PATTERNS = [re.compile(s) for s in (OPS / "quota-patterns.txt").read_text().splitlines()
            if s and not s.startswith("#")]


@pytest.mark.parametrize("signal", [
    "You've hit your usage limit. Try again at 2026-10-22T21:00:00+07:00",
    "Usage limit reached; resets at 10pm (Asia/Bangkok)",
    "Quota exhausted", "RESOURCE_EXHAUSTED: quota unavailable",
    "You have exceeded your current quota",
    "You've hit your limit · resets 10pm (Asia/Bangkok)",
    "Claude usage limit reached… Your limit will reset at 3pm (Asia/Saigon)",
    "5-hour limit reached ∙ resets 3am",
    "You've hit your limit · resets 3am (Asia/Saigon)",
    "Weekly limit reached · resets 3am (Asia/Saigon)",
    "Opus limit reached · resets 3am (Asia/Saigon)",
    "Session limit reached · resets 3am (Asia/Saigon)",
    "Claude Code weekly usage limit reached · resets 3am (Asia/Saigon)",
    "You've hit your weekly limit · resets 3am",
    "You've hit your opus limit · resets 3am",
    "You've reached your session limit · resets 3am",
    "You've hit your usage limit. Please try again in 1 hour 2 minutes.",
])
def test_quota_real_signals(signal):
    assert wd.quota_signal(signal, PATTERNS)


@pytest.mark.parametrize("text", [
    "Mẫu quota để trong ops/quota-patterns.txt",
    "Write a watchdog that detects usage limit reached",
    'pattern = "usage limit reached"',
    "quota", "No quota exhausted errors found", "• Working (3m · esc to interrupt)",
    "The weekly limit reached pattern needs tests",
    "Your weekly limit is 100 requests", "Opus limit will reset at 3am",
    "Session limit has not been reached", '"5-hour limit reached ∙ resets 3am"',
])
def test_quota_not_triggered_by_prose(text):
    assert wd.quota_signal(text, PATTERNS) is None


def test_reset_time_and_ambiguous_timezone():
    assert wd.reset_time("usage limit reached; resets at 10pm (Asia/Bangkok)", NOW) == "2026-10-22T22:00:00+07:00"
    assert wd.reset_time("usage limit reached; try again at 2026-10-22T21:00:00+07:00", NOW) == "2026-10-22T21:00:00+07:00"
    assert wd.reset_time("usage limit reached; resets at 10pm", NOW) == "2026-10-22T22:00:00+07:00"
    assert wd.reset_time("usage limit reached; resets at 10pm (America/Los_Angeles)", NOW) is None
    assert wd.reset_time("usage limit reached; resets at 25:99 (Asia/Bangkok)", NOW) is None


@pytest.mark.parametrize(("signal", "expected"), [
    ("Claude usage limit reached… Your limit will reset at 3pm (Asia/Saigon)", "2026-10-23T15:00:00+07:00"),
    ("5-hour limit reached ∙ resets 3am", "2026-10-23T03:00:00+07:00"),
    ("You've hit your limit · resets 3am (Asia/Saigon)", "2026-10-23T03:00:00+07:00"),
    ("Weekly limit reached ∙ resets at 12am (Asia/Saigon)", "2026-10-23T00:00:00+07:00"),
    ("Opus limit reached ∙ resets 12pm (Asia/Saigon)", "2026-10-23T12:00:00+07:00"),
    ("Session limit reached ∙ resets 23:30 (Asia/Bangkok)", "2026-10-22T23:30:00+07:00"),
    ("Try again in 1 hour 2 minutes", "2026-10-22T20:02:00+07:00"),
    ("try again in 2 hours, 3 minutes and 4 seconds.", "2026-10-22T21:03:04+07:00"),
    ("try again in 1 minute", "2026-10-22T19:01:00+07:00"),
    ("try again in 1 day 2 hours", "2026-10-23T21:00:00+07:00"),
    ("Your limit will reset at 2026-10-29T15:00:00Z", "2026-10-29T15:00:00+00:00"),
])
def test_supported_reset_formats(signal, expected):
    assert wd.reset_time(signal, NOW) == expected


@pytest.mark.parametrize("signal", [
    "try again in -1 hour", "try again in 1.5 hours", "try again in 0 minutes",
    "try again in 1 hour 2 bananas", "try again in an hour", "try again later",
    "resets 13pm (Asia/Saigon)", "resets 0am (Asia/Saigon)",
    "weekly limit reached; resets Oct 29 at 3pm (Asia/Saigon)",
    "resets 3am (Unknown/Zone)",
])
def test_unrecognized_reset_stays_unknown(signal):
    assert wd.reset_time(signal, NOW) is None


def test_separate_reset_line_is_parsed_but_prose_is_not_joined():
    signal = wd.quota_signal("Claude usage limit reached\nYour limit will reset at 3pm (Asia/Saigon)", PATTERNS)
    assert wd.reset_time(signal, NOW) == "2026-10-23T15:00:00+07:00"
    signal = wd.quota_signal("Session limit reached\nPrivate user text unrelated to quota", PATTERNS)
    assert signal == "Session limit reached"


def test_relative_reset_is_anchored_to_first_notice_not_each_poll():
    text = "You've hit your usage limit. Please try again in 1 hour 2 minutes."
    first = wd.classify(dict(agent_status="idle"), text, {}, NOW, PATTERNS)
    second = wd.classify(dict(agent_status="idle"), text, first, NOW + timedelta(minutes=10), PATTERNS)
    assert first["reset_at"] == second["reset_at"] == "2026-10-22T20:02:00+07:00"
    assert not wd.due_reset(second, NOW + timedelta(hours=1, minutes=3))
    assert wd.due_reset(second, NOW + timedelta(hours=1, minutes=4))


def test_explicit_saigon_rejected_when_machine_timezone_differs():
    other = datetime.fromisoformat("2026-10-22T12:00:00+00:00")
    assert wd.reset_time("resets 3pm (Asia/Saigon)", other) is None
    assert wd.reset_time("resets 3pm", other) == "2026-10-22T15:00:00+00:00"


def test_hung_needs_previous_observation_not_mtime():
    first = wd.classify({"agent_status": "working"}, "stable output", {}, NOW, PATTERNS)
    assert first["state"] == "working"
    later = wd.classify({"agent_status": "working"}, "stable output", first, NOW + timedelta(minutes=21), PATTERNS)
    assert later["state"] == "hung"
    assert wd.classify({"agent_status": "idle"}, "stable output", first, NOW + timedelta(minutes=21), PATTERNS)["state"] == "idle"


@pytest.mark.parametrize("key", ["status_mtime_ns", "handoff_mtime_ns", "branch_commit"])
def test_lane_metadata_activity_prevents_false_hung(key):
    signals = dict(status_mtime_ns=1, handoff_mtime_ns=2, branch_commit="commit-a")
    first = wd.classify({"agent_status": "working"}, "footer", {}, NOW, PATTERNS, signals)
    signals = signals | {key: "changed"}
    second = wd.classify({"agent_status": "working"}, "footer", first, NOW + timedelta(minutes=21), PATTERNS, signals)
    assert second["state"] == "working"
    assert second["last_output"] == first["last_output"]
    assert second["last_activity"] > first["last_activity"]
    assert wd.classify({"agent_status": "working"}, "footer", second, NOW + timedelta(minutes=40), PATTERNS, signals)["state"] == "working"
    assert wd.classify({"agent_status": "working"}, "footer", second, NOW + timedelta(minutes=42), PATTERNS, signals)["state"] == "hung"


def test_herdr_state_change_counts_as_activity():
    first = wd.classify({"agent_status": "idle"}, "footer", {}, NOW, PATTERNS)
    second = wd.classify({"agent_status": "working"}, "footer", first, NOW + timedelta(minutes=21), PATTERNS)
    assert second["state"] == "working"


def test_metadata_activity_does_not_confirm_quota_resume():
    old = dict(quota_since=NOW.isoformat(), awaiting_reset=True, reset_digest=wd.output_digest("queued prompt"))
    result = wd.classify({"agent_status": "working"}, "queued prompt", old, NOW, PATTERNS,
                         dict(status_mtime_ns=123, branch_commit="new-commit"))
    assert result["state"] == "quota" and "resumed_at" not in result


def test_spinner_changes_are_not_new_output():
    assert wd.output_digest("result\n• Working (2m · esc to interrupt)") == wd.output_digest("result\n• Working (3m · esc to interrupt)")


def test_resume_requires_new_output_after_prompt_and_working_state():
    old = dict(quota_since=NOW.isoformat(), awaiting_reset=True,
               reset_digest=wd.output_digest("queued prompt"))
    assert wd.classify({"agent_status": "working"}, "queued prompt", old, NOW, PATTERNS)["state"] == "quota"
    assert wd.classify({"agent_status": "idle"}, "new reply", old, NOW, PATTERNS)["state"] == "quota"
    result = wd.classify({"agent_status": "working"}, "new reply", old, NOW, PATTERNS)
    assert result["state"] == "working" and result["resumed_at"] == NOW.isoformat()


def test_reset_waits_two_minutes_and_throttles_unknown_reset():
    r = dict(quota_since=NOW.isoformat(), reset_at=NOW.isoformat())
    assert not wd.due_reset(r, NOW + timedelta(minutes=1))
    assert wd.due_reset(r, NOW + timedelta(minutes=2))
    r.pop("reset_at")
    assert not wd.due_reset(r, NOW + timedelta(minutes=29))
    assert wd.due_reset(r, NOW + timedelta(minutes=30))
    r["last_reset_prompt"] = (NOW + timedelta(minutes=30)).timestamp()
    assert not wd.due_reset(r, NOW + timedelta(minutes=31))


class FakeHerdr:
    def __init__(self, agents, outputs=None):
        self.agents, self.outputs, self.calls = agents, outputs or {}, []

    def __call__(self, *args):
        self.calls.append(args)
        if args[0] == "list":
            return {"result": {"agents": self.agents}}
        if args[0] == "read":
            value = self.outputs.get(args[1], "normal output")
            if isinstance(value, Exception):
                raise value
            return value
        return "prompt submitted"


@pytest.fixture
def project(tmp_path):
    (tmp_path / "ops").mkdir()
    (tmp_path / "status").mkdir()
    (tmp_path / "status/quota.md").write_text("# Quota\n")
    (tmp_path / "ops/sessions.json").write_text(json.dumps({
        "schema_version": 1, "agents": {
            "la-lead": {"pane": "w1:pH", "enabled": True},
            "la-po": {"pane": "w3:p1"},
            "la-qa": {"pane": "w3:p5"},
            "la-verify": {"pane": "w1:pN", "enabled": True},
            "st-lead": {"pane": "w2:p5", "enabled": True},
        }}))
    return tmp_path


def agents():
    return [dict(name="la-lead", pane_id="w1:pH", agent_status="working"),
            dict(name="la-po", pane_id="w3:p1", agent_status="idle"),
            dict(name="la-qa", pane_id="w3:p5", agent_status="working"),
            dict(name="nw-verify-agy-held", pane_id="w1:pN", agent_status="idle"),
            dict(name="st-lead", pane_id="w2:p5", agent_status="working")]


def test_observe_logs_all_seven_but_never_prompts_or_reads_held(project):
    fake = FakeHerdr(agents())
    line = wd.run(project, OPS / "quota-patterns.txt", NOW, api=fake)
    assert len(line["agents"]) == 7
    assert line["agents"]["la-verify"] == "chưa tham gia"
    assert {c[1] for c in fake.calls if c[0] == "read"} == {"la-lead", "la-po", "la-qa"}
    assert not any(c[0] == "prompt" for c in fake.calls)
    assert not (project / "ops/watchdog-state.json").exists()
    assert (project / "status/quota.md").read_text() == "# Quota\n"


def test_observe_uses_only_allowed_lane_metadata(project, monkeypatch):
    names = []
    def signals(root, name):
        names.append(name)
        return dict(status_mtime_ns=1, handoff_mtime_ns=2, branch_commit="a")
    monkeypatch.setattr(wd, "activity_signals", signals)
    wd.run(project, OPS / "quota-patterns.txt", NOW, api=FakeHerdr(agents()))
    assert set(names) == {"la-lead", "la-po", "la-qa"}


def test_status_and_handoff_mtimes_are_collected_without_content(project):
    (project / "status/la-qa.md").write_text("private-sentinel")
    (project / "handoff").mkdir()
    (project / "handoff/la-qa.md").write_text("private-sentinel")
    result = wd.activity_signals(project, "la-qa")
    assert isinstance(result["status_mtime_ns"], int) and isinstance(result["handoff_mtime_ns"], int)
    assert result["branch_commit"] is None and "private" not in str(result)


def test_lead_quota_routes_po_and_never_persists_pane_text(project):
    secret = "dummy-private-string-never-log"
    fake = FakeHerdr(agents(), {"la-lead": f"{secret}\nUsage limit reached; resets at 10pm (Asia/Bangkok)"})
    line = wd.run(project, OPS / "quota-patterns.txt", NOW, notify=True, api=fake)
    prompts = [c for c in fake.calls if c[0] == "prompt"]
    assert len(prompts) == 1 and prompts[0][1] == "la-po"
    assert "không gộp main" in prompts[0][2]
    assert line["agents"]["la-lead"] == "hết quota"
    assert "22:00:00+07:00" in (project / "status/quota.md").read_text()
    for path in project.rglob("*"):
        if path.is_file():
            assert secret not in path.read_text()
    wd.run(project, OPS / "quota-patterns.txt", NOW + timedelta(minutes=1), notify=True, api=fake)
    assert len([c for c in fake.calls if c[0] == "prompt"]) == 1


def test_both_lead_and_po_quota_do_not_prompt(project):
    fake = FakeHerdr(agents(), {"la-lead": "Usage limit reached", "la-po": "Quota exhausted"})
    wd.run(project, OPS / "quota-patterns.txt", NOW, notify=True, api=fake)
    assert not any(c[0] == "prompt" for c in fake.calls)


def test_mismatched_pane_and_blocked_agents_never_prompt(project):
    current = agents()
    current[0]["pane_id"] = "w2:p5"
    current[1]["agent_status"] = "blocked"
    fake = FakeHerdr(current)
    line = wd.run(project, OPS / "quota-patterns.txt", NOW, notify=True, api=fake)
    assert line["agents"]["la-lead"] == "bị chặn"
    assert not any(c[0] == "read" and c[1] == "la-lead" for c in fake.calls)
    assert not any(c[0] == "prompt" for c in fake.calls)


def test_read_error_classified_without_raw_error(project):
    fake = FakeHerdr(agents(), {"la-qa": subprocess.CalledProcessError(1, "herdr", stderr="private")})
    line = wd.run(project, OPS / "quota-patterns.txt", NOW, api=fake)
    assert line["agents"]["la-qa"] == "lỗi"
    assert "private" not in (project / "ops/watchdog.log").read_text()


def test_stale_lead_check_uses_timestamp_not_checkout_mtime(project):
    path = project / "status/lead-checks.md"
    path.write_text("2026-10-22T18:00:00+07:00 — cũ\n")
    assert wd.check_is_stale(path, NOW)
    path.write_text("2026-10-22T18:50:00+07:00 — mới\n")
    assert not wd.check_is_stale(path, NOW)


def test_disabled_and_protected_registrations_are_never_read(project):
    p = project / "ops/sessions.json"
    data = json.loads(p.read_text())
    data["agents"]["la-po"]["enabled"] = False
    data["agents"]["la-qa"]["pane"] = "w1:pF"
    p.write_text(json.dumps(data))
    fake = FakeHerdr(agents())
    wd.run(project, OPS / "quota-patterns.txt", NOW, api=fake)
    assert {c[1] for c in fake.calls if c[0] == "read"} == {"la-lead"}


def test_unknown_reset_retry_failure_is_throttled(project):
    class RejectPrompt(FakeHerdr):
        def __call__(self, *args):
            if args[0] == "prompt":
                self.calls.append(args)
                raise subprocess.CalledProcessError(1, "herdr")
            return super().__call__(*args)

    fake = RejectPrompt(agents(), {"la-qa": "Usage limit reached"})
    wd.run(project, OPS / "quota-patterns.txt", NOW, notify=True, api=fake)
    wd.run(project, OPS / "quota-patterns.txt", NOW + timedelta(minutes=30), notify=True, api=fake)
    count = len([c for c in fake.calls if c[0] == "prompt" and c[1] == "la-qa"])
    assert count == 1
    wd.run(project, OPS / "quota-patterns.txt", NOW + timedelta(minutes=40), notify=True, api=fake)
    assert len([c for c in fake.calls if c[0] == "prompt" and c[1] == "la-qa"]) == count


def test_reset_run_only_reports_resumed_on_later_real_output(project):
    fake = FakeHerdr(agents(), {"la-qa": "Usage limit reached; resets at 2026-10-22T19:00:00+07:00"})
    wd.run(project, OPS / "quota-patterns.txt", NOW, notify=True, api=fake)
    wd.run(project, OPS / "quota-patterns.txt", NOW + timedelta(minutes=2), notify=True, api=fake)
    record = json.loads((project / "ops/watchdog-state.json").read_text())["la-qa"]
    assert record["state"] == "quota" and record["awaiting_reset"]
    fake.outputs["la-qa"] = "Đã đọc handoff, tiếp tục test offline."
    result = wd.run(project, OPS / "quota-patterns.txt", NOW + timedelta(minutes=3), notify=True, api=fake)
    assert result["agents"]["la-qa"] == "đang chạy"


def test_hung_ping_once_then_escalate(project):
    fake = FakeHerdr(agents())
    wd.run(project, OPS / "quota-patterns.txt", NOW, notify=True, api=fake)
    first = wd.run(project, OPS / "quota-patterns.txt", NOW + timedelta(minutes=21), notify=True, api=fake)
    assert first["agents"]["la-qa"] == "treo"
    result = wd.run(project, OPS / "quota-patterns.txt", NOW + timedelta(minutes=31), notify=True, api=fake)
    assert "hung_escalate:la-qa" in result["events"]
    assert len([c for c in fake.calls if c[0] == "prompt" and c[1] == "la-qa"]) == 1


def test_new_session_does_not_inherit_previous_quota():
    old = dict(session_id="previous-session", quota_since=NOW.isoformat())
    result = wd.classify(dict(agent_status="working", agent_session={"value": "new-session"}),
                         "Đang chạy phiên mới", old, NOW, PATTERNS)
    assert result["state"] == "working" and "quota_since" not in result


def test_reset_readback_failure_does_not_confirm_echo_or_resend(project):
    class FailingReadback(FakeHerdr):
        fail_next_read = False

        def __call__(self, *args):
            if args[0] == "read" and args[1] == "la-qa" and self.fail_next_read:
                self.fail_next_read = False
                self.calls.append(args)
                raise subprocess.CalledProcessError(1, "herdr")
            result = super().__call__(*args)
            if args[0] == "prompt" and args[1] == "la-qa":
                self.fail_next_read = True
                self.outputs["la-qa"] = "queued prompt echo"
            return result

    fake = FailingReadback(agents(), {"la-qa": "Usage limit reached; resets at 2026-10-22T19:00:00+07:00"})
    wd.run(project, OPS / "quota-patterns.txt", NOW, notify=True, api=fake)
    wd.run(project, OPS / "quota-patterns.txt", NOW + timedelta(minutes=2), notify=True, api=fake)
    result = wd.run(project, OPS / "quota-patterns.txt", NOW + timedelta(minutes=3), notify=True, api=fake)
    assert result["agents"]["la-qa"] == "hết quota"
    result = wd.run(project, OPS / "quota-patterns.txt", NOW + timedelta(minutes=4), notify=True, api=fake)
    assert result["agents"]["la-qa"] == "hết quota"
    assert len([c for c in fake.calls if c[0] == "prompt" and c[1] == "la-qa"]) == 1

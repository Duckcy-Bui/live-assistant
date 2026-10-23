"""T4.90b: tái hiện reboot bằng Herdr/clock giả; không gọi pane hay mạng thật."""
import copy
from pathlib import Path
import unittest
from unittest.mock import patch

from test_team_up import t, FakeHerdr, ForkHerdr, Clock, FORK_ID, OTHER_ID

NETWORK_ERROR = ('Error: account/read failed during TUI bootstrap: '
                 'workspace routing discovery timed out')


def to_shell(h, pane):
    old = next(a for a in h.agents if a['pane_id'] == pane)
    h.agents.remove(old)
    h.shells.add(pane)
    h.shell_info[pane] = {**old, 'agent': None, 'agent_session': None, 'name': None}


class BootHerdr(FakeHerdr):
    def __init__(self, sessions, failures=1, *, old_shell=True, error=NETWORK_ERROR):
        super().__init__(sessions)
        self.target = 'la-po'
        self.failures = failures
        self.error = error
        self.starts = 0
        if old_shell:
            to_shell(self, sessions['agents'][self.target]['pane'])
        else:
            self.agents = [a for a in self.agents if a['name'] != self.target]

    def visible(self, pane):
        return self.error if pane in self.shells else ''

    def call(self, *args, **kw):
        result = super().call(*args, **kw)
        if args[:3] == ('agent', 'start', self.target):
            self.starts += 1
            if self.starts <= self.failures:
                to_shell(self, args[args.index('--pane') + 1])
                return {'error': {'code': 'agent_not_ready'}}
        return result


class ClaudeExitHerdr(FakeHerdr):
    def __init__(self, sessions, *, race=None):
        super().__init__(sessions, bad_flags=('la-voice',))
        self.race = race

    def call(self, *args, **kw):
        if args[:2] == ('agent', 'send-keys'):
            self.calls.append(args)
            current = next(a for a in self.agents if a['pane_id'] == args[2])
            if self.race == 'working': current['agent_status'] = 'working'
            if self.race == 'session': current['agent_session']['value'] = OTHER_ID
            return {}  # Ctrl-C không thoát Claude TUI.
        if args[:2] == ('agent', 'prompt') and args[-1] == '/exit':
            self.calls.append(args)
            to_shell(self, args[2])
            return {}
        return super().call(*args, **kw)


class RebootTests(unittest.TestCase):
    def setUp(self):
        self.config, self.sessions, _ = t.load_config(Path(__file__).parent / "fixtures/team-up-legacy/team.toml")
        self.clock = Clock()
        self.logs = []
        self.saves = []

    def save(self):
        self.saves.append(copy.deepcopy(self.sessions))

    def restore_one(self, h, name='la-po'):
        with patch.dict(t.os.environ, {'HERDR_PANE_ID': 'service'}):
            t.restore_agent(h, name, self.sessions['agents'][name], self.config, 'w3',
                            self.save, self.logs.append, sleep=self.clock.sleep, clock=self.clock)

    def test_network_retry_reuses_old_shell_and_exact_argv(self):
        h = BootHerdr(self.sessions, failures=2)
        pane = self.sessions['agents']['la-po']['pane']
        self.restore_one(h)
        starts = [c for c in h.calls if c[:2] == ('agent', 'start')]
        self.assertEqual(len(starts), 3)
        for c in starts:
            self.assertEqual(c[c.index('--pane') + 1], pane)
            self.assertEqual(list(c[c.index('--') + 1:]), t.resume_args(self.sessions['agents']['la-po']))
        self.assertFalse(any(c[:2] in {('tab', 'create'), ('agent', 'send-keys')} for c in h.calls))
        self.assertEqual(self.clock.now, self.config['lock_wait_s'] + 2*self.config['bootstrap_retry_s'])

    def test_missing_pane_created_once_then_retry_in_place(self):
        h = BootHerdr(self.sessions, failures=1, old_shell=False)
        self.restore_one(h)
        self.assertEqual(sum(c[:2] == ('tab', 'create') for c in h.calls), 1)
        starts = [c for c in h.calls if c[:2] == ('agent', 'start')]
        self.assertEqual(len(starts), 2)
        self.assertEqual(starts[0][starts[0].index('--pane')+1], starts[1][starts[1].index('--pane')+1])

    def test_network_retry_exhausted_keeps_same_shell_for_next_run(self):
        h = BootHerdr(self.sessions, failures=99)
        pane = self.sessions['agents']['la-po']['pane']
        with self.assertRaisesRegex(t.Blocked, 'sau 3 lần'):
            self.restore_one(h)
        self.assertEqual(h.starts, 3)
        self.assertIn(pane, h.shells)
        self.assertEqual(self.sessions['agents']['la-po']['pane'], pane)
        h.failures = h.starts
        self.restore_one(h)
        self.assertEqual(h.starts, 4)
        self.assertFalse(any(c[:2] == ('tab', 'create') for c in h.calls))

    def test_retry_backoff_uses_one_total_start_deadline(self):
        h = BootHerdr(self.sessions, failures=99)
        self.config['ready_timeout_s'] = 12
        self.config['lock_wait_s'] = 0
        original = h.call
        def call(*args, **kw):
            result = original(*args, **kw)
            if args[:2] == ('agent', 'start'):
                self.assertLessEqual(kw['timeout_s'], 12)
                self.clock.sleep(5)
            return result
        h.call = call
        with self.assertRaisesRegex(t.Blocked, 'hết thời hạn'):
            self.restore_one(h)
        self.assertEqual(self.clock.now, 12)
        self.assertEqual(h.starts, 1)

    def test_start_timeout_live_unknown_is_not_retried(self):
        h = BootHerdr(self.sessions, failures=0)
        self.config['ready_timeout_s'] = 3
        self.config['lock_wait_s'] = 0
        original = h.call
        def call(*args, **kw):
            result = original(*args, **kw)
            if args[:2] == ('agent', 'start'):
                next(a for a in h.agents if a['name'] == 'la-po')['agent_status'] = 'unknown'
                raise t.subprocess.TimeoutExpired('herdr', 3)
            return result
        h.call = call
        with self.assertRaisesRegex(t.Blocked, 'phase=ready_status'):
            self.restore_one(h)
        self.assertEqual(h.starts, 1)
        self.assertEqual(self.clock.now, 3)

    def test_unknown_bootstrap_error_is_not_retried(self):
        h = BootHerdr(self.sessions, failures=99, error='Error: invalid account')
        with self.assertRaisesRegex(t.Blocked, 'allowlist'):
            self.restore_one(h)
        self.assertEqual(h.starts, 1)

    def test_bootstrap_error_text_in_ready_transcript_is_not_retried(self):
        h = FakeHerdr(self.sessions)
        h.visible = lambda pane: NETWORK_ERROR
        self.restore_one(h)
        self.assertFalse(any(c[:2] in {('agent', 'start'), ('agent', 'send-keys')} for c in h.calls))

    def test_shell_changed_cwd_during_backoff_blocks_second_start(self):
        h = BootHerdr(self.sessions)
        original = self.clock.sleep
        def sleep(seconds):
            original(seconds)
            if h.starts:
                h.shell_info[self.sessions['agents']['la-po']['pane']]['cwd'] = '/other'
        self.clock.sleep = sleep
        with self.assertRaisesRegex(t.Blocked, 'đổi chủ'):
            self.restore_one(h)
        self.assertEqual(h.starts, 1)

    def test_herdr_booting_existing_codex_fails_then_restarts_same_pane(self):
        h = BootHerdr(self.sessions, failures=0, old_shell=False)
        spec = self.sessions['agents']['la-po']
        h.agents.append(dict(name='la-po', pane_id=spec['pane'], workspace_id='w3',
                             agent='codex', agent_status='unknown', cwd=spec['cwd'],
                             agent_session={'value': spec['session_id']}))
        original = h.call
        def call(*args, **kw):
            if args[:2] == ('pane', 'get') and not h.starts and args[2] not in h.shells:
                to_shell(h, args[2])
            return original(*args, **kw)
        h.call = call
        self.restore_one(h)
        self.assertEqual(h.starts, 1)
        self.assertFalse(any(c[:2] == ('tab', 'create') for c in h.calls))

    def test_saved_shell_foreign_cwd_and_busy_process_are_not_reused(self):
        for change in ('cwd', 'process', 'name'):
            with self.subTest(change=change):
                h = BootHerdr(self.sessions)
                pane = self.sessions['agents']['la-po']['pane']
                if change == 'cwd': h.shell_info[pane]['cwd'] = '/other'
                elif change == 'name': h.shell_info[pane]['name'] = 'owner'
                else:
                    original = h.call
                    def call(*args, **kw):
                        if args[:2] == ('pane', 'process-info'):
                            return {'process_info': {'shell_pid': 1, 'foreground_processes':
                                    [{'pid': 99, 'argv': ['python', 'owner.py']}]}}
                        return original(*args, **kw)
                    h.call = call
                with self.assertRaises(t.Blocked): self.restore_one(h)
                self.assertFalse(any(c[:2] in {('agent', 'start'), ('tab', 'create')} for c in h.calls))

    def test_claude_ctrl_c_then_exit_waits_shell_before_exact_start(self):
        h = ClaudeExitHerdr(self.sessions)
        self.restore_one(h, 'la-voice')
        exit_index = next(i for i, c in enumerate(h.calls) if c[:2] == ('agent', 'prompt') and c[-1] == '/exit')
        start_index = next(i for i, c in enumerate(h.calls) if c[:2] == ('agent', 'start'))
        self.assertLess(exit_index, start_index)
        start = h.calls[start_index]
        self.assertEqual(list(start[start.index('--')+1:]), t.resume_args(self.sessions['agents']['la-voice']))
        self.assertEqual(self.clock.now, 2.5)

    def test_claude_became_working_or_changed_session_never_gets_exit(self):
        for race in ('working', 'session'):
            with self.subTest(race=race):
                h = ClaudeExitHerdr(self.sessions, race=race)
                with self.assertRaises(t.Blocked): self.restore_one(h, 'la-voice')
                self.assertFalse(any(c[:2] in {('agent', 'prompt'), ('agent', 'start')} for c in h.calls))

    def test_claude_never_exits_stops_at_configured_deadline(self):
        h = ClaudeExitHerdr(self.sessions)
        original = h.call
        def call(*args, **kw):
            if args[:2] == ('agent', 'prompt'):
                h.calls.append(args)
                return {}
            return original(*args, **kw)
        h.call = call
        with self.assertRaisesRegex(t.Blocked, 'không về shell'):
            self.restore_one(h, 'la-voice')
        self.assertEqual(self.clock.now, self.config['exit_timeout_s'])
        self.assertFalse(any(c[:2] == ('agent', 'start') for c in h.calls))

    def test_restore_lost_names_even_working_lead_without_interrupt(self):
        h = FakeHerdr(self.sessions, status='working')
        for a in h.agents: a['name'] = None
        t.restore(h, self.config, self.sessions, self.save, log=self.logs.append)
        renames = [c for c in h.calls if c[:2] == ('agent', 'rename')]
        self.assertEqual({c[-1] for c in renames}, set(self.sessions['agents']) - {'la-verify'})
        self.assertFalse(any(c[:2] in {('agent', 'start'), ('agent', 'send-keys')} for c in h.calls))

    def test_missing_name_working_wrong_flags_is_named_but_not_stopped(self):
        h = FakeHerdr(self.sessions, status='working', bad_flags=('la-lead',))
        next(a for a in h.agents if a['name'] == 'la-lead')['name'] = None
        with self.assertRaises(t.Blocked): self.restore_one(h, 'la-lead')
        self.assertTrue(any(c[:2] == ('agent', 'rename') and c[-1] == 'la-lead' for c in h.calls))
        self.assertFalse(any(c[:2] in {('agent', 'start'), ('agent', 'send-keys')} for c in h.calls))

    def test_wrong_session_does_not_get_name(self):
        h = FakeHerdr(self.sessions)
        h.agents[0]['agent_session']['value'] = OTHER_ID
        with self.assertRaises(t.Blocked): self.restore_one(h)
        self.assertFalse(any(c[:2] == ('agent', 'rename') for c in h.calls))

    def test_name_registration_identity_race_is_rejected(self):
        h = FakeHerdr(self.sessions)
        h.agents[0]['name'] = None
        original = h.call
        def call(*args, **kw):
            result = original(*args, **kw)
            if args[:2] == ('agent', 'rename'):
                h.agents[0]['agent_session']['value'] = OTHER_ID
            return result
        h.call = call
        with self.assertRaises(t.Blocked): self.restore_one(h)
        self.assertFalse(any(c[:2] in {('agent', 'start'), ('agent', 'send-keys')} for c in h.calls))

    def test_lock_modal_misclassified_idle_forks_once_and_verifies(self):
        h = ForkHerdr(self.sessions)
        h.bad_flags.clear(); h.locked = True
        with patch.object(t, 'codex_rollouts', side_effect=h.rollouts):
            self.restore_one(h)
        self.assertEqual(self.sessions['agents']['la-po']['session_id'], FORK_ID)
        self.assertEqual(sum(c[:2] == ('agent', 'send-keys') and c[3:] == ('f',) for c in h.calls), 1)

    def test_scroll_history_lock_phrase_does_not_trigger_keys(self):
        h = FakeHerdr(self.sessions)
        h.read = lambda pane: 'This conversation is open in another app\n[f] Fork'
        h.visible = lambda pane: 'Ready >'
        self.restore_one(h)
        self.assertFalse(any(c[:2] == ('agent', 'send-keys') for c in h.calls))

    def test_live_working_modal_lookalike_is_never_read(self):
        h = FakeHerdr(self.sessions, status='working')
        h.visible = lambda pane: self.fail('không đọc agent đang working')
        self.restore_one(h)

    def test_fork_timeout_reports_phase_not_generic_ready(self):
        h = ForkHerdr(self.sessions)
        h.bad_flags.clear(); h.locked = True
        spec = self.sessions['agents']['la-po']
        with self.assertRaisesRegex(t.Blocked, 'phase=fork_rollout'):
            t.wait_ready(h, 'la-po', spec['pane'], spec, timeout=3,
                sleep=self.clock.sleep, clock=self.clock, save=self.save, log=self.logs.append,
                session_reader=lambda *a, **kw: {h.old_id: 1})
        self.assertEqual(self.clock.now, 3)

    def test_cli_exits_after_fork_never_retries_old_session(self):
        h = ForkHerdr(self.sessions)
        h.bad_flags.clear(); h.locked = True
        original = h.call
        def call(*args, **kw):
            result = original(*args, **kw)
            if args[:2] == ('agent', 'send-keys') and args[3:] == ('f',):
                to_shell(h, args[2])
            return result
        h.call = call
        h.visible = lambda pane: NETWORK_ERROR if pane in h.shells else h.read(pane)
        with patch.object(t, 'codex_rollouts', side_effect=h.rollouts):
            with self.assertRaisesRegex(t.Blocked, 'fork chưa xác minh'):
                self.restore_one(h)
        self.assertFalse(any(c[:2] == ('agent', 'start') for c in h.calls))
        self.assertEqual(self.sessions['agents']['la-po']['session_id'], h.old_id)

    def test_invalid_retry_and_exit_config_rejected(self):
        for key, value in (('bootstrap_attempts', 0), ('bootstrap_attempts', 4),
                           ('bootstrap_attempts', True), ('bootstrap_retry_s', 31),
                           ('exit_timeout_s', 0)):
            with self.subTest(key=key, value=value):
                config = {**self.config, key: value}
                with patch.object(t.tomllib, 'loads', return_value=config):
                    with self.assertRaises(t.Blocked):
                        t.load_config(Path(__file__).parent / "fixtures/team-up-legacy/team.toml")

    def test_only_complete_lock_modal_is_recognized(self):
        for option in ('[f] Fork', 'f Fork this conversation', 'f: Fork conversation'):
            self.assertTrue(t.lock_modal('This conversation is open in another app\n' + option))
        for text in ('This conversation is open in another app [f] Fork',
                     'Tôi thấy: This conversation is open in another app\n[f] Fork',
                     'This conversation is open in another app\nApprove tool?'):
            self.assertFalse(t.lock_modal(text))

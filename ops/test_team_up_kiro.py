"""T5.87: chỉ Herdr/clock giả, không chạy Kiro hoặc điều khiển pane thật."""
import copy
from pathlib import Path
import shlex
import unittest
from unittest.mock import patch

from test_team_up import t, FakeHerdr, Clock, OTHER_ID
from test_team_up_reboot import to_shell

LEAD = 'a0c7ea65-e26f-4d57-8aa2-48e97e0bcaf1'
VOICE = '8e1ce2e7-0e76-48b1-bc47-2d54c8d1c91d'
FRONTEND = '8b87f1b9-0db9-4943-b0aa-92c3ed4c8c06'


class KiroHerdr(FakeHerdr):
    def __init__(self, sessions, **kwargs):
        super().__init__(sessions, **kwargs)
        self.resumed_id = OTHER_ID
        self.race = None

    def call(self, *args, **kwargs):
        if args[:2] == ('pane', 'process-info') and args[-1] not in self.shells:
            self.calls.append(args)
            pane = args[-1]
            a = next(a for a in self.agents if a['pane_id'] == pane)
            name, record = next((n, r) for n, r in self.sessions['agents'].items() if r.get('pane') == pane)
            argv = [t.executable(record)]
            if name in self.bad_flags and record['kind']=='kiro': argv += ['chat']
            if name not in self.bad_flags: argv += record['launch_args']
            return {'process_info': {'shell_pid': 1, 'foreground_processes': [{'pid': 2, 'argv': argv}]}}
        if args[:2] == ('pane', 'run'):
            self.calls.append(args)
            pane, command = args[2:]
            argv = shlex.split(command)
            assert argv[:2] == ['kiro-cli', 'chat'] and argv.count('chat') == 1
            record = next(r for r in self.sessions['agents'].values() if r.get('pane') == pane)
            cwd = self.shell_info[pane]['cwd']
            self.shells.remove(pane)
            self.bad_flags.clear()
            resumed = argv[argv.index('--resume-id')+1] if '--resume-id' in argv else self.resumed_id
            self.agents.append({'name': None, 'agent': 'kiro', 'pane_id': pane, 'workspace_id': 'w3',
                                'cwd': cwd, 'agent_status': 'idle', 'agent_session': {'value': resumed}})
            return {}
        if args[:2] == ('agent', 'send-keys'):
            self.calls.append(args)
            a = next(a for a in self.agents if a['pane_id'] == args[2])
            if self.race == 'working': a['agent_status'] = 'working'
            if self.race == 'session': a['agent_session']['value'] = OTHER_ID
            return {}  # Kiro Ctrl-C chưa về shell; phải kiểm lại rồi /quit.
        if args[:2] == ('agent', 'prompt') and args[-1] == '/quit':
            self.calls.append(args)
            to_shell(self, args[2])
            return {}
        return super().call(*args, **kwargs)


class KiroTests(unittest.TestCase):
    def setUp(self):
        self.config, self.sessions, _ = t.load_config(Path(__file__).parent / "fixtures/team-up-legacy/team.toml")
        for name, session_id in [('la-lead', LEAD), ('la-voice', VOICE), ('la-frontend', FRONTEND)]:
            a = self.sessions['agents'][name]
            a.update(kind='kiro', model='claude-opus-5.5', effort='max', session_id=session_id,
                     launch_args=['chat', '--model', 'claude-opus-5.5', '--effort', 'max', '-a'])
        self.sessions['agents']['la-lead'].update(pane='w3:p8', cwd=str(t.ROOT))
        self.clock = Clock(); self.saves = []; self.logs = []
        # Nếu test lỡ đi đường thật thì fail trước subprocess/Herdr.
        guard = patch.object(t.Herdr, 'call', side_effect=AssertionError('Cấm Herdr thật'))
        guard.start(); self.addCleanup(guard.stop)

    def save(self): self.saves.append(copy.deepcopy(self.sessions))

    def restore_one(self, h, name='la-voice'):
        with patch.dict(t.os.environ, {'HERDR_PANE_ID': 'service'}):
            t.restore_agent(h, name, self.sessions['agents'][name], self.config, 'w3', self.save,
                            self.logs.append, sleep=self.clock.sleep, clock=self.clock)

    def validate(self):
        with patch.object(t.json, 'loads', return_value=copy.deepcopy(self.sessions)):
            return t.load_config(Path(__file__).parent / "fixtures/team-up-legacy/team.toml")

    def test_schema_three_kiro_and_optional_id(self):
        self.validate()
        self.sessions['agents']['la-voice']['session_id'] = None
        self.validate()
        self.assertEqual(t.resume_args(self.sessions['agents']['la-voice'])[-1], '--resume')

    def test_schema_rejects_cwd_flags_kind_and_invalid_id(self):
        original = copy.deepcopy(self.sessions)
        for name, key, value in [('la-lead','cwd','/home/duckcy'), ('la-voice','cwd',str(t.ROOT)),
                                 ('la-voice','launch_args',['--model','claude-opus-5.5','--effort','max']),
                                 ('la-voice','session_id','bad'), ('la-brain','kind','kiro')]:
            with self.subTest(key=key, value=value):
                self.sessions = copy.deepcopy(original); self.sessions['agents'][name][key] = value
                with self.assertRaises((t.Blocked, ValueError)): self.validate()

    def test_missing_lead_launches_in_root_and_renames_after_ready(self):
        h = KiroHerdr(self.sessions, missing=('la-lead',))
        self.restore_one(h, 'la-lead')
        create = next(c for c in h.calls if c[:2] == ('tab','create'))
        self.assertEqual(create[create.index('--cwd')+1], str(t.ROOT))
        run = next(c for c in h.calls if c[:2] == ('pane','run'))
        self.assertEqual(shlex.split(run[-1]), ['kiro-cli','chat','--model','claude-opus-5.5',
                                              '--effort','max','-a','--resume-id',LEAD])
        self.assertTrue(any(c[:2] == ('agent','rename') and c[-1] == 'la-lead' for c in h.calls))
        self.assertFalse(any(c[:2] == ('agent','start') for c in h.calls))

    def test_idle_missing_flags_quits_and_resumes_same_id_same_pane(self):
        h = KiroHerdr(self.sessions, bad_flags=('la-voice',))
        pane = self.sessions['agents']['la-voice']['pane']
        self.restore_one(h)
        actions = [c for c in h.calls if c[:2] in {('agent','send-keys'),('agent','prompt'),('pane','run')}]
        self.assertEqual(actions[0], ('agent','send-keys',pane,'ctrl+c'))
        self.assertEqual(actions[1], ('agent','prompt',pane,'/quit'))
        self.assertEqual(actions[2][2], pane)
        self.assertIn(VOICE, shlex.split(actions[2][-1]))
        self.assertFalse(any(c[:2] == ('tab','create') for c in h.calls))

    def test_working_missing_flags_or_identity_race_never_gets_quit(self):
        for race in ('already_working', 'working', 'session'):
            with self.subTest(race=race):
                h = KiroHerdr(self.sessions, bad_flags=('la-voice',), status='working' if race=='already_working' else 'idle')
                h.race = race
                with self.assertRaises(t.Blocked): self.restore_one(h)
                self.assertFalse(any(c[:2] in {('agent','prompt'),('pane','run')} for c in h.calls))

    def test_lost_name_working_correct_flags_only_renames(self):
        h = KiroHerdr(self.sessions, status='working')
        next(a for a in h.agents if a['name']=='la-voice')['name'] = None
        self.restore_one(h)
        self.assertTrue(any(c[:2] == ('agent','rename') for c in h.calls))
        self.assertFalse(any(c[:2] in {('agent','send-keys'),('pane','run')} for c in h.calls))

    def test_null_id_resume_cwd_persists_returned_session(self):
        spec = self.sessions['agents']['la-voice']; spec['session_id'] = None
        h = KiroHerdr(self.sessions, missing=('la-voice',))
        self.restore_one(h)
        run = next(c for c in h.calls if c[:2] == ('pane','run'))
        self.assertEqual(shlex.split(run[-1])[-1], '--resume')
        self.assertEqual(spec['session_id'], OTHER_ID)
        self.assertEqual(self.saves[-1]['agents']['la-voice']['session_id'], OTHER_ID)

    def test_null_id_does_not_match_unrelated_missing_metadata(self):
        spec = self.sessions['agents']['la-voice']; spec['session_id'] = None
        self.assertIsNone(t.choose_agent('la-voice', spec, [{'name':'owner','pane_id':'w2:p9'}], 'w3'))
        h = KiroHerdr(self.sessions)
        a = next(a for a in h.agents if a['name']=='la-voice'); a['agent_session']={'value':VOICE}
        self.restore_one(h)
        self.assertEqual(spec['session_id'], VOICE)
        self.assertFalse(any(c[:2] == ('pane','run') for c in h.calls))

    def test_wrong_session_cwd_or_protected_pane_blocks_before_any_keys(self):
        for key, value in [('cwd','/other'), ('pane_id','w1:pN'), ('pane_id','w2:p3'),
                           ('agent_session',{'value':OTHER_ID})]:
            with self.subTest(key=key):
                h = KiroHerdr(self.sessions)
                next(a for a in h.agents if a['name']=='la-voice')[key] = value
                with self.assertRaises(t.Blocked): self.restore_one(h)
                self.assertFalse(any(c[:2] in {('agent','send-keys'),('pane','run'),('agent','rename')} for c in h.calls))

    def test_ready_checks_cwd_even_if_id_matches(self):
        h = KiroHerdr(self.sessions)
        spec = self.sessions['agents']['la-voice']
        next(a for a in h.agents if a['name']=='la-voice')['cwd']='/other'
        with self.assertRaisesRegex(t.Blocked, 'sai cwd'):
            t.wait_ready(h, 'la-voice', spec['pane'], spec, 3, sleep=self.clock.sleep, clock=self.clock)

    def test_null_id_waits_for_metadata_not_idle_alone(self):
        spec = self.sessions['agents']['la-voice']; spec['session_id'] = None
        h = KiroHerdr(self.sessions)
        with self.assertRaisesRegex(t.Blocked, 'hết hạn'):
            t.wait_ready(h, 'la-voice', spec['pane'], spec, 3, sleep=self.clock.sleep, clock=self.clock,
                         save=self.save, log=self.logs.append)
        self.assertIsNone(spec['session_id'])
        self.assertFalse(self.saves)

    def test_null_id_ready_requires_successful_persistence(self):
        spec = self.sessions['agents']['la-voice']; spec['session_id'] = None
        h = KiroHerdr(self.sessions)
        next(a for a in h.agents if a['name']=='la-voice')['agent_session']={'value':VOICE}
        with self.assertRaises(OSError):
            t.wait_ready(h, 'la-voice', spec['pane'], spec, 3, sleep=self.clock.sleep, clock=self.clock,
                         save=lambda: (_ for _ in ()).throw(OSError('disk full')))

    def test_changed_shell_cwd_blocks_before_run(self):
        h = KiroHerdr(self.sessions)
        pane = self.sessions['agents']['la-voice']['pane']
        to_shell(h,pane); h.shell_info[pane]['cwd']='/other'
        with self.assertRaises(t.Blocked): self.restore_one(h)
        self.assertFalse(any(c[:2] in {('pane','run'),('tab','create')} for c in h.calls))

    def test_cli_alias_and_shell_escaping(self):
        spec = self.sessions['agents']['la-voice']
        self.assertTrue(t.cli_process(['/path/kiro-cli-chat','chat'],spec))
        self.assertFalse(t.cli_process(['kiro-cli','settings'],spec))
        # Không thực thi shell substitution: chỉ kiểm roundtrip của argv đã quote.
        argv=['kiro-cli','chat','--model','model $(touch NO)']
        self.assertEqual(shlex.split(shlex.join(argv)),argv)

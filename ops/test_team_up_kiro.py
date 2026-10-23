"""T5.87: chỉ Herdr/clock giả, không chạy Kiro hoặc điều khiển pane thật."""
import copy
from pathlib import Path
import shlex
import tempfile
import json
import io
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
        self.identity_changed = lambda: None
        self.resumed_argv = {}
        self.quit_footer = "Trust All Tools · /quit to exit"
        self.ignore_quit = False
        for a in self.agents:
            if a["agent"] == "kiro": a["agent_session"] = None

    def visible(self, pane):
        self.calls.append(("pane", "read", pane))
        return self.quit_footer

    def call(self, *args, **kwargs):
        if args[:2] == ('pane', 'process-info') and args[-1] not in self.shells:
            self.calls.append(args)
            pane = args[-1]
            a = next(a for a in self.agents if a['pane_id'] == pane)
            name, record = next((n, r) for n, r in self.sessions['agents'].items() if r.get('pane') == pane)
            argv = [t.executable(record)]
            if name in self.bad_flags and record['kind']=='kiro': argv += ['chat']
            if name not in self.bad_flags: argv += record['launch_args']
            argv = self.resumed_argv.get(pane, argv)
            ps=[{'pid':2,'ppid':1,'argv':argv}]
            if record['kind']=='kiro':
                ps += [{'pid':3,'ppid':2,'argv':['/fixture/kiro-cli-chat',*argv[1:]]},
                       {'pid':4,'ppid':3,'argv':['bun','/fixture/tui.js']}]
                # acp PID5 là con của bun, giữ lock nhưng không thuộc foreground.
            return {'process_info': {'shell_pid': 1, 'foreground_processes': ps}}
        if args[:2] == ('pane', 'run'):
            self.calls.append(args)
            pane, command = args[2:]
            argv = shlex.split(command)
            self.resumed_argv[pane] = argv
            assert argv[:2] == ['kiro-cli', 'chat'] and argv.count('chat') == 1
            record = next(r for r in self.sessions['agents'].values() if r.get('pane') == pane)
            cwd = self.shell_info[pane]['cwd']
            self.shells.remove(pane)
            self.bad_flags.clear()
            resumed = argv[argv.index('--resume-id')+1] if '--resume-id' in argv else self.resumed_id
            self.agents.append({'name': None, 'agent': 'kiro', 'pane_id': pane, 'workspace_id': 'w3',
                                'cwd': cwd, 'agent_status': 'idle', 'agent_session': None})
            return {}
        if args[:2] == ('agent', 'send-keys'):
            self.calls.append(args)
            a = next(a for a in self.agents if a['pane_id'] == args[2])
            if self.race == 'working': a['agent_status'] = 'working'
            if self.race == 'session': self.identity_changed()
            return {}  # Kiro Ctrl-C chưa về shell; phải kiểm lại rồi /quit.
        if args[:2] == ('agent', 'prompt') and args[-1] == '/quit':
            self.calls.append(args)
            if not self.ignore_quit: to_shell(self, args[2])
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
        self.identities = {a['cwd']: {a['session_id']} for a in self.sessions['agents'].values() if a.get('kind') == 'kiro'}
        def reader(pids, cwd, *, session_id=None):
            ids = self.identities.get(cwd, set())
            return ids if session_id is None else ids & {session_id}
        reader_patch = patch.object(t, 'kiro_lock_sessions', side_effect=reader)
        reader_patch.start(); self.addCleanup(reader_patch.stop)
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
                h.identity_changed = lambda: self.identities.update({self.sessions['agents']['la-voice']['cwd']:{OTHER_ID}})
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
        self.identities[spec['cwd']] = {OTHER_ID}
        self.restore_one(h)
        run = next(c for c in h.calls if c[:2] == ('pane','run'))
        self.assertEqual(shlex.split(run[-1])[-1], '--resume')
        self.assertEqual(spec['session_id'], OTHER_ID)
        self.assertEqual(self.saves[-1]['agents']['la-voice']['session_id'], OTHER_ID)

    def test_null_id_does_not_match_unrelated_missing_metadata(self):
        spec = self.sessions['agents']['la-voice']; spec['session_id'] = None
        self.assertIsNone(t.choose_agent('la-voice', spec, [{'name':'owner','pane_id':'w2:p9'}], 'w3'))
        h = KiroHerdr(self.sessions)
        self.assertIsNone(next(a for a in h.agents if a['name']=='la-voice')['agent_session'])
        self.restore_one(h)
        self.assertEqual(spec['session_id'], VOICE)
        self.assertFalse(any(c[:2] == ('pane','run') for c in h.calls))

    def test_wrong_session_cwd_or_protected_pane_blocks_before_any_keys(self):
        for key, value in [('cwd','/other'), ('pane_id','w1:pN'), ('pane_id','w2:p3'),
                           ('lock_id', OTHER_ID)]:
            with self.subTest(key=key):
                h = KiroHerdr(self.sessions)
                if key == 'lock_id': self.identities[self.sessions['agents']['la-voice']['cwd']]={value}
                else: next(a for a in h.agents if a['name']=='la-voice')[key] = value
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
        self.identities[spec['cwd']] = set()
        with self.assertRaisesRegex(t.Blocked, 'hết hạn'):
            t.wait_ready(h, 'la-voice', spec['pane'], spec, 3, sleep=self.clock.sleep, clock=self.clock,
                         save=self.save, log=self.logs.append)
        self.assertIsNone(spec['session_id'])
        self.assertFalse(self.saves)

    def test_null_id_ready_requires_successful_persistence(self):
        spec = self.sessions['agents']['la-voice']; spec['session_id'] = None
        h = KiroHerdr(self.sessions)
        self.identities[spec['cwd']] = {VOICE}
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

    def test_resume_id_requires_lock_even_with_exact_foreground_argv(self):
        spec = self.sessions['agents']['la-voice']
        h = KiroHerdr(self.sessions)
        h.resumed_argv[spec['pane']] = ['kiro-cli', *t.resume_args(spec)]
        self.identities[spec['cwd']] = set()
        with self.assertRaisesRegex(t.Blocked, "kiro_session_lock"):
            t.wait_ready(h,'la-voice',spec['pane'],spec,3,sleep=self.clock.sleep,clock=self.clock)
        self.identities[spec['cwd']] = {VOICE}
        t.wait_ready(h,'la-voice',spec['pane'],spec,3,sleep=self.clock.sleep,clock=self.clock)
        h.resumed_argv[spec['pane']][-1] = OTHER_ID
        with self.assertRaises(t.Blocked):
            t.wait_ready(h,'la-voice',spec['pane'],spec,3,sleep=self.clock.sleep,clock=self.clock)

    def test_existing_session_cannot_use_resume_argv_instead_of_lock(self):
        spec = self.sessions['agents']['la-voice']
        h = KiroHerdr(self.sessions)
        h.resumed_argv[spec['pane']] = ['kiro-cli', *t.resume_args(spec)]
        self.identities[spec['cwd']] = set()
        with self.assertRaises(t.Blocked): self.restore_one(h)
        self.assertFalse(any(c[:2] in {('agent','rename'),('agent','send-keys'),('pane','run')} for c in h.calls))

    def test_known_resume_waits_for_lock_appearing_later(self):
        spec = self.sessions['agents']['la-voice']; h = KiroHerdr(self.sessions)
        h.resumed_argv[spec['pane']] = ['kiro-cli', *t.resume_args(spec)]
        self.identities[spec['cwd']] = set()
        def sleep(seconds):
            self.clock.sleep(seconds)
            self.identities[spec['cwd']] = {VOICE}
        t.wait_ready(h,'la-voice',spec['pane'],spec,3,sleep=sleep,clock=self.clock)
        self.assertGreater(self.clock(), 0)

    def test_herdr_session_cannot_bypass_missing_kiro_lock(self):
        spec = self.sessions['agents']['la-voice']; h = KiroHerdr(self.sessions)
        next(a for a in h.agents if a['name']=='la-voice')['agent_session']={'value':VOICE}
        self.identities[spec['cwd']] = set()
        with self.assertRaisesRegex(t.Blocked, 'hết hạn'):
            t.wait_ready(h,'la-voice',spec['pane'],spec,3,sleep=self.clock.sleep,clock=self.clock)

    def test_quit_requires_visible_supported_command_and_actual_shell(self):
        for footer, ignored in [('Trust All Tools', False), ('/quit to exit', True)]:
            with self.subTest(footer=footer):
                h = KiroHerdr(self.sessions, bad_flags=('la-voice',))
                h.quit_footer, h.ignore_quit = footer, ignored
                with self.assertRaises(t.Blocked): self.restore_one(h)
                self.assertFalse(any(c[:2] == ('pane','run') for c in h.calls))
                quit_calls=[c for c in h.calls if c[:2] == ('agent','prompt')]
                self.assertEqual(len(quit_calls), int(ignored))

    def test_run_error_after_launch_verifies_without_second_run(self):
        h = KiroHerdr(self.sessions, missing=('la-voice',)); original=h.call
        def call(*args, **kwargs):
            result=original(*args, **kwargs)
            if args[:2] == ('pane','run'):
                self.assertIs(kwargs.get('tolerate'), True)
                return {'error': {'code':'timeout'}}
            return result
        h.call=call
        self.restore_one(h)
        self.assertEqual(sum(c[:2] == ('pane','run') for c in h.calls), 1)
        self.assertTrue(any(c[:2] == ('agent','rename') for c in h.calls))

    def test_run_error_without_launch_never_retries_or_renames(self):
        h = KiroHerdr(self.sessions, missing=('la-voice',)); original=h.call
        def call(*args, **kwargs):
            if args[:2] == ('pane','run'):
                h.calls.append(args)
                self.assertIs(kwargs.get('tolerate'), True)
                return {'error': {'code':'unavailable'}}
            return original(*args, **kwargs)
        h.call=call
        with self.assertRaises(t.Blocked): self.restore_one(h)
        self.assertEqual(sum(c[:2] == ('pane','run') for c in h.calls), 1)
        self.assertFalse(any(c[:2] == ('agent','rename') for c in h.calls))

    def test_null_id_multiple_matching_locks_are_blocked(self):
        spec = self.sessions['agents']['la-voice']; spec['session_id']=None
        self.identities[spec['cwd']] = {VOICE,OTHER_ID}
        with self.assertRaises(t.Blocked): self.restore_one(KiroHerdr(self.sessions))
        self.assertFalse(self.saves)


    def test_check_live_read_only_all_three_with_null_herdr_sessions(self):
        h=KiroHerdr(self.sessions,status='working')
        before=copy.deepcopy(self.sessions)
        result=t.check_live(h,self.config,self.sessions)
        self.assertTrue(result['ok'])
        self.assertEqual(set(result['agents']),{'la-lead','la-voice','la-frontend'})
        self.assertEqual(self.sessions,before)
        self.assertTrue(all(c[:2] in {('workspace','list'),('agent','list'),('pane','process-info')} for c in h.calls))
        self.assertEqual(result['agents']['la-voice']['session_id'],VOICE)

    def test_check_live_failure_does_not_mutate_or_read_protected_pane(self):
        h=KiroHerdr(self.sessions)
        next(a for a in h.agents if a['name']=='la-voice')['pane_id']='w1:pN'
        result=t.check_live(h,self.config,self.sessions)
        self.assertFalse(result['ok'])
        self.assertFalse(any('w1:pN' in c for c in h.calls))
        self.assertTrue(all(c[:2] in {('workspace','list'),('agent','list'),('pane','process-info')} for c in h.calls))

    def test_check_live_cli_never_enters_apply_or_saves(self):
        h=KiroHerdr(self.sessions); out=io.StringIO()
        with patch.object(t,'load_config',return_value=(self.config,self.sessions,Path('unused'))), \
             patch.object(t,'Herdr',return_value=h), patch.object(t.subprocess,'run',side_effect=AssertionError('no subprocess')), \
             patch.dict(t.os.environ,{'HERDR_ENV':'1'}), patch('sys.argv',['team_up.py','--check-live']), \
             patch('sys.stdout',out):
            t.main()
        self.assertTrue(json.loads(out.getvalue())['ok'])
        self.assertFalse(self.saves)

    def test_check_live_cannot_apply_or_start_watchdog(self):
        with patch('sys.argv',['team_up.py','--check-live','--apply']), patch('sys.stderr',io.StringIO()):
            with self.assertRaises(SystemExit) as error: t.main()
            self.assertEqual(error.exception.code,2)
        with patch.object(t,'load_config',return_value=(self.config,self.sessions,Path('unused'))), \
             patch('sys.argv',['team_up.py','--check-live','--start-watchdog']), patch.object(t,'Herdr') as herdr:
            with self.assertRaises(t.Blocked): t.main()
            herdr.assert_not_called()


class KiroLockTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(dir=Path(__file__).parent)
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name); self.store=self.root/'sessions'; self.proc=self.root/'proc'
        self.store.mkdir(); self.proc.mkdir()
        self.cwd='/home/duckcy/work/live-assistant/.worktrees/la-voice'
        self.process(10,1,100); self.process(20,10,200); self.process(30,20,300); self.process(40,30,400)
        self.record(VOICE,40,self.cwd)

    def process(self,pid,parent,start,state='S'):
        directory=self.proc/str(pid); directory.mkdir(exist_ok=True)
        fields=[state,str(parent)]+['0']*17+[str(start)]
        (directory/'stat').write_text(f'{pid} (kiro (fixture)) '+ ' '.join(fields))

    def record(self,sid,pid,cwd):
        (self.store/(sid+'.lock')).write_text(json.dumps({'pid':pid}))
        (self.store/(sid+'.json')).write_text(json.dumps({'cwd':cwd}))
        # Không được mở hội thoại, dù đúng tên phiên.
        (self.store/(sid+'.jsonl')).mkdir(exist_ok=True)

    def ids(self,expected=None):
        return t.kiro_lock_sessions([10],self.cwd,session_id=expected,sessions_root=self.store,proc_root=self.proc)

    def test_descendant_pid_and_cwd_known_and_discovery(self):
        self.assertEqual(self.ids(VOICE),{VOICE})
        self.assertEqual(self.ids(),{VOICE})
        self.record(OTHER_ID,30,self.cwd)
        self.assertEqual(self.ids(),{VOICE,OTHER_ID})
        self.assertEqual(self.ids(VOICE),{VOICE})

    def test_foreign_dead_zombie_or_bad_pid_and_cwd_rejected(self):
        for pid,cwd in [(999,self.cwd),(True,self.cwd),(30,'/other')]:
            with self.subTest(pid=pid,cwd=cwd):
                self.record(VOICE,pid,cwd)
                self.assertEqual(self.ids(),set())
        self.record(VOICE,30,self.cwd)
        self.process(30,20,300,'Z'); self.assertEqual(self.ids(),set())
        self.process(30,99,300); self.assertEqual(self.ids(),set())

    def test_symlink_metadata_never_follows_conversation(self):
        path=self.store/(VOICE+'.json'); path.unlink()
        path.symlink_to(self.store/(VOICE+'.jsonl'))
        self.assertEqual(self.ids(),set())

    def test_pid_reuse_during_ancestry_check_rejected(self):
        original=t._process_stamp; reads=0
        def stamp(pid,root):
            nonlocal reads
            if pid==10:
                reads+=1
                if reads>=2: return 1,999
            return original(pid,root)
        with patch.object(t,'_process_stamp',side_effect=stamp):
            self.assertEqual(self.ids(),set())


    def test_full_foreground_tree_lock_acp_outside_foreground(self):
        spec={'kind':'kiro','cwd':self.cwd,'session_id':VOICE,
              'launch_args':['chat','--model','claude-opus-5.5','--effort','max','-a']}
        ps=[{'pid':30,'ppid':20,'argv':['bun','tui.js']},
            {'pid':20,'ppid':10,'argv':['kiro-cli-chat',*spec['launch_args']]},
            {'pid':10,'ppid':1,'argv':['kiro-cli',*spec['launch_args']]}]
        info={'shell_pid':1,'foreground_processes':ps}
        class ReadOnlyHerdr:
            def call(self,*args):
                assert args==('pane','process-info','--pane','w3:p3')
                return {'process_info':info}
        original=t.kiro_lock_sessions
        def reader(pids,cwd,**kw):
            return original(pids,cwd,**kw,sessions_root=self.store,proc_root=self.proc)
        with patch.object(t,'kiro_lock_sessions',side_effect=reader):
            self.assertEqual(t.verify_kiro_session(ReadOnlyHerdr(),'w3:p3',spec),VOICE)
        self.assertEqual(t.kiro_foreground_root(info,spec)['pid'],10)
        self.assertTrue(t.process_flags(ReadOnlyHerdr(),'w3:p3',spec))
        # Hai root độc lập dưới shell thì không đoán.
        ps.append({'pid':50,'ppid':1,'argv':['kiro-cli',*spec['launch_args']]})
        with self.assertRaises(t.Blocked): t.kiro_foreground_root(info,spec)

    def test_root_parent_falls_back_to_proc_when_herdr_omits_ppid(self):
        spec={'kind':'kiro'}
        info={'shell_pid':1,'foreground_processes':[{'pid':20,'argv':['kiro-cli-chat','chat']},
                                                   {'pid':10,'argv':['kiro-cli','chat']}]}
        self.assertEqual(t.kiro_foreground_root(info,spec,proc_root=self.proc)['pid'],10)

from dataclasses import replace
from pathlib import Path
import tempfile
import tomllib
import unittest
from unittest.mock import patch

from server.brain.config import load_config, parse_config, ConfigError
from server.brain.credentials import SHOP_KEY_PATH
from server.brain.runtime import jpeg_dimensions, reserve_request, RuntimeFactory, OperationalTrace
from server.brain.providers import ProviderError
from server.brain.test_runtime import MODEL, RATES

ROOT = Path(__file__).resolve().parents[2]


class ConfigTests(unittest.TestCase):
    def setUp(self):
        self.config = ROOT / 'config/config.toml'
        self.content = self.config.read_text()
    def altered(self, old, new):
        with tempfile.NamedTemporaryFile('w', dir=ROOT/'config', suffix='.toml') as file:
            file.write(self.content.replace(old,new)); file.flush()
            return load_config(file.name)
    def test_current_config_owner_decisions_and_no_key_read(self):
        cfg=load_config(self.config)
        self.assertEqual(cfg.app['host'],'127.0.0.1'); self.assertEqual(cfg.app['port'],8770)
        self.assertTrue(cfg.policy.hedge_enabled); self.assertTrue(cfg.session_policy.speculative)
        # L-67/Q12: owner chọn thử PC3s qua config; các cổng/quỹ vẫn giữ.
        self.assertTrue(cfg.voice['speculative_stt']); self.assertEqual(cfg.voice['end_of_turn_silence_ms'],3000)
        self.assertEqual(cfg.session_policy.max_drafts,4)
        self.assertEqual(cfg.session_policy.speculative_cap_vnd,40)
        self.assertEqual(cfg.cost['daily_vnd'],20000)
        self.assertEqual(cfg.tts['chain'], tomllib.loads(self.content)['tts']['chain'])
    def test_reject_network_exposure_secret_paths_and_higher_caps(self):
        for old,new in [('127.0.0.1','0.0.0.0'), (SHOP_KEY_PATH,'/tmp/key'),
                        ('daily_vnd = 20000','daily_vnd = 20001'), ('settle_ms = 700','settle_ms = 450'),
                        ('max_drafts = 4','max_drafts = 5'), ('speculative_cap_vnd = 40','speculative_cap_vnd = 41'),
                        ('log_text = false','log_text = true'), ('key_path =','api_key ='),
                        ('server/brain/runtime-data/ledger.sqlite3','../../../outside.sqlite3')]:
            with self.subTest(new=new), self.assertRaises(ConfigError): self.altered(old,new)
    def test_fixture_geometry_and_reserve_includes_history_and_image(self):
        image=(ROOT/'tests/fixtures/terminal-error.jpg').read_bytes()
        w,h=jpeg_dimensions(image)
        self.assertLessEqual(max(w,h),1024)
        plain=float(reserve_request(RATES[MODEL],'fixture','',None,[],160))
        full=float(reserve_request(RATES[MODEL],'fixture','',image,[{'content':'fixture history'}],160))
        self.assertGreater(full,plain)
        with self.assertRaises(ProviderError): jpeg_dimensions(b'invalid')
    def test_missing_group_fails_closed_without_key(self):
        cfg=load_config(self.config)
        with tempfile.TemporaryDirectory(dir=ROOT/'server/brain') as folder:
            cfg=replace(cfg,cost={**cfg.cost,'ledger_path':str(Path(folder)/'ledger')})
            with self.assertRaises(ConfigError): RuntimeFactory(cfg,{'groups':[]})
    def test_trace_excludes_content_and_secrets(self):
        with tempfile.TemporaryDirectory(dir=ROOT/'server/brain') as folder:
            path=Path(folder)/'events.jsonl'
            trace=OperationalTrace(path,group='fixture',pricing_version='v1')
            trace({'type':'attempt_end','model':MODEL,'outcome':'timeout','prompt':'SECRET_TEXT','key':'SECRET_KEY'})
            text=path.read_text()
            self.assertNotIn('SECRET',text); self.assertIn('hour',text); self.assertIn('timeout',text)

    def test_metrics_keep_timeouts_and_missing_ttft(self):
        from server.brain.metrics import summarize
        rows = [{'type':'attempt_end','hour':'fixture','model':MODEL,'outcome':outcome,'ttft_ms':ttft}
                for outcome,ttft in [('complete',3000),('first_text_timeout',None)]]
        report = summarize(rows)[0]
        self.assertEqual(report['error_rate'],.5)
        self.assertEqual(report['timeout_rate'],.5)
        self.assertEqual(report['ttft_missing_n'],1)

    def test_web_default_1280_jpeg_is_accepted_for_reservation(self):
        # SOF0 header: metadata do trang gửi là1280x720; parser không decode ảnh.
        jpeg = b'\xff\xd8\xff\xc0\x00\x0b\x08\x02\xd0\x05\x00\x01\x01\x11\x00'
        self.assertEqual(jpeg_dimensions(jpeg),(1280,720))
        self.assertGreater(float(reserve_request(RATES[MODEL],'fixture','',jpeg,[],160)),0)

    def test_l27_default_and_lower_custom_cap_remain_configurable(self):
        default = self.altered('speculative_cap_vnd = 40', '# speculative_cap_vnd = 40')
        lower = self.altered('speculative_cap_vnd = 40', 'speculative_cap_vnd = 20')
        self.assertEqual(default.session_policy.speculative_cap_vnd,40)
        self.assertEqual(lower.session_policy.speculative_cap_vnd,20)

    def test_voice_commands_default_false_and_boolean_only(self):
        self.assertFalse(load_config(self.config).session_policy.voice_commands)
        self.assertTrue(self.altered('voice_commands = false','voice_commands = true').session_policy.voice_commands)
        self.assertFalse(self.altered('voice_commands = false','# voice_commands = false').session_policy.voice_commands)
        for value in ('1', '"false"'):
            with self.assertRaises(ConfigError):
                self.altered('voice_commands = false','voice_commands = '+value)

    def test_frame_change_hint_candidate_enabled_default_off_and_boolean_only(self):
        key='frame_change_hint = true'
        self.assertTrue(load_config(self.config).session_policy.frame_change_hint)
        self.assertFalse(self.altered(key,'# '+key).session_policy.frame_change_hint)
        self.assertFalse(self.altered(key,'frame_change_hint = false').session_policy.frame_change_hint)
        for value in ('1','"false"'):
            with self.assertRaises(ConfigError):
                self.altered(key,'frame_change_hint = '+value)

    def test_observe_l41_master_enabled_optout_and_thresholds(self):
        cfg=load_config(self.config)
        self.assertTrue(cfg.session_policy.observe)
        self.assertFalse(self.altered('observe = true', 'observe = false').session_policy.observe)
        self.assertEqual(cfg.observe_policy.observe_vnd,400)
        self.assertEqual(cfg.observe_policy.max_views,12)
        self.assertEqual(cfg.observe_policy.max_speeches,6)
        self.assertEqual(self.altered('view_cooldown_s = 60','view_cooldown_s = 90').observe_policy.view_cooldown_s,90)
        for old,new in [('observe = true','observe = 1'),('observe_vnd = 400','observe_vnd = 8000'),
                        ('stable_ms = 2000','stable_ms = true'),('max_views = 12','max_views = 0'),
                        ('tile_change_bp = 2500','tile_change_bp = 10001'),('hour_vnd = 7000','hour_vnd = nan')]:
            with self.subTest(new=new),self.assertRaises(ConfigError): self.altered(old,new)

    def test_dedicated_key_only_for_brain_tts_and_nested_paths_without_reading(self):
        self.assertEqual(SHOP_KEY_PATH,'~/.config/shopaikey/live-assistant.key')
        data=tomllib.loads(self.content)
        for section in ('brain','tts'):
            self.assertEqual(data[section]['key_path'],SHOP_KEY_PATH)
        with patch.object(Path,'read_text',side_effect=AssertionError('no file read')), \
             patch.object(Path,'open',side_effect=AssertionError('no file open')):
            parse_config(data,self.config)
            for section in ('brain','tts'):
                for value in ('~/.config/shopaikey/key','/tmp/key'):
                    with self.subTest(section=section,path=value),self.assertRaises(ConfigError):
                        parse_config({**data,section:{**data[section],'key_path':value}},self.config)
            with self.assertRaises(ConfigError):
                parse_config({**data,'tts':{**data['tts'],'chain':[{'key_path':'~/.config/shopaikey/key'}]}},self.config)

    def test_provider_readers_use_dedicated_path_only_offline(self):
        from server.brain.async_provider import read_shop_key
        from server.brain.providers import stream
        # Empty fixture stops before HTTP; neither key file is opened.
        for reader in (read_shop_key,lambda:next(stream('anthropic',MODEL,'fixture'))):
            with self.subTest(reader=reader), \
                 patch.object(Path,'read_text',autospec=True,return_value='') as read, \
                 patch('urllib.request.build_opener',side_effect=AssertionError('no HTTP')):
                with self.assertRaises(ProviderError):reader()
                read.assert_called_once_with(Path(SHOP_KEY_PATH).expanduser())

    def test_memory_l41_master_enabled_optout_and_thresholds(self):
        cfg=load_config(self.config)
        self.assertTrue(cfg.session_policy.memory)
        self.assertFalse(self.altered('memory = true', 'memory = false').session_policy.memory)
        self.assertEqual(cfg.memory_policy.retention_days,30)
        self.assertEqual(cfg.memory_policy.max_notes,20)
        self.assertEqual(cfg.memory_policy.memory_vnd,200)
        self.assertEqual(self.altered('retention_days = 30','retention_days = 7').memory_policy.retention_days,7)
        for old,new in [('memory = true','memory = 1'),('max_notes = 20','max_notes = true'),
                        ('max_notes = 20','max_notes = 0'),('memory_vnd = 200','memory_vnd = inf'),
                        ('max_file_bytes = 8192','max_file_bytes = 9000'),
                        ('max_content_chars = 1500','max_content_chars = 1501'),
                        ('cleanup_interval_s = 86400','cleanup_interval_s = 86401'),
                        ('memory_vnd = 200','memory_vnd = 1'),
                        ('confirm_ttl_s = 300','unknown_memory_key = 300')]:
            with self.subTest(new=new),self.assertRaises(ConfigError): self.altered(old,new)


class DrainConfigTests(unittest.TestCase):
    setUp=ConfigTests.setUp
    altered=ConfigTests.altered
    def test_l44_after_text_bound_default_and_validation(self):
        key='total_after_text_timeout_s = 30.0'
        self.assertEqual(load_config(self.config).policy.total_after_text_timeout_s,30)
        self.assertEqual(self.altered(key,'# '+key).policy.total_after_text_timeout_s,30)
        self.assertEqual(self.altered(key,'total_after_text_timeout_s = 12').policy.total_after_text_timeout_s,12)
        for value in ('11.9','30.1','0','-1','true','nan','inf','"30"'):
            with self.subTest(value=value),self.assertRaises(ConfigError):
                self.altered(key,'total_after_text_timeout_s = '+value)
    def test_l36_policy_defaults_and_rejected_thresholds(self):
        policy=load_config(self.config).policy
        self.assertEqual(policy.heavy_model,'claude-haiku-4-5-20251001')
        self.assertEqual(policy.light_model,'claude-haiku-5-5')
        self.assertEqual((policy.header_timeout_s,policy.stream_idle_timeout_s,policy.drain_timeout_s,policy.max_draining),(8,30,90,4))
        for old,new in [('max_draining = 4','max_draining = 5'),('drain_notice_interval_s = 60','drain_notice_interval_s = 59'),('max_draining = 4','max_draining = true'),
                        ('max_draining = 4','max_draining = 0'),('drain_timeout_s = 90','drain_timeout_s = inf'),
                        ('stream_idle_timeout_s = 30','stream_idle_timeout_s = 0')]:
            with self.subTest(new=new),self.assertRaises(ConfigError): self.altered(old,new)

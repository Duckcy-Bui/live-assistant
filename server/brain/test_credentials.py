"""T4.69: chọn key brain độc lập với TTS; chỉ mock filesystem/HTTP, không key thật."""
from copy import deepcopy
from pathlib import Path
import tempfile
import tomllib
import unittest
from unittest.mock import patch

import httpx

from server.brain.app_adapter import make_brain_factory
from server.brain.async_provider import AsyncProvider, read_shop_key
from server.brain.config import ConfigError, parse_config
from server.brain.credentials import BRAIN_KEY_PATH, BRAIN_KEY_PATHS, SHOP_KEY_PATH
from server.brain.ledger import BudgetLedger
from server.brain.providers import ProviderError, stream
from server.brain.test_app_adapter import PRICING, ROOT
from server.brain.test_runtime import MODEL, FakeProvider


class KeySchemaTests(unittest.TestCase):
    def setUp(self):
        self.path = ROOT / 'config/config.toml'
        self.data = tomllib.loads(self.path.read_text())

    def test_exact_two_paths_only_for_brain_and_defaults_unchanged(self):
        self.assertEqual(self.data['brain']['key_path'], SHOP_KEY_PATH)
        self.assertEqual(self.data['tts']['key_path'], SHOP_KEY_PATH)
        with patch.object(Path, 'open', side_effect=AssertionError('no file open')), \
             patch.object(Path, 'read_text', side_effect=AssertionError('no key read')):
            for path in BRAIN_KEY_PATHS:
                for form in (path, str(Path(path).expanduser())):
                    with self.subTest(path=form):
                        data = deepcopy(self.data); data['brain']['key_path'] = form
                        cfg = parse_config(data, self.path)
                        self.assertEqual(cfg.brain['key_path'], form)
                        self.assertEqual(cfg.tts['key_path'], SHOP_KEY_PATH)
            for section in ('brain', 'tts'):
                for value in ('~/.config/shopaikey/key', '/tmp/key', '', None, 1, [],
                              '~/.config/shopaikey/live-assistant-brain.key.bak'):
                    with self.subTest(section=section, value=value), self.assertRaises(ConfigError):
                        data = deepcopy(self.data); data[section]['key_path'] = value
                        parse_config(data, self.path)

    def test_new_key_is_not_allowed_for_tts_or_nested_sections(self):
        for section in ('brain', 'voice', 'cost', 'tts'):
            with self.subTest(section=section), self.assertRaises(ConfigError):
                data = deepcopy(self.data)
                data[section]['nested'] = [{'key_path': BRAIN_KEY_PATH}]
                parse_config(data, self.path)
        for value in (BRAIN_KEY_PATH, str(Path(BRAIN_KEY_PATH).expanduser())):
            with self.subTest(value=value), self.assertRaises(ConfigError):
                data = deepcopy(self.data); data['tts']['key_path'] = value
                parse_config(data, self.path)

    def test_readers_reject_old_key_before_read_or_http(self):
        with patch.object(Path, 'read_text', side_effect=AssertionError('no key read')), \
             patch('urllib.request.build_opener', side_effect=AssertionError('no HTTP')):
            for path in ('~/.config/shopaikey/key', '/tmp/key'):
                with self.subTest(path=path), self.assertRaises(ProviderError):
                    read_shop_key(path)
                with self.subTest(sync=path), self.assertRaises(ProviderError):
                    next(stream('anthropic', MODEL, 'fixture', key_path=path))
                with self.subTest(async_constructor=path), self.assertRaises(ValueError):
                    AsyncProvider(key_path=path)

    def test_missing_or_empty_selected_file_does_not_fall_back(self):
        for path in BRAIN_KEY_PATHS:
            for failure in ('missing', 'empty'):
                for sync in (False, True):
                    with self.subTest(path=path, failure=failure, sync=sync), \
                         patch.object(Path, 'read_text', autospec=True,
                                      side_effect=FileNotFoundError() if failure == 'missing' else None,
                                      return_value='') as read, \
                         patch('urllib.request.build_opener', side_effect=AssertionError('no HTTP')):
                        with self.assertRaises(FileNotFoundError if failure == 'missing' else ProviderError):
                            if sync: next(stream('anthropic', MODEL, 'fixture', key_path=path))
                            else: read_shop_key(path)
                        read.assert_called_once_with(Path(path).expanduser())


class RuntimeKeyTests(unittest.IsolatedAsyncioTestCase):
    async def test_app_adapter_to_real_provider_uses_selected_key_with_fake_http(self):
        conf = tomllib.loads((ROOT/'config/config.toml').read_text())
        for key_path in BRAIN_KEY_PATHS:
            with self.subTest(path=key_path), tempfile.TemporaryDirectory(dir=ROOT/'server/brain') as folder:
                data = deepcopy(conf); data['brain']['key_path'] = key_path
                ledger = BudgetLedger(Path(folder)/'ledger.sqlite3')
                with patch.object(Path, 'read_text', autospec=True, return_value='fixture-selected') as read, \
                     patch('server.brain.app_adapter.fetch_pricing', side_effect=AssertionError('no pricing HTTP')):
                    factory = make_brain_factory(data, pricing=PRICING, ledger=ledger, trace=lambda e: None)
                    provider = factory.provider_factory()
                    read.assert_not_called()
                    self.assertEqual(provider.key_path, Path(key_path).expanduser())
                    await provider.aclose()  # Default client chưa gửi request nào.
                    seen = []
                    def response(request):
                        seen.append(request.headers['authorization'])
                        return httpx.Response(200, headers={'content-type': 'text/event-stream'},
                                              content=b'data: {"type":"message_stop"}\n\n')
                    async with httpx.AsyncClient(transport=httpx.MockTransport(response)) as client:
                        provider.client = client; provider.owns_client = False
                        events = [e async for e in provider.stream(MODEL, 'fixture')]
                    self.assertEqual(seen, ['Bearer fixture-selected'])
                    self.assertEqual(events[-1].kind, 'done')
                    read.assert_called_once_with(Path(key_path).expanduser())
                    self.assertEqual(factory.config.tts['key_path'], SHOP_KEY_PATH)

    async def test_injected_no_argument_factory_remains_supported(self):
        conf = tomllib.loads((ROOT/'config/config.toml').read_text())
        conf['brain']['key_path'] = BRAIN_KEY_PATH
        with tempfile.TemporaryDirectory(dir=ROOT/'server/brain') as folder:
            ledger = BudgetLedger(Path(folder)/'ledger.sqlite3')
            fake = FakeProvider([0])
            factory = make_brain_factory(conf, pricing=PRICING, ledger=ledger,
                                         trace=lambda e: None, provider_factory=lambda: fake)
            self.assertIs(factory.provider_factory(), fake)

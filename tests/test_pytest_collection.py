"""Collect bằng config thật trong project giả, không chạy test/app/model."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


CONFIG = Path(__file__).with_name('pytest.ini')
ROOT = CONFIG.parents[1]
BOOTSTRAP = """
import os, sys
def offline(event, args):
    if event in ('socket.connect', 'socket.bind', 'socket.sendto', 'subprocess.Popen'):
        raise RuntimeError('collection_fixture_only')
    if event == 'open' and isinstance(args[0], (str, bytes, os.PathLike)):
        path = os.fsdecode(args[0])
        if path in (os.path.expanduser('~/.config/shopaikey/key'),
                    os.path.expanduser('~/.config/shopaikey/live-assistant.key')):
            raise RuntimeError('collection_no_keys')
sys.addaudithook(offline)
import pytest
class ConfigInfo:
    def pytest_sessionstart(self, session):
        print('QA_CONFIG=' + os.path.relpath(str(session.config.inipath), os.getcwd()))
raise SystemExit(pytest.main(sys.argv[1:], plugins=[ConfigInfo()]))
"""


class CollectionTempTests(unittest.TestCase):
    def test_many_basetemp_directories_are_skipped_during_collection(self):
        scratch = ROOT/'.scratch'
        scratch.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(prefix='collect-fixture-', dir=scratch) as folder:
            root = Path(folder)
            tests = root/'tests'
            tests.mkdir()
            config = tests/'pytest.ini'
            config.write_bytes(CONFIG.read_bytes())
            (root/'pytest.ini').write_bytes((ROOT/'pytest.ini').read_bytes())
            (tests/'test_visible.py').write_text('def test_visible(): pass\n')
            base = tests/'.pytest-tmp'
            # Hơn 2.000 thư mục như basetemp tích lại; chỉ một module bẫy.
            for i in range(256):
                leaf = base/str(i)
                for depth in range(8):
                    leaf = leaf/str(depth)
                leaf.mkdir(parents=True)
            (leaf/'test_poison.py').write_text("raise AssertionError('MUST_NOT_COLLECT_BASETEMP')\n")
            brain = root/'server/brain'
            brain.mkdir(parents=True)
            (brain/'test_visible.py').write_text('def test_visible(): pass\n')
            for name in ('runtime-data', '.pytest-tmp'):
                data = brain/name
                data.mkdir()
                (data/'loop').symlink_to('.', target_is_directory=True)
                (data/'test_poison.py').write_text("raise AssertionError('MUST_NOT_COLLECT_RUNTIME')\n")
            env = dict(os.environ, CUDA_VISIBLE_DEVICES='', PYTEST_DISABLE_PLUGIN_AUTOLOAD='1',
                       PYTHONDONTWRITEBYTECODE='1')
            for target, expected_config in ((tests, 'tests/pytest.ini'), (brain, 'pytest.ini')):
                with self.subTest(target=target.relative_to(root)):
                    result = subprocess.run(
                        [sys.executable, '-c', BOOTSTRAP, '--confcutdir', str(target),
                         '--collect-only', '-q', str(target)],
                        cwd=root, env=env, capture_output=True, text=True, timeout=10)
                    self.assertEqual(result.returncode, 0, result.stdout+result.stderr)
                    self.assertIn('QA_CONFIG='+expected_config, result.stdout)
                    self.assertIn('test_visible.py::test_visible', result.stdout)
                    self.assertIn('1 test collected', result.stdout)
                    self.assertNotIn('test_poison', result.stdout)

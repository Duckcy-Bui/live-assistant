"""Control âm: pin Q11 chỉ nhận đúng thay đổi L-67, không nới các byte khác."""
import json
from pathlib import Path
import sys
import traceback
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from server.brain.test_q11_candidate import Q11Tests


def main():
    config = ROOT / 'config/config.toml'
    raw = config.read_bytes()
    original = Path.read_bytes
    source = ROOT / 'server/brain/test_q11_candidate.py'
    guard_line, = [i for i, line in enumerate(source.read_text().splitlines(), 1)
                   if 'self.assertEqual(current,old.replace' in line]
    mutations = [
        ('comment_only', b'# L-17: im l', b'# L-17:  im l'),
        ('other_cap', b'speculative_cap_vnd = 40', b'speculative_cap_vnd = 39'),
        ('endpoint_not_L67', b'end_of_turn_silence_ms = 3000', b'end_of_turn_silence_ms = 4000'),
    ]
    results = []
    for name, before, after in mutations:
        assert raw.count(before) == 1
        changed = raw.replace(before, after, 1)

        def read(path):
            return changed if path == config else original(path)

        with patch.object(Path, 'read_bytes', read):
            try:
                Q11Tests().test_schedule_20_common_plus_c04_and_exact_cap_delta()
            except AssertionError as error:
                frames = [f for f in traceback.extract_tb(error.__traceback__) if Path(f.filename) == source]
                assert frames[-1].lineno == guard_line
            else:
                raise AssertionError('historical_config_pin_was_weakened')
        results.append(dict(control=name, rejected=True, guard_line=guard_line))
    assert config.read_bytes() == raw
    return dict(controls=results, source_config_unchanged=True, runtime='CPU_fixture_only')


if __name__ == '__main__':
    print(json.dumps(main(), indent=2))

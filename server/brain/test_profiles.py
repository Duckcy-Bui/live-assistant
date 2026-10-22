from pathlib import Path
import tempfile
import unittest

from server.brain.profiles import ProfileError, load_profiles
from server.brain.bench_distribution import percentiles


class ProfileTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=Path(__file__).parent)
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        (self.root / "system.md").write_text("  Chung  \n")
        text = 'version=1\ndefault_profile="chung"\nshared_system_prompt="system.md"\n'
        for key in ("code", "nestwidget", "viet-tai-lieu", "chung"):
            (self.root / f"{key}.md").write_text(f"  Riêng {key}\n")
            text += f'\n[profiles.{key}]\nname="{key}"\nsystem_prompt="{key}.md"\ninitial_prompt="STT_ONLY_{key}"\n'
        self.manifest = self.root / "manifest.toml"
        self.manifest.write_text(text)

    def test_merge_exact_and_stt_separate(self):
        catalog = load_profiles(self.root)
        self.assertEqual(catalog.get().id, "chung")
        for key, profile in catalog.profiles.items():
            self.assertEqual(profile.system_prompt, "Chung\n\nRiêng " + key)
            self.assertNotIn(profile.initial_prompt, profile.system_prompt)
        with self.assertRaises(TypeError):
            catalog.profiles["fake"] = catalog.get()

    def test_unknown_id_is_not_default(self):
        catalog = load_profiles(self.root)
        with self.assertRaises(ProfileError):
            catalog.get("unknown")

    def test_traversal_and_absolute_paths_rejected(self):
        original = self.manifest.read_text()
        for path in ("../system.md", str(self.root / "system.md")):
            self.manifest.write_text(original.replace('shared_system_prompt="system.md"', f'shared_system_prompt="{path}"'))
            with self.assertRaises(ProfileError):
                load_profiles(self.root)

    def test_symlink_escape_rejected(self):
        # Trỏ tới chính file test trong dự án, không đọc file cá nhân.
        (self.root / "outside.md").symlink_to(Path(__file__).resolve())
        self.manifest.write_text(self.manifest.read_text().replace('shared_system_prompt="system.md"', 'shared_system_prompt="outside.md"'))
        with self.assertRaises(ProfileError):
            load_profiles(self.root)

    def test_invalid_version_missing_file_and_byte_limits(self):
        original = self.manifest.read_text()
        for change in (original.replace("version=1", "version=2"), original.replace('"system.md"', '"missing.md"'),
                       original.replace("STT_ONLY_code", "ấ" * 101)):
            self.manifest.write_text(change)
            with self.assertRaises(ProfileError):
                load_profiles(self.root)
        self.manifest.write_text(original)
        (self.root / "code.md").write_text("x" * 2400)
        with self.assertRaises(ProfileError):
            load_profiles(self.root)

    def test_percentile_definition(self):
        self.assertEqual(percentiles([8, 1, 4, 3, 7, 5, 2, 6]),
                         {"n": 8, "p50_s": 4.5, "p90_s": 8, "max_s": 8})
        self.assertIsNone(percentiles([])["p50_s"])


if __name__ == "__main__":
    unittest.main()

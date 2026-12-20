import json
from pathlib import Path
import tempfile
import unittest

from sbat_core import PROFILES, PROJECT_DIRS, capped, init_project, new_file, rgba8_mib, write_json


class CoreTests(unittest.TestCase):
    def test_profile_order(self):
        for field in ("resolution_percent", "cycles_samples", "eevee_samples"):
            values = [getattr(PROFILES[name], field) for name in ("preview", "low-vram", "balanced")]
            self.assertEqual(values, sorted(values))
            self.assertTrue(all(value > 0 for value in values))

    def test_cap_never_raises(self):
        self.assertEqual(capped(12, 32), 12)
        self.assertEqual(capped(64, 32), 32)
        self.assertEqual(capped(0, 3), 0)

    def test_invalid_cap(self):
        with self.assertRaises(ValueError):
            capped(-1, 32)

    def test_rgba8_estimate(self):
        self.assertEqual(rgba8_mib(4096, 4096), 64.0)
        self.assertEqual(rgba8_mib(0, 4096), 0.0)

    def test_init_idempotent(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "project"
            self.assertEqual(len(init_project(root)), len(PROJECT_DIRS))
            self.assertTrue(all((root / rel).is_dir() for rel in PROJECT_DIRS))
            sentinel = root / "scenes" / "notes.txt"
            sentinel.write_text("keep")
            self.assertEqual(init_project(root), [])
            self.assertEqual(sentinel.read_text(), "keep")

    def test_init_conflict(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "scenes").write_text("keep")
            with self.assertRaises(NotADirectoryError):
                init_project(root)
            self.assertFalse((root / "assets").exists())

    def test_json_is_exclusive(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "report.json"
            write_json(path, {"a": 1})
            with self.assertRaises(FileExistsError):
                write_json(path, {"a": 2})
            self.assertEqual(json.loads(path.read_text()), {"a": 1})

    def test_output_suffix(self):
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaises(ValueError):
                new_file(Path(temp) / "scene.txt", ".blend")

    def test_missing_parent(self):
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaises(ValueError):
                new_file(Path(temp) / "missing" / "scene.blend", ".blend")

    def test_dangling_symlink_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "bad.json"
            try:
                path.symlink_to(Path(temp) / "does-not-exist")
            except (OSError, NotImplementedError):
                self.skipTest("symlinks not available")
            with self.assertRaises(FileExistsError):
                new_file(path, ".json")


if __name__ == "__main__":
    unittest.main()

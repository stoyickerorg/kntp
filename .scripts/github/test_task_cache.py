import hashlib
import io
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

from task_cache import install, seed


class SnapshotTest(unittest.TestCase):
    def test_import_only_verified_flat_task_keys(self):
        with tempfile.TemporaryDirectory() as work:
            for name in ("../outside", "cache.lock", "a" * 32):
                data = io.BytesIO()
                with zipfile.ZipFile(data, "w") as archive:
                    archive.writestr(name, b"example")
                payload = data.getvalue()
                digest = "sha256:" + hashlib.sha256(payload).hexdigest()
                folder = Path(work) / "cache"
                with self.assertRaises(ValueError):
                    install(payload, "bad", folder)
                if len(name) == 32:
                    install(payload, digest, folder)
                    self.assertEqual((folder / name).read_bytes(), b"example")
                else:
                    with self.assertRaises(ValueError):
                        install(payload, digest, folder)

    @patch("task_cache.fetch")
    def test_seed_only_for_cold_consumers(self, fetch):
        with tempfile.TemporaryDirectory() as folder, patch("task_cache.CACHE", Path(folder)):
            for job in ("apple", "linux", "cross", "metadata"):
                self.assertIn("Cold", seed(job, False))
            fetch.assert_not_called()
            fetch.return_value = "1234567890abcdef"
            self.assertIn("1234567890ab", seed("jvm", False))
            fetch.side_effect = ValueError("Invalid snapshot")
            self.assertIn("Cold", seed("android", False))
            (Path(folder) / ("b" * 32)).touch()
            self.assertEqual(seed("android", False), "PR fallback hit")
            self.assertEqual(seed("jvm", True), "PR exact hit")
            self.assertEqual(fetch.call_count, 2)

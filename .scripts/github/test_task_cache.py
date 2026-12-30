import hashlib
import io
import tempfile
import unittest
import zipfile
from pathlib import Path

from task_cache import install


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

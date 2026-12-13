"""QA del descargador con datos artificiales y red simulada."""
import hashlib
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from download_data import ensure_file, verify


class DownloadTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.content = b"example data"
        self.spec = ("example", len(self.content), hashlib.sha256(self.content).hexdigest())

    def test_download_and_reuse(self):
        with patch("download_data.urlopen", return_value=io.BytesIO(self.content)) as mock:
            ensure_file(self.root, "test.csv", self.spec)
            ensure_file(self.root, "test.csv", self.spec, check_only=True)
            mock.assert_called_once()
        verify(self.root / "test.csv", *self.spec[1:])

    def test_invalid_download_not_published(self):
        with patch("download_data.urlopen", side_effect=lambda *a, **kw: io.BytesIO(b"bad")):
            with self.assertRaises(RuntimeError):
                ensure_file(self.root, "test.csv", self.spec)
        self.assertEqual(list(self.root.iterdir()), [])

    def test_existing_invalid_file_not_overwritten(self):
        path = self.root / "test.csv"
        path.write_bytes(b"bad")
        with patch("download_data.urlopen") as mock:
            with self.assertRaises(ValueError):
                ensure_file(self.root, "test.csv", self.spec)
            mock.assert_not_called()
        self.assertEqual(path.read_bytes(), b"bad")

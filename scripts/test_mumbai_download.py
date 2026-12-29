"""Offline download tests. Run python -m unittest scripts.test_mumbai_download."""
import hashlib
import io
import shutil
import tempfile
import unittest
import uuid
from pathlib import Path
from unittest.mock import patch

from scripts.fetch_mumbai_data import fetch_archive


class ArchiveTests(unittest.TestCase):
    def setUp(self):
        tmp = Path(tempfile.gettempdir()) / f"nirbadh-test-{uuid.uuid4().hex}"
        tmp.mkdir()
        self.addCleanup(shutil.rmtree, tmp, True)
        self.dest = tmp / "archive.zip"
        self.addCleanup(self.dest.unlink, missing_ok=True)
        self.data = b"verified"
        self.src = dict(id="test", dest=self.dest, url="https://example.invalid/archive",
                        expected_bytes=len(self.data), expected_sha256=hashlib.sha256(self.data).hexdigest(),
                        expected_md5=hashlib.md5(self.data).hexdigest())

    def test_verified_download_and_cache(self):
        with patch("urllib.request.urlopen", return_value=io.BytesIO(self.data)) as request:
            self.assertTrue(fetch_archive(self.src)[0])
            self.assertFalse(fetch_archive(self.src)[0])
            request.assert_called_once()
        self.assertEqual(self.dest.read_bytes(), self.data)

    def test_bad_refresh_preserves_original(self):
        self.dest.write_bytes(self.data)
        for payload, error in [(b"short", "Size"), (b"too many bytes", "Size"), (b"tampered", "SHA-256")]:
            with self.subTest(payload=payload), patch("urllib.request.urlopen", return_value=io.BytesIO(payload)):
                with self.assertRaisesRegex(RuntimeError, error):
                    fetch_archive(self.src, force=True)
                self.assertEqual(self.dest.read_bytes(), self.data)
                self.assertEqual(list(self.dest.parent.iterdir()), [self.dest])

    def test_interruption_leaves_no_partial_file(self):
        with patch("urllib.request.urlopen") as request:
            request.return_value.__enter__.return_value.read.side_effect = [b"ver", TimeoutError()]
            with self.assertRaises(TimeoutError):
                fetch_archive(self.src)
        self.assertEqual(list(self.dest.parent.iterdir()), [])

    def test_invalid_cache_and_verified_replacement(self):
        self.dest.write_bytes(b"tampered")
        with patch("urllib.request.urlopen", return_value=io.BytesIO(self.data)) as request:
            with self.assertRaisesRegex(RuntimeError, "SHA-256"):
                fetch_archive(self.src)
            request.assert_not_called()
            self.assertTrue(fetch_archive(self.src, force=True)[0])
        self.assertEqual(self.dest.read_bytes(), self.data)

    def test_md5_pin_also_required(self):
        with patch("urllib.request.urlopen", return_value=io.BytesIO(self.data)):
            with self.assertRaisesRegex(RuntimeError, "MD5"):
                fetch_archive(dict(self.src, expected_md5="0" * 32))
        self.assertFalse(self.dest.exists())

    def test_connect_error_leaves_no_partial_file(self):
        with patch("urllib.request.urlopen", side_effect=OSError("network unreachable")):
            with self.assertRaisesRegex(OSError, "network unreachable"):
                fetch_archive(self.src)
        self.assertEqual(list(self.dest.parent.iterdir()), [])

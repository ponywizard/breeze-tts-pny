"""Voice archives are selected without requiring a user-supplied checksum."""
import hashlib
import io
from pathlib import Path
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'installer'))
from install import bundle
from breeze_pny.files import OPENER


class VoiceInstallChecks(unittest.TestCase):
    def test_local_https_and_optional_pin(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / 'voices.tar.gz'
            with tarfile.open(source, 'w:gz') as archive:
                entry = tarfile.TarInfo('example')
                entry.size = 2
                archive.addfile(entry, io.BytesIO(b'ok'))
            raw = source.read_bytes()
            digest = hashlib.sha256(raw).hexdigest()
            for pin in (None, digest):
                folder = bundle(source, pin, root, 'voice-packs')
                self.assertEqual((folder / 'example').read_bytes(), b'ok')
                with patch.object(OPENER, 'open', return_value=io.BytesIO(raw)) as download:
                    self.assertEqual(bundle('https://example.org/voices', pin, root, 'voice-packs'), folder)
                    download.assert_called_once()
            with self.assertRaisesRegex(ValueError, 'checksum mismatch'):
                bundle(source, '0' * 64, root, 'voice-packs')
            with self.assertRaisesRegex(ValueError, 'require HTTPS'):
                bundle('http://example.org/voices', None, root, 'voice-packs')
            with self.assertRaisesRegex(ValueError, 'require a release SHA'):
                bundle('https://example.org/runtime', None, root, 'runtimes')

"""Exercise the release recipe with small stand-ins for the binary assets."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'scripts'))
import build_dazzlings_pack as pack
from breeze_pny.bank import load_bank, resolve
from breeze_pny.files import unpack


class VoiceUpdate(unittest.TestCase):
    def test_selected_routes_and_assets(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / 'voices').mkdir()
            editor = SimpleNamespace(workspace=root, native_port=0)
            bank = dict(schema=2, characters=[], voices={}, adapters={}, legacy_speakers={
                '0': 'apple_bloom', '24': 'starlight_glimmer', '7': 'chrysalis'})
            files = {}
            for name in bank['legacy_speakers'].values():
                bank['characters'].append(dict(id=name, voice_id=name, route='breeze', settings={'lora': ''}))
                cache, audio = f'voices/{name}.breeze', f'references/{name}.wav'
                files[cache] = files[audio] = name.encode()
                bank['voices'][name] = dict(file=cache, reference_file=audio, ref_text=name,
                                            reference_sha256=hashlib.sha256(files[audio]).hexdigest(), source={})

            def register(port, identity, path, text, voices):
                (voices / (identity + '.breeze')).write_bytes(text.encode())

            def checked(path, digest):
                return path.name.encode()

            with patch.object(pack, 'register', register), patch.object(pack, 'checked', checked):
                pack.apply_selections(bank, files, root, root, editor)
            # The fixture uses filenames as audio. Give those bytes their actual digest.
            for v in bank['voices'].values():
                v['reference_sha256'] = bank['files'][v['reference_file']]
            files['voice-pack.json'] = json.dumps(bank).encode()
            first, second = root / 'one.tar.gz', root / 'two.tar.gz'
            pack.write_bundle(first, files)
            pack.write_bundle(second, files)
            self.assertEqual(first.read_bytes(), second.read_bytes())
            unpack(first, root / 'pack')
            result = load_bank(root / 'pack')
            for speaker, adapter in [(0, 'apple-bloom-step100'), (24, 'starlight-step100'), (7, '')]:
                row, _ = resolve(result, dict(speaker_id=speaker, text='Hi'))
                self.assertEqual(row['settings']['lora'], adapter)
            self.assertEqual(files['references/apple_bloom.wav'], b'apple_bloom')
            self.assertEqual(files['references/starlight_glimmer.wav'], b'starlight-vp5TDa4R.wav')
            self.assertEqual(files['voices/starlight_glimmer.breeze'], b'starlight_glimmer.breeze')
            for identity, letter in [('adagio_dazzle', 'd'), ('aria_blaze', 'a'), ('sonata_dusk', 'a')]:
                row, _ = resolve(result, dict(character_id=identity, speaker_id=-1, text='Hi'))
                self.assertEqual(row['settings']['lora'], '')
                self.assertEqual(files[f'references/{identity}.wav'], f'{identity}_{letter}.wav'.encode())
                self.assertEqual(files[f'voices/{identity}.breeze'].decode(), result['voices'][identity]['ref_text'])
            with self.assertRaises(ValueError):
                resolve(result, dict(speaker_id=-1, text='Hi'))

    def test_rejects_substituted_recording(self):
        with tempfile.TemporaryDirectory() as temp:
            wav = Path(temp) / 'adagio_dazzle_d.wav'
            wav.write_bytes(b'wrong take')
            with self.assertRaisesRegex(ValueError, 'differs from the audition'):
                pack.checked(wav, pack.DAZZLINGS['adagio_dazzle']['sha256'])

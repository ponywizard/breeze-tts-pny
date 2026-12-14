#!/usr/bin/env python3
"""Build the 20261214 voice pack from the November 23 release and selected auditions."""
import argparse
from contextlib import closing
import hashlib
import json
from pathlib import Path
import tarfile
import tempfile

from export_voice_pack import write_bundle
from experiment_pinkie_pitch import register
from breeze_pny.bank import load_bank
from breeze_pny.files import sha, unpack
from breeze_pny.voice_edit import VoiceEditor


BASE_SHA256 = 'a28026d68fce5f77478aa2b169bae19837a3c89dd65e6ac41f764f2e92505d89'
PPP = 'https://mega.nz/folder/jkwimSTa#_xk0VnR30C8Ljsy4RCGSig/file/'
LABELS = 'https://mega.nz/folder/gVYUEZrI#6dQHH3P2cFYWm3UkQveHxQ/file/MApXkQwZ'
ADAPTERS = {
    'apple_bloom': ('apple-bloom-step100', 'd261f4e55c3b57788fc956eada457330d4b8562d7f2c31a404f6a0e54c06f613'),
    'starlight_glimmer': ('starlight-step100', 'a57287bd6fd7781188f65bfb560e0d8533fd3127832de769fb5d4815114128da'),
}
STARLIGHT_WAV = '205a4e47568b0dc15d2bb0706396c1fe0dcb6d2552a801a15232eb6761395731'
STARLIGHT_CACHE = '0c550db8bd2915d1ac780558aaa42050bbc6f55ec43a2d5272ab894870a5b716'
# Preserve the exact conditioning text, including the archive's capitalization and spacing.
STARLIGHT_TEXT = "She sees the world in a totally different way Than any pony i've ever met."
DAZZLINGS = {
    'adagio_dazzle': {
        'name': 'Adagio Dazzle', 'take': 'D', 'timestamp': '00:12:55', 'node': 'D8xzWI5Y', 'sidecar': 'O55VHS5A',
        'sha256': '1f9ac30c35ff945fc484e0de595131919499182a2f7b5b42e472057fede0159c',
        'text': "Sorry. These pendants mean an awful lot to us. We'd just hate for anything to happen to them.",
    },
    'aria_blaze': {
        'name': 'Aria Blaze', 'take': 'A', 'timestamp': '00:42:28', 'node': 'ftwn2QrJ', 'sidecar': 'ShoH0Qra',
        'sha256': '5ed80e6581251688a836b97524108f8fe93b17c15d4014a4e24f2765cf0fa480',
        'text': ("But the Rain blossoms, or whatever they're called, aren't under our spell. "
                 "How exactly are we supposed to get to their magic?"),
    },
    'sonata_dusk': {
        'name': 'Sonata Dusk', 'take': 'A', 'timestamp': '00:02:23', 'node': 'mpwVXaTJ', 'sidecar': 'v5gxGA7L',
        'sha256': '9d61ada099074851848b88cccbe2d552ffafe16824f329752ef46e9a8180c1fb',
        'text': 'For realsies? Because I think this place is the worst.',
    },
}


def checked(path, digest):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError('Asset differs from the audition: ' + path.name)
    return raw


def apply_selections(bank, files, inputs, references, editor):
    rows = {row['id']: row for row in bank['characters']}
    for identity, (adapter, digest) in ADAPTERS.items():
        name = f'adapters/{adapter}.gguf'
        files[name] = checked(inputs / Path(name).name, digest)
        bank['adapters'][adapter] = name
        rows[identity]['settings']['lora'] = adapter

    # Apple Bloom already has the selected S05E17 WAV and cache in the pinned base pack.
    bank['voices']['apple_bloom']['source']['source_url'] = PPP + 'Xs4jXChJ'
    star = bank['voices']['starlight_glimmer']
    files[star['reference_file']] = checked(inputs / 'starlight-vp5TDa4R.wav', STARLIGHT_WAV)
    files[star['file']] = checked(inputs / 'starlight_glimmer.breeze', STARLIGHT_CACHE)
    star.update(reference_sha256=STARLIGHT_WAV, ref_text=STARLIGHT_TEXT,
                source={'episode': 'fim_s07e04', 'source_url': PPP + 'vp5TDa4R'})

    voices = editor.workspace / 'voices'
    for identity, take in DAZZLINGS.items():
        reference = references / f"{identity}_{take['take'].lower()}.wav"
        audio = f'references/{identity}.wav'
        cache = f'voices/{identity}.breeze'
        files[audio] = checked(reference, take['sha256'])
        register(editor.native_port, identity, reference, take['text'], voices)
        files[cache] = (editor.workspace / cache).read_bytes()
        source = {
            'episode': 'eqg_rainbow_rocks', 'source_url': PPP + take['node'],
            'transcript_url': PPP + take['sidecar'], 'annotation_url': LABELS,
            'notes': f"PPP Special source, {take['timestamp']}. Reviewed clean. Selected take {take['take']}.",
            'processing': 'Full FLAC converted to mono 24 kHz PCM16 at original timing and level.',
        }
        bank['voices'][identity] = dict(file=cache, reference_file=audio, ref_text=take['text'],
                                        reference_sha256=take['sha256'], source=source)
        # These profiles all use the same placeholder (-1). Route only by character ID.
        bank['characters'].append({
            'id': identity, 'name': take['name'], 'voice_id': identity, 'route': 'breeze',
            'settings': {'cfg_scale': 1, 'temperature': 0.7, 'depth_temperature': 0.7, 'lora': ''},
        })
    bank.update(id='curated-ponies-20261214', version='4')
    bank['files'] = {name: hashlib.sha256(raw).hexdigest() for name, raw in files.items()}


def build(base_pack, inputs, references, config, output_dir):
    if sha(base_pack) != BASE_SHA256:
        raise ValueError('Expected the published 20261123 voice pack')
    with tarfile.open(base_pack, 'r:gz') as archive:
        files = {entry.name: archive.extractfile(entry).read() for entry in archive}
    bank = json.loads(files.pop('voice-pack.json'))
    with closing(VoiceEditor(config)) as editor:
        if editor.config['model_sha256'] != bank['model_sha256']:
            raise ValueError('Select the Q8 base model used for the audition')
        editor.start_native()
        apply_selections(bank, files, inputs, references, editor)
    files['voice-pack.json'] = (json.dumps(bank, indent=2, sort_keys=True) + '\n').encode()
    output_dir.mkdir(parents=True, exist_ok=True)
    output = output_dir / 'breeze-pny-curated-voices-20261214.tar.gz'
    with tempfile.TemporaryDirectory(dir=output_dir) as temporary:
        staged = Path(temporary) / output.name
        write_bundle(staged, files)
        unpack(staged, Path(temporary) / 'check')
        load_bank(Path(temporary) / 'check')
        staged.replace(output)
    print(f'{sha(output)}  {output}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base-pack', type=Path, required=True)
    parser.add_argument('--inputs', type=Path, required=True, help='Step-100 GGUFs and selected Starlight WAV/cache')
    parser.add_argument('--references', type=Path, required=True, help='Dazzlings audition WAV directory')
    parser.add_argument('--config', type=Path, required=True, help='Stopped Q8 Companion installation')
    parser.add_argument('--output-dir', type=Path, default=Path('dist/voices-20261214'))
    build(**vars(parser.parse_args()))

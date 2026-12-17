#!/usr/bin/env python3
"""Test the actual mod loader against a clean, isolated copy of the exported game."""
import argparse
import filecmp
import json
import os
from pathlib import Path
import shutil
import subprocess
import time
import sys
import threading

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = json.loads((ROOT/'mods/breeze_tts_pny/mod.json').read_text())
MOD_VERSION = MANIFEST['version']
GAME_VERSION = MANIFEST['game_version']


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--game-release', type=Path, required=True)
    args = parser.parse_args()
    source = args.game_release.resolve()
    work = ROOT/'build/verify'
    release = work/'game'
    release.mkdir(parents=True, exist_ok=True)
    # A stale update pack from an older verification can mask the merged 0.4 release.
    for stale in release.glob('HomeEquestria-update-*.pck'):
        if stale.is_symlink() and not (source/stale.name).is_file():
            stale.unlink()
    # Deliberate allowlist: exclude the experimental playback/optimization packs.
    allowed = ['HomeEquestria.x86_64', 'HomeEquestria.pck', 'HomeEquestria-data.pck', 'override.cfg']
    allowed += sorted(p.name for p in source.glob('HomeEquestria-update-*.pck'))
    allowed += [p.name for p in source.glob('*.so')]
    for name in allowed:
        dest = release/name
        if dest.exists() and dest.samefile(source/name): continue
        if dest.is_symlink(): dest.unlink()
        if name.endswith('.pck'): dest.symlink_to(source/name)
        elif not dest.is_file() or not filecmp.cmp(source/name, dest, shallow=False):
            shutil.copy2(source/name, dest)
    bundled = source/'mods/bundled'
    if bundled.is_dir() and not (release/'mods/bundled').exists():
        (release/'mods').mkdir(exist_ok=True)
        (release/'mods/bundled').symlink_to(bundled, target_is_directory=True)
    pack = ROOT/f'dist/breeze_tts_pny-{MOD_VERSION}-linux-x86_64.pck'
    eyes = []
    for mode in ['enabled', 'disabled']:
        user = work/(mode+'-'+str(time.time_ns()))
        mods = user/'home-equestria-public/mods'
        mods.mkdir(parents=True, exist_ok=True)
        shutil.copy2(pack, mods/pack.name)
        config = mods/'mods.cfg'
        if mode == 'disabled':
            config.write_text(f'[mods]\ndisabled=PackedStringArray("{pack.name}")\n')
        elif config.exists():
            config.unlink()
        env = {**os.environ, 'XDG_DATA_HOME': str(user)}
        for key in ('EQ_PCM_STREAM', 'EQ_PCM_PLAYBACK', 'EQ_TALKING_AVATAR'):
            env.pop(key, None)
        command = [str(release/'HomeEquestria.x86_64'), '--headless', '--audio-driver', 'Dummy',
                   '--xr-mode', 'off', '--script', str(ROOT/'tests/smoke.gd'), '--']
        if mode == 'disabled': command.append('--disabled')
        result = subprocess.run(command, cwd=release, env=env, capture_output=True, text=True, timeout=150)
        log = result.stdout+result.stderr
        (work/f'{mode}.log').write_text(log)
        if result.returncode or 'SCRIPT ERROR' in log or 'BREEZE_MOD_SMOKE_DONE failures=0' not in log:
            raise RuntimeError(log)
        if f'BREEZE_GAME_VERSION {GAME_VERSION}' not in log:
            raise RuntimeError('The staged game is not the targeted release: '+log)
        eyes.append([line for line in log.splitlines() if line.startswith(('EYE_MESH ', 'EYE_SHADER ', 'UNIFORM '))])
        print(f'PASS: {mode}, actual exported game mod loader')
    if not eyes[0] or eyes[0] != eyes[1]:
        raise RuntimeError('Original and modded eye appearance differ')
    sys.path.insert(0, str(ROOT/'tests'))
    from fixture_server import create
    server = create()
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        user = work/('transport-'+str(time.time_ns()))
        mods = user/'home-equestria-public/mods'; mods.mkdir(parents=True)
        shutil.copy2(pack, mods/pack.name)
        env = {**os.environ, 'XDG_DATA_HOME': str(user)}
        for key in ('EQ_PCM_STREAM', 'EQ_PCM_PLAYBACK', 'EQ_TALKING_AVATAR'): env.pop(key, None)
        result = subprocess.run([str(release/'HomeEquestria.x86_64'), '--headless', '--audio-driver', 'Dummy',
            '--xr-mode', 'off', '--script', str(ROOT/'tests/transport.gd'), '--', str(server.server_port)],
            cwd=release, env=env, capture_output=True, text=True, timeout=150)
        log = result.stdout+result.stderr
        (work/'transport.log').write_text(log)
        if result.returncode or 'SCRIPT ERROR' in log or 'BREEZE_TRANSPORT_DONE failures=0' not in log:
            raise RuntimeError(log)
        expected = ['stream_fixture', 'wav_fixture', 'corrupt_fixture', 'spike', 'cancel_fixture', None, 'lily_valley', 'stream_fixture']
        if [r['character_id'] for r in server.requests] != expected:
            raise RuntimeError('Identity routing mismatch: '+str(server.requests))
        if server.warming_probes != 2:
            raise RuntimeError('Capability retry did not recover from the warming router')
        print('PASS: capability detection/recovery, Lily identity routing, live PCM, Spike director handoff, WAV fallback, corruption, cancellation, legacy server, prebuffer hint')
        server.requests.clear()
        user = work/('profile-routing-'+str(time.time_ns()))
        mods = user/'home-equestria-public/mods'; mods.mkdir(parents=True)
        shutil.copy2(pack, mods/pack.name)
        result = subprocess.run([str(release/'HomeEquestria.x86_64'), '--headless', '--audio-driver', 'Dummy',
            '--xr-mode', 'off', '--script', str(ROOT/'tests/profile_routing.gd'), '--', str(server.server_port)],
            cwd=release, env={**env, 'XDG_DATA_HOME': str(user)}, capture_output=True, text=True, timeout=150)
        log = result.stdout+result.stderr
        (work/'profile-routing.log').write_text(log)
        if result.returncode or 'SCRIPT ERROR' in log or 'BREEZE_PROFILE_ROUTING_DONE failures=0' not in log:
            raise RuntimeError(log)
        prefix = 'BREEZE_FORCED_PONESE_PROFILES '
        identities = json.loads(next(line.removeprefix(prefix) for line in log.splitlines() if line.startswith(prefix)))
        prefix = 'BREEZE_VOICE_ALIASES '
        aliases = json.loads(next(line.removeprefix(prefix) for line in log.splitlines() if line.startswith(prefix)))
        if aliases.get('twilight_sparkle') != 'purple_smart' or len(aliases) < 10:
            raise RuntimeError('Missing 0.4 character aliases')
        wire_ids = identities + [identity for identity in aliases for _ in range(2)]
        for path in ('/profiles-wav/tts', '/profiles/tts/stream'):
            if [r['character_id'] for r in server.requests if r['path'] == path] != wire_ids:
                raise RuntimeError('Forced-Ponese identity routing mismatch: '+str(server.requests))
        if server.requests != ([{'path': '/profiles-wav/tts', 'character_id': identity} for identity in wire_ids]
                               + [{'path': '/profiles/tts/stream', 'character_id': identity} for identity in wire_ids]
                               + [{'path': '/profiles-error/tts', 'character_id': identities[0]}]):
            raise RuntimeError('Unexpected TTS requests during profile routing checks: '+str(server.requests))
        print(f'PASS: all {len(identities)} forced-Ponese profiles and {len(aliases)} voice alias pairs route by identity over WAV and PCM; global settings, error fallback and other providers preserved')
        director_routing = {}
        for watch_party in (False, True):
            mode = 'watch-party' if watch_party else 'stock'
            server.requests.clear()
            user = work/('director-'+mode+'-'+str(time.time_ns()))
            mods = user/'home-equestria-public/mods'; mods.mkdir(parents=True)
            shutil.copy2(pack, mods/pack.name)
            setting = 'bundled_on' if watch_party else 'bundled_off'
            (mods/'mods.cfg').write_text(f'[mods]\n{setting}=PackedStringArray("watch_party")\n')
            result = subprocess.run([str(release/'HomeEquestria.x86_64'), '--headless', '--audio-driver', 'Dummy',
                '--xr-mode', 'off', '--script', str(ROOT/'tests/director_routing.gd'), '--', str(server.server_port)],
                cwd=release, env={**env, 'XDG_DATA_HOME': str(user)}, capture_output=True, text=True, timeout=150)
            log = result.stdout+result.stderr
            (work/f'director-{mode}.log').write_text(log)
            if result.returncode or 'SCRIPT ERROR' in log or 'BREEZE_DIRECTOR_ROUTING_DONE failures=0' not in log:
                raise RuntimeError(log)
            if f'BREEZE_DIRECTOR_WATCH_PARTY {json.dumps(watch_party)}' not in log:
                raise RuntimeError('Director compatibility check used the wrong mod state: '+log)
            prefix = 'BREEZE_DIRECTOR_PROFILES '
            routed = json.loads(next(line.removeprefix(prefix) for line in log.splitlines() if line.startswith(prefix)))
            expected = [{'path': path, 'character_id': identity}
                        for path in ('/profiles-wav/tts', '/profiles/tts/stream') for identity in identities]
            if routed != identities or server.requests != expected:
                raise RuntimeError('Real director identity routing mismatch: '+str(server.requests))
            director_routing[mode] = len(routed)
            print(f'PASS: real director _ready and {len(routed)} profiles over WAV/PCM ({mode}); configured client and earlier hooks preserved')
    finally:
        server.shutdown(); server.server_close(); thread.join()
    (work/'result.json').write_text(json.dumps({'enabled': True, 'disabled': True,
        'transport': True, 'voice_aliases': aliases, 'profile_routing': len(identities), 'director_routing': director_routing,
        'standard_extensions': True, 'game_version': GAME_VERSION,
        'eye_fields_match': len(eyes[0]), 'game_release': str(source)}, indent=2)+'\n')
    print(f'PASS: all {len(eyes[0])} eye mesh/shader fields match the unmodified game')


if __name__ == '__main__':
    main()

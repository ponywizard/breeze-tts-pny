# Breeze TTS PNY

**Game mod 0.1.4 for Home: Equestria 0.4.0.1** restores Breeze speech for background ponies including Dinky Doo and Ruby Pinch. Both current and previous pony IDs work with WAV and streaming requests. Existing Companion installations can keep their voice packs. [Build instructions](docs/BUILD.md)

## Breeze Companion 0.3.4

Generate and download speech, manage models, add or remove custom voices, and edit recordings in a local browser. The December 14 pack includes 143 voices and eight adapters, with the Dazzlings, Queen Chrysalis and updated Apple Bloom and Starlight Glimmer voices.

**Quest or another computer on your LAN** — Start `breeze-lan.cmd` on Windows or `breeze-pny serve --web --lan` on Linux. Use the PC’s LAN address in the game's MOSS URL, for example `http://<PC-LAN-IP>:18792/tts`. The browser stays local. [LAN setup and troubleshooting](docs/COMPANION.md#lan-hosting)

**Upgrading a shared browser** — Browser links are now plain by default. If you use `--web-host` to share controls, add `--web-token` to retain the private link. Anyone with browser access can edit voices and manage models.

## Downloads

Download [Breeze Companion 0.3.4](https://github.com/ponywizard/breeze-tts-pny/releases/tag/v0.3.4) for your platform and the shared [December 14 voice pack](https://github.com/ponywizard/breeze-tts-pny/releases/tag/voices-20261214).

| Platform | Companion files |
| --- | --- |
| Windows | `breeze-tts-pny-0.3.4-windows-x86_64.zip` and `breeze-pny-curated-voices-20261214.tar.gz` |
| Linux | `breeze-tts-pny-server-0.3.4-linux-x86_64.tar.gz` and `breeze-pny-curated-voices-20261214.tar.gz` |

The Windows ZIP includes Python, the native runtime and game mod **0.1.4**. Linux includes the native runtime and uses your installed Python 3.11+. Both platforms use the same voice archive. `SHA256SUMS` and the build receipts identify the release files.

For Home: Equestria, also install **game mod 0.1.4**, available in the same release and the [mod release](https://github.com/ponywizard/breeze-tts-pny/releases/tag/mod-v0.1.4):

| Platform | Game mod |
| --- | --- |
| Windows | `breeze_tts_pny-0.1.4-windows-x86_64.pck` |
| Linux | `breeze_tts_pny-0.1.4-linux-x86_64.pck` |

For upgrades, stop Companion, place the December 14 voice archive in the new package folder, and run setup with `--update` against the existing installation. [Upgrade instructions](docs/COMPANION.md#upgrade)

Reference management has been built into Companion since 0.3.0. The older [standalone Reference Management Utility](https://github.com/ponywizard/breeze-tts-pny/releases/tag/reference-manager-v0.1.0) remains available for older installations; it is not required for Breeze Companion.

You need an AVX2-capable x86_64 CPU and a working Vulkan GPU driver. Setup downloads a pinned model of about 3.6 GB; allow at least 6 GB of free space for the companion and its assets. Linux binaries require glibc 2.38+ and `GLIBCXX_3.4.32`. macOS and standalone Quest builds are not included.

## GPU memory

Measured on a **Radeon RX 6700 XT (12 GB, 11.98 GiB usable)** on Linux, with LLM/STT running on another machine.

**Earlier six-adapter pack, flatscreen (November 9):** the game and local Q8 Breeze peaked at **10.26 GiB total VRAM**, with **1.73 GiB minimum free** during active speech.

Earlier **PCVR with WiVRn** measurements:

| Setup | Sampled total VRAM peak | Minimum free VRAM |
| --- | --- | --- |
| Game, speech generated on another machine | 7.03 GiB | 4.96 GiB |
| Game + local Q8 Breeze loaded, speech still remote | 10.85 GiB | 1.14 GiB |
| Game + local Q8 Breeze generating speech | 10.97 GiB | 1.01 GiB |

These are whole-card measurements, including the desktop and VR runtime where used. The differences between the PCVR rows suggest budgeting **roughly 4 GiB beyond the game's own usage, plus spare capacity**, as a starting estimate for Q8 speech. Other local models, scenes and graphics settings also need room; rendering and speech share GPU compute time as well.

The November 5 PCVR captures used an earlier runtime with **one resident Rainbow LoRA**. The current-pack flatscreen result is a different workload, so the difference between those figures does not measure adapter overhead. [Measurement details and limits](docs/VALIDATION.md#gpu-memory-measurements) describe the test setup.

## Install

1. **Set up the companion.** Extract the companion archive and place the compressed December 14 voice pack in that folder. Run `setup.cmd` on [Windows](docs/WINDOWS.md) or `python3 installer/install.py` on [Linux](docs/SERVER.md). No checksum argument is needed.
2. **Start speech generation.** On Windows, run `breeze-companion.cmd`. On Linux, add `--web` to the installed `breeze-pny serve` command printed by setup. Wait for the model to be ready and leave the terminal open. API-only use remains available through `start-companion.cmd` or `breeze-pny serve`.
3. **Install the game mod, if using Home: Equestria.** In the game, open **Settings → Mods → Open mods folder**. Copy in the 0.1.4 `.pck` for your platform, available separately or in the Windows ZIP's `game-mod` folder. Replace the older Breeze pack so only one copy remains, then restart the game.
4. **Connect TTS.** Select the game's MOSS-compatible TTS provider, enable speech and automatic voices, and set the URL to **`http://127.0.0.1:18792/tts`**. Start the companion before loading a world. Your LLM/STT settings stay separate.
5. **Check a conversation.** Talk to a pony and check speech and mouth movement. Configure the settings in flatscreen first if that is easier before entering VR.

The MOSS label is the game's existing HTTP provider setting; the companion generates speech with Breeze.

Detailed instructions, offline installation, updates and troubleshooting: [Windows](docs/WINDOWS.md) · [Linux](docs/SERVER.md). To run the companion on a different computer, see [network setup](docs/SERVER.md#another-machine).

No suitable GPU? The [Colab notebook](docs/COLAB.md) runs the speech service on a Colab T4 GPU and gives an `https://` link (game mod 0.1.4 on the current game). Validated end to end on T4/CUDA through the public tunnel and in-game; the first-run CUDA build takes about 45–50 minutes.

A fresh game folder uses the game's usual saves. The optional Windows `prepare-playtest.cmd` helper creates a **separate disposable playtest profile**; it is not required for normal installation. See [isolated testing](docs/WINDOWS.md#optional-isolated-playtest).

## Compatibility and support

Use the supported game version and one copy of this mod. Remove earlier development PCM/playback/optimization packs before installing. Compatibility with other mods that replace speech or character scripts has not been established. Global Ponese and disabled-TTS settings still take precedence. Version 0.1.4 has automated coverage against the official Linux 0.4.0.1 build. Earlier manual observations and GPU measurements apply to 0.1.1 on game 0.3.0.

| Current update | Coverage |
| --- | --- |
| Linux release checks | Passed, including all 23 forced-Ponese profiles on WAV and PCM |
| Linux interactive flatscreen / PCVR | PCVR speech confirmed for Dinky Doo, Ruby Pinch and Purple Smart with an existing Companion |
| Windows flatscreen / PCVR | Released for user playtesting; not personally playtested on this update |

Windows reports will be investigated case by case. Earlier native playtests used an RX 6700 XT; other GPUs and driver combinations have less coverage. [Validation notes](docs/VALIDATION.md) distinguish current automated results from earlier manual observations.

Companion 0.3.4 passed Linux regression and Chromium browser tests with disposable fixtures. Physical Quest networking and native Windows testing remain open. [Earlier validation](docs/SERVER_VALIDATION.md)


For support, include your OS, GPU/driver, game/mod/companion versions, display mode and steps to reproduce. Companion logs are saved in its `logs` directory; include the matching `companion-*.jsonl` and `native-*.log`, plus the game's log when relevant. Review logs before posting: game logs can contain conversations and diagnostic logs can contain local file paths. Nothing is uploaded automatically.

## Disable or remove

Disable the mod in **Settings → Mods**, or remove its `.pck`, then restart the game. No save migration is required. Stop the companion with Ctrl+C; remove its installation folder to uninstall it. Caches from older mod versions under `user://mods/data/breeze_tts_pny/` can be removed while the game is closed; 0.1.4 uses the game’s own native libraries.

## Development and licenses

Builds and checks: [Linux](docs/BUILD.md) · [Windows cross-build](docs/WINDOWS-BUILD.md). Technical details: [architecture](docs/ARCHITECTURE.md) · [protocol](docs/PROTOCOL.md) · [voice packs](docs/VOICE_PACKS.md).

Original code is MIT licensed. Talking Avatar is by InterviewFlowAI. Breeze model weights, reference voices and adapters have separate terms; see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

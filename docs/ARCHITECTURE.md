# Runtime design

Game mod 0.1.4 targets Home: Equestria **0.4.0.1-maredev**. This game release already supplies framed PCM streaming, sentence grouping, live speech handoff, playback and Talking Avatar lip-sync. The mod uses those implementations and ships one narrow TTS subclass plus a client-selection entry hook for Breeze character routing.

## Script installation

The manifest's standard `extends` list installs `ext/tts_client.gd` over the game's TTS client. The current game loader handles compiled bases, remaps, later preloads and failed-extension rollback. The old private extension installer and character/playback backports have been retired.

Some earlier mods, including Watch Party, preload the conversation director before Breeze extends TTS. Its cached `TTS` constant then keeps the stock class even though later loads find the Breeze subclass. The entry node uses the game’s `Mods.on_node("group:conversation_director", ...)` hook after each director is ready. If its actual client is stale, the hook replaces that idle client with the current subclass, preserving configuration, output directory, debug state and render-finished signal connections. It cancels/removes the old client and leaves every earlier director hook in place. An already routed client is retained. This also runs when a world creates a new director after loading. The pack includes no replacement game scripts, native library or lip-sync model.

Disabling/removing the mod and restarting restores the game's own voice selection. Streaming and lip-sync remain available because they are game features. The mod adds no world-save fields and never edits character JSON files on disk.

## Character routing

For an HTTP(S) MOSS URL ending in `/tts`, the subclass copies the speaking profile, selects TTS for that request and sends the corresponding external voice ID. The mod preserves the game's streamed `character_id`. For WAV and servers without character discovery it calls the same `external_voice_id` helper. Both `purple_smart` and `twilight_sparkle` therefore use the `twilight_sparkle` recording. IDs outside the game’s compatibility map pass through unchanged. This overrides stock per-character Ponese modes, missing numbered voices and shared-speaker defaults for the full Breeze roster. It works on ordinary WAV requests before `/health` succeeds as well as on streamed requests. The original profile remains unchanged.

Global Ponese and disabled-TTS settings still take precedence. Other providers and endpoint formats retain stock voice selection. Synthesis, cancellation, error fallback, stream ownership, sentence grouping, playback and mouth analysis run through the game's original code.

## Release versions

The full game archive reports base project version `0.3.2-maredev`. Its cumulative patch reports `0.4.0.1-maredev`. The Windows playtest helper checks the effective version.

Game mod 0.1.4 maps current and earlier pony IDs to existing voices. Companion 0.3.4 adds a LAN launcher and optional browser authentication. The two have independent version numbers.

## Companion UI and model ownership

`serve --web` holds one installation lock through `Companion`. The game and management listeners share one `Router` and native renderer. `--lan` changes only the game listener. The management listener defaults to loopback and checks Host and Origin. `--web-token` adds a per-session token.

Generation, reference preparation/preview/activation and model load/unload/delete use the router's single operation lock. Model downloads run independently and expose job progress. Loading validates the catalog hash and dependencies before unloading the working model, then checks all native voice metadata before saving the selected model. Failure attempts to restart the previous model. Management and health listeners remain up while the native process changes.

`models.py` pins all seven hashes, byte sizes and one upstream revision. Voice-pack compatibility accepts exact legacy model pins or the explicitly enumerated quantizations of the same base/codec family. This is separate from checking the selected model's file integrity. The installer preserves the selected catalog variant, ports and auto-load setting across updates, and reuses the existing personal-reference migration checks.

The browser uses the same `/tts` implementation as API clients. Its Cancel button aborts that HTTP request, allowing the existing disconnect watcher to cancel native synthesis. Reference previews use the same native PCM reader and playback conversion. Applying or undoing a reference updates the shared router's bank immediately.

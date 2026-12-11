# SFX bank (Video Edit Lab 1.7.0)

54 sound effects rendered once with earshot 1.0.0 (`build_sfx_bank.py` in the parent folder), 48 kHz 24-bit, peak -1 dBFS.
Generated audio, not recordings someone else holds rights to: earshot states that everything it makes is free to use in any product.

`index.json` lists each sound: name, file, kind, tags, dur_s, onset_s, peak_s, attack_ms, lufs, true_peak_dbtp, source.

Kinds: impact (11), whoosh (11), riser (6), glitch (6), sub_drop (3), downlifter (2), swell (2), shutter (1), foley (12: sword draw/swing, cloth rustle/flap, footstep, crowd cheer, wind, glass break, punch, thunder, heartbeat, explosion).

Use: edl `"sfx": {"bank": true, "events": [[t, "impact"], [t, "impact", {"tags": "heavy,dark"}], [t, "foley", {"name": "sword_draw"}]]}`, or `fx.mix_sfx(..., bank=True)`. The PEAK of each sound sits on t. Without `"bank"` nothing changes: the 4 synth SFX in fx.py are used, and they stay the fallback for anything the bank lacks.

Add a sound: put a line in `BANK` in `build_sfx_bank.py`, then run `python build_sfx_bank.py --only <name>` (needs earshot; nothing else does).

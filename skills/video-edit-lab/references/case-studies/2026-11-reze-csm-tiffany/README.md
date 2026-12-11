# Reze edit: "CSM x Tiffany Day" (phonk, 132 BPM half-time), Nov 2026

**Brief:** Reze (Chainsaw Man) AMV from a 60 fps Twixtor pack (32 clips, letterboxed 2.4:1) plus a clean-voice clip file used as SFX. Full song (66 s), 16:9 1080p60. High music reactivity. Black frames on the opening mute gaps.

**Music map** (`music_map_reze.json`, `music_map_reze.png`): chops 0-2.3 s (mute gaps 0.533-1.167 and 1.650-2.300); vocal intro 2.3-21.6; silence and pickups 21.6-25.8 (loudest pickups 24.20, 24.54, 25.05); drop 1 at 25.84; stop 40.85-41.45; groove B; riser 46.75-49.4 (bass out); drop 2 at 49.47 (about 45% louder); final hit 63.55; 808 tail to about 65.5. The drumless intro broke the full-track grid: each drop was mapped separately (grid anchor 25.836, drop 2 exactly 13 bars later).

**v1** (`scripts/render_reze_v1.py`, `v1_sheet.jpg`): clip/black/clip/black hook with voice lines; letterboxed warm intro with a REZE scramble title; black countdown with 3-2-1 on the pickups; full-frame red/teal drops cut on the 808 pulse; freeze-and-drain stop; riser into the choker-pin flash; BOOM stamp; underwater ending with the handle. 62 cuts, 0 unplanned jumps.

**What we learned after v1:** a pro reference on the same song (NAYDEH, audited; `reference_3to5s.jpg` shows its 3-5 s opener) revealed that the intro is vocal-driven and that each section should get its own colour world, with a clean bloom look and a held-back drop 1. Those techniques became fx.py v4 / render_edit v4 and `references/playbook.md`.

**Open decisions for v2:** hard vs calm drop 1; which non-lyric words go on the vocal accents.

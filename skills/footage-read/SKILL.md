---
name: footage-read
description: Use when the user wants raw clips prepared or understood for an edit - split a compilation or Twixtor pack into clips, catalog sheets, camera moves and motion direction, find a scene, pick hero shots, or say which clips fit a section. Part of Video Edit Lab; for a full edit use video-edit-lab.
---

# Footage read (Video Edit Lab sub-skill)

The shared kit (scripts, references, learnings) lives in the main skill folder `video-edit-lab` next to this skill's folder (installed: `${CLAUDE_PLUGIN_ROOT}/skills/video-edit-lab/`; editable source on the PC: `Cowork001/03-skills/video-edit/skills/video-edit/`, newer learnings). Read sections 0, 2 of `references/learnings.md` (source when the PC is connected, else the bundled copy).

## Steps
1. Probe every file (size, fps, duration; note native high-fps/Twixtor). Crop-fill letterboxed sources later (no black bars).
2. `python3 scripts/segment_clips.py file.mp4 --out seg/<name>/` per file; scan clips > 3-4 s for missed dissolves/swaps (learnings 2).
3. `python3 -I scripts/clip_profile.py file.mp4 --clips seg/<name>/<name>_clips.json --out prof/` -> camera move, subject vector, speed + `motion_rank`, key, hues, punch-in headroom, flashes, uses, vectors sheet.
4. Look at the catalog and vectors sheets and fill by eye: shot size, angle, emotion, story beat, motifs, hero shots (`guides/footage-clips.md`, `guides/creative-analysis.md` step 2). Fire/smoke can read as shake: check.
5. Requested moments: 1-5 fps scan sheets across every file before saying a moment is missing.
5b. Audio-source check of every file (spectrogram + cut lines): dialogue, original SFX, music bed or silence (`guides/sfx-design.md` step 0).
5c. Clear screen direction -> a `vector` [dx, dy] per clip for the motion bridges.
6. Any planned window: `window_check` (inside one clip, >= 3 frames from a cut, continuous).

## Output
`catalog.md` + `prof/<name>_profile.md` with eye columns, hero shots, motifs and a coverage map (which sizes, emotions, directions, speeds exist and which are missing).

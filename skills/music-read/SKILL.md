---
name: music-read
description: Use when the user only wants a song or track analysed for editing - tempo, beat grid, drop, vocals, mute gaps, sections, mood and sound texture, or a music map/graph - without building the edit yet. Part of Video Edit Lab; for a full edit use video-edit-lab.
---

# Music read (Video Edit Lab sub-skill)

The shared kit (scripts, references, learnings) lives in the main skill folder `video-edit-lab` next to this skill's folder (installed: `${CLAUDE_PLUGIN_ROOT}/skills/video-edit-lab/`; editable source on the PC: `Cowork001/03-skills/video-edit/skills/video-edit/`, newer learnings). Read sections 0, 1 of `references/learnings.md` (source when the PC is connected, else the bundled copy).

## Steps
1. Trim the exact window to a WAV (`guides/music-analysis.md` step 1). Ask for the window if it isn't given (default: the whole file).
2. `python3 scripts/audio_map.py track --start S --dur D --fps 60 --out map/` -> check `grid_confidence` >= 3 and `snare_dominance` >= 1.4; cross-check `candidate_drop` against the first big sub/808 jump in `bar_features` (learnings 1).
3. `python3 -I scripts/music_mood.py trim.wav --map map/ --out mood/` -> texture, energy and mood per phrase (candidates); each phrase also carries `sub_share` and `flatness` (evidence, no labels yet). Optional: `python3 scripts/audio_measure.py trim.wav --check music` for LUFS, LRA, band energy, noise floor.
4. Check every section for vocals and list mute gaps from a 60 fps dB scan (< -45 dB, >= 5 frames).
5. Describe the track in words: genre, groove pocket, energy arc, signature sounds, vibe sentence (`guides/creative-analysis.md` step 1). Non-trap genres: `playbook.md` section 10.
6. Send the graph, a section table, the vibe-point list and the mood table, and **ask the user to confirm the drop by ear**.

## Output
`map/` (music_map.json, envelopes.npz, music_graph.png) + `mood/music_mood.md` + a short summary. Never decide a low-confidence drop alone. Log new lessons in learnings.md (topic 1).

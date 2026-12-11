---
name: reference-breakdown
description: Use when the user shares a reference edit someone else made and wants it broken down - its cuts and sync, audio reaction, every transition and effect, how to replicate it, and what to learn from it. Part of Video Edit Lab; for building our own edit use video-edit-lab.
---

# Reference breakdown (Video Edit Lab sub-skill)

The shared kit (scripts, references, learnings) lives in the main skill folder `video-edit-lab` next to this skill's folder (installed: `${CLAUDE_PLUGIN_ROOT}/skills/video-edit-lab/`; editable source on the PC: `Cowork001/03-skills/video-edit/skills/video-edit/`, newer learnings). Read sections 0, 8, 11 of `references/learnings.md` (source when the PC is connected, else the bundled copy).

## Steps
Follow `references/guides/reference-breakdown.md`:
1. `python3 -I scripts/reference_analyze.py ref.mp4 --out refaudit/ [--focus a-b]`: cut_sync (main cuts on a hit), colour, camera, overview + focus sheets, `av_plot.png` (spectrogram: read voice/drops you can't hear). Trust `av_offset_s` only when its r is clearly above r at zero; cross-correlate its audio if it uses our song. `music_features.py refaudit/ref_audio.wav --cues refaudit/cues_master.json` names risers, slams, `hold` and `repeat` figures.
1b. `python3 -I scripts/motion.py check ref.mp4 --out refaudit/motion/`: speed around cuts, wind-up ratio and the speed graph show how it moves.
2. Numbers find WHEN, eyes find WHAT: labelled frame sheets of the focus windows.
3. Name each technique against `references/fx-library.md` and `techniques.md` (have / new / approx / no); also note its creative logic: mood per section, motion vectors, shot sizes, what motivated each transition.
4. Name each reel's signature device and its repeat clock (playbook 15). Audit doc (Docs artifact; several reels = one section each + a cross-reel table) + replication table + replicability %. New techniques go to fx-lab (build, test, add to the library and catalog).

## Output
Audit doc link, technique list with status, lessons for learnings.md (topic 8).

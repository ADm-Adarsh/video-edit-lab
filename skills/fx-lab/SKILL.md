---
name: fx-lab
description: Use to choose, build, test or add a specific transition or effect - which transition fits this cue, add a glitch/shatter/eye dive/VHS/colour pop/text/SFX to an edit, recreate an effect from a reference, or build and test a new technique on real footage. Part of Video Edit Lab; for a full edit use video-edit-lab.
---

# FX lab (Video Edit Lab sub-skill)

The shared kit (scripts, references, learnings) lives in the main skill folder `video-edit-lab` next to this skill's folder (installed: `${CLAUDE_PLUGIN_ROOT}/skills/video-edit-lab/`; editable source on the PC: `Cowork001/03-skills/video-edit/skills/video-edit/`, newer learnings). Read sections 0, 4, 6, 11 of `references/learnings.md` (source when the PC is connected, else the bundled copy).

## Choose
1. Name the cue (musical moment) and the motivation (sound texture or camera move in the clip). No cue, no effect.
2. Look it up in `references/fx-library.md` (44-item study + extras: purpose, feel, music/mood tuning, edl key) and `playbook.md` sections 6-8; strengths in `effects.md`; catalog in `techniques.md`.
3. Match the section's mood family; avoid repeating the same graphic transition back to back.

## Build and test
- Existing keys: slot `in` / `out` / `look` and top-level keys in `scripts/render_edit.py` (v1-v4 in fx.py, v5 in `scripts/fx_lab.py`: 23 transitions, 20 looks).
- Quick test on two real frames: `python3 -I scripts/fx_lab.py a.png b.png out/` (4-step strip per transition, before/after per look), then `render_edit.py --test` stills at the cue.
- Motion (camera, bridges across cuts, curves, recoil hits, velocity ramps): `guides/motion-graphs.md`, `scripts/motion.py` (`python3 -I scripts/motion.py curves out.png` plots every curve); transitions take `"ease"`.
- Text: `guides/typography.md` (never song lyrics; placement with `scripts/text_place.py`). Colour: `guides/color-grade.md`. Masks: `guides/masking-roto.md`. SFX: `guides/sfx-design.md`.
- New technique: add the function to `fx_lab.py` + its name to `LAB_TR` / `LAB_LOOKS` (render_edit picks it up), test on real footage, add rows to `fx-library.md`, `techniques.md` and, if it changes a choice, `playbook.md`; log the lesson in learnings.md (topic 4).

## Output
The edl change or new function, test stills (paths), and what to check by eye with timestamps.

---
name: render-deliver
description: Use to render an approved edit (preview or full 1080p60), quality-check it, deliver the versioned file to the user's folder and close the learning loop - "render it", "check the render", "export", "deliver v3". Part of Video Edit Lab; for planning or building the edit use video-edit-lab.
---

# Render and deliver (Video Edit Lab sub-skill)

The shared kit (scripts, references, learnings) lives in the main skill folder `video-edit-lab` next to this skill's folder (installed: `${CLAUDE_PLUGIN_ROOT}/skills/video-edit-lab/`; editable source on the PC: `Cowork001/03-skills/video-edit/skills/video-edit/`, newer learnings). Read sections 0, 9, 11 of `references/learnings.md` (source when the PC is connected, else the bundled copy).

## Steps (`guides/edit-qa.md`, `references/qa-delivery.md`)
0. Gate: `python3 -I scripts/edl_lint.py edl.json [--lyrics ...]` -> 0 errors (WARNs fixed or justified).
1. `render_edit.py --test` stills at every cue type -> `--preview` -> full render in the background (parallel `--range` parts, concat, mux audio once; ~25 s wall time per edit second with masks).
2. QA: ffprobe spec, window_check 0 violations, cut-detector on the render, luma scan, contact sheets, masks/text, every effect maps to a cue, **creative QA** (Why column, shot sizes, vectors, mood budget, breathing stretch, fresh-recipe check).
2b. Motion report: `python3 -I scripts/motion.py check render.mp4 --edl edl.json --out qa/` (stillness, speed around cuts, wind-up, peak offset, frozen runs, speed_graph.png); stills at cut -1..+2 for mirrored doubles.
2c. **Delivery gate (every version):** `sync_audit.py` (>= 65% on-onset, lag 0/+1 f), `anomaly_scan.py --cues --edl --from --to --gaps` (review; fix real, list planned), `pace_report.py --cues` (fix or justify SLOW windows), `audio_measure.py render.mp4 --check deliver` (LUFS ~-14, true peak <= -1 dBTP, no clipping, faded end), frame count after every pass. Revisions: change only what was asked; re-render only the changed window (`--range`, splice from start-1) or the intro.
3. Deliver: 6 Mbps encode -> SendUserFile -> device_commit_files as `<edit>_vN_60fps.mp4`; never overwrite. Reply with a time -> music cue -> edit table, the motion report line, the gate numbers and honest limits (you can't watch or hear it; say what to check at which timestamps).
4. Learn: append lessons to learnings.md (source folder), update the case study and the project status.

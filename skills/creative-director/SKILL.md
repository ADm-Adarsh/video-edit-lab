---
name: creative-director
description: Use to plan an edit once the music and clips are known - the Director's Vision, mood and pacing per section, which transitions and effects suit this song and these clips, shot order, the storyboard and edl.json - or when the user asks "what should this edit feel like" or "which transitions fit". Part of Video Edit Lab; for the whole pipeline use video-edit-lab.
---

# Creative director (Video Edit Lab sub-skill)

The shared kit (scripts, references, learnings) lives in the main skill folder `video-edit-lab` next to this skill's folder (installed: `${CLAUDE_PLUGIN_ROOT}/skills/video-edit-lab/`; editable source on the PC: `Cowork001/03-skills/video-edit/skills/video-edit/`, newer learnings). Read sections 0, 3, 4, 10, 11 of `references/learnings.md` (source when the PC is connected, else the bundled copy).

## Needs
A music map + mood read (music-read) and a clip catalog + profile (footage-read). If missing, run those first.

## Steps
1. Read `playbook.md` (sections 6-11 decide between the defaults in 1-5; 13 = motion graphs) and `fx-library.md`.
1b. Style profile: `python3 -I scripts/style_profile.py --archetype .. --mood .. --era .. --persona ..` + a 3-sentence manifesto (`guides/creative-analysis.md` step 0) + theme bible + character row (`guides/creative-analysis.md`, v1.5.0). Read `cues.json` (`cues_master.py`) and `features.json` (`music_features.py`): one tiered answer per musical event (playbook 14) and a rising pace curve.
2. Creative read (`guides/creative-analysis.md`): vibe sentence, literal vs contrast per section, motion targets and vector plan, transition motivation (sound or camera move), effect budget by mood, shot-size plan, coverage gaps, fresh-recipe check against the last 1-2 case studies.
3. Pick transitions/effects from `fx-library.md` by motivation and mood family; one showcase per section; hard cut by default.
4. Storyboard as a Docs artifact (`guides/sync-pacing.md`): Director's Vision on top, colour chapter per section, shot table with a **Why** column (cue + footage + mood), effect-trigger table, hero cuts, coverage gaps, limits. Taste calls (cutouts, tag, looks) get a 3 s A/B preview before a full version. Get a go (skip only in "just the output" mode and say what you chose).
5. Write `edl.json` (schema in `scripts/render_edit.py`): `"motion":"v2"`, motion_family/defaults and texture from the profile; slot `vector`, `cue`/`why`, `hits`, `ramp` where they apply. Then `python3 -I scripts/motion.py plan edl.json --map map/ --profile style_profile.json` (bridges per cut; storyboard gets the summary) and `python3 -I scripts/edl_lint.py` (0 errors). Every slot passes `window_check` (incl. pre-roll and ramp source lengths).
6. Copy plan (every text item's purpose; `text_place.py` positions) and the audio column (`guides/sfx-design.md`) go in the storyboard.

## Output
Storyboard link, edl.json path, open questions. Don't start the full render (render-deliver does).

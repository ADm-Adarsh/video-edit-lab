<!-- Topic guide of the Video Edit Lab skill (sync-pacing). Scripts: ../../scripts/. Catalog: ../techniques.md. Where to use what: ../playbook.md. Lessons go in ../learnings.md only. -->

# Sync, pacing, time mapping and story

**Covers:** Plans the edit's timing and story: beat sync, pacing by phrase, tempo feel, cut density, time remapping and speed ramps (velocity), freeze/stutter, speed drafts, storytelling arc and the storyboard/EDL. Use for "storyboard", "plan the edit", "pacing", "speed ramp", "velocity", "time remap", "beat sync", or after music analysis and footage prep.


## Steps
0. Start from the creative read (`guides/creative-analysis.md`): the Director's Vision (logline, vibe sentence, pacing strategy, colour treatment, section table, hero cuts) goes at the top of the storyboard.
1. Story arc: 3-5 chapters that follow the song's sections; the last shot mirrors how the music ends.
2. Density per section (change only at phrase starts): calm holds >= 1.6 s; groove = one cut per felt pulse; hyper cuts (0.2 s) only in 1-bar rolls/fills; ~1-1.3 cuts/s overall for long instrumentals. Short (10-15 s) vocal hype edits may reach ~3 events/s if every event sits on an accent.
3. Vibe points get the strongest edit each (effect map: playbook section 1a). Leave a clean beat after big impacts and one effect-light stretch before the climax.
4. Time remapping per slot: `"speed": [[u, speed], ...]` (u = 0..1 across the slot). For hit clips from >= 48 fps packs prefer slot `"ramp"` (motion v2: eased 3-phase, fitted to the source; guides/motion-graphs.md). Patterns: build 1.0 -> 2.0; impact 2.0 for 4 frames -> 0.25; intro 0.75 -> 1.6; freeze = 0. Reverse = pre-render the window with ffmpeg `reverse` and use it as a source. Interpolation (`flow_interp`) only below 0.9x on slow shots.
5. Speed drafts (interpreted as fast ramp drafts; confirm the term): try 2-3 knot sets in `--preview --range` before committing.
6. Write the storyboard as a Docs artifact: music map, arc, effect-trigger table, shot table (time, cue, clip, transition, effects, mask, colour), colour plan, hero moments, limits. Add a **Why** column to the shot table (music cue + footage reason + mood reason) and the coverage gaps with workarounds. Get a "go".
7. Turn the storyboard into `edl.json` (schema in `scripts/render_edit.py`). Every window passes `window_check`.

## Rules
- Cuts are placed 1 frame early automatically (hype); for laid-back tracks shift slot times 2-3 frames late.
- Half-time tracks: cut on the felt pulse, not every beat.
- Every slot names its cue. If you can't name it, merge the slot.
- **Breathe:** follow a dense, fast-cut section with at least one lingering, steady shot (>= 1.6 s) before the next build.
- Density follows the section's mood row (playbook section 6), not the previous edit's numbers.
- Every slot needs a Why. A slot whose only reason is "it worked last time" is replaced or merged.

## Motion plan (v1.4.0)
- Edls use `"motion":"v2"`: every cut gets a bridge (one speed spike, velocity-matched). Run `scripts/motion.py plan` after the shot list; the storyboard shows the summary (kinds per section + overrides), not every row.
- Storyboard columns: time | cue | clip (+ vector) | bridge/transition + curve | effects | mask | colour | text | audio layer | Why.

## One cue list + pace curve (v1.5.0)
- `cues_master.py` = the only cue source for every pass (perceptual flux at 60 fps, T1/T2/T3; `--tail-from` for soft outros). Never let a pass run its own detector.
- Name speeds in note values from the fitted grid (1/16, 1/32), never "every N frames".
- Picture rate follows music density per 3 s and never falls in the climax; raise it with impact frames / 8th punch / exposure ticks before adding cuts (playbook 14).
- After the final hit: one shot, one element per tail note.

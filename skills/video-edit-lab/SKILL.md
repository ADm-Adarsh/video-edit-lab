---
name: video-edit-lab
description: Use when given raw anime/video clips plus a music track and asked for a video edit, music edit, AMV, beat-synced edit, music video or reel edit, or to break down a reference edit or add effects, transitions, text, colour or SFX to one. Builds it in code at 1080p60 and keeps learning. Runs the whole pipeline and hands single stages to its sub-skills and agents.
---

# Video Edit Lab (v1.9.0)

Raw footage + a track -> a beat-synced edit rendered in code (ffmpeg + OpenCV + numpy) at 1080p60. One kit: music analysis, creative read, style profile, clip prep, motion graphs (camera + transitions + velocity), typography, colour, masks, paper-cut, FX, SFX, reference breakdowns, render, QA. **Self-improving:** read the learnings before a job, write new ones after.

## The kit
Files sit next to this SKILL.md (`${CLAUDE_PLUGIN_ROOT}/skills/video-edit-lab/`). Editable source with the newest learnings: `Cowork001/03-skills/video-edit/skills/video-edit/` on the user's PC. Read learnings from the source when connected, else the bundled copy; write every update to the source, then repackage (cowork-plugin skill) when the user wants the installed copy refreshed. If neither copy is reachable, say so and ask the user to connect the folder.

**Read at the start:** `references/learnings.md` (section 0 + your stage's topics) and `references/playbook.md`. Everything else on demand:
| Need | File |
|---|---|
| Which technique where (by section, cue, footage, mood, sound texture, camera move, genre, coverage, motion graphs) | `references/playbook.md` |
| Transitions/effects by job (purpose, cue, feel, tuning, edl key) | `references/fx-library.md` |
| Topic steps and rules | `references/guides/<topic>.md`: creative-analysis, motion-graphs, music-analysis, footage-clips, sync-pacing, transitions, typography, color-grade, masking-roto, papercut-collage, motion-effects, textures-overlays, sfx-design (audio layers), reference-breakdown, edit-qa |
| Look up one technique or default strength | **search** `references/techniques.md` / `references/effects.md` (grep the name; don't read whole) |
| Intake questions, render/QA/delivery checklist | `references/intake.md`, `references/qa-delivery.md` |
| Presets (data, read by scripts) | `presets/`: curves, archetypes, personas, eras, fonts, user_adarsh |
| Finished jobs (examples, not templates) | `references/case-studies/` |
| Full wording of old lessons (rarely) | `references/learnings-archive.md` |

**Scripts** (`scripts/`, run with `python3 -I`; read a script's docstring, not its body): `audio_map.py` (music map + envelopes + graph), `music_mood.py` (texture/mood per phrase), `segment_clips.py`, `window_check.py`, `clip_profile.py` (camera move, vectors, shot uses), `style_profile.py` (the 4-vector direction file), `motion.py` (curves, camera rig, bridges, velocity ramps, `plan`, `check` = motion report), `render_edit.py` (edl -> video; schema in its docstring), `fx.py` + `fx_lab.py` (effects, 23 v5 transitions + 20 looks), `edl_lint.py` (lessons as rules), `text_place.py` (where text goes + colour), `reference_analyze.py`. **Directing and gates (1.5.0):** `cues_master.py` (the one cue list: perceptual flux at 60 fps, T1/T2/T3), `music_features.py` (risers, dropouts, sub slams, silences, sustain, density -> treatment candidates), `sync_audit.py` (on-onset %, A/V lag), `anomaly_scan.py` (off-cue jumps, freezes, stray flashes, black, mirrored edges), `pace_report.py` (picture rate vs music density per 3 s; SLOW/BUSY windows). **Audio (1.6-1.8):** `audio_measure.py` (LUFS, true peak, `--check deliver|sfx|music`), `sfx_bank/` + `build_sfx_bank.py` (owned SFX; edl `"sfx":{"bank":true}`), `calibrate_mood.py` (re-calibration only; needs earshot). **1.9.0:** `reference_analyze.py` adds cut_sync, colour, camera, overview/`--focus` sheets and `av_plot.png`; `music_features.py` adds `hold`/`repeat`; `anomaly_scan.py` adds strobe/flash-risk; gate scripts read the real fps; fx_lab +5 transitions/+4 looks (fx-library 6b). Example: `examples/edl_v4_demo.json`.

## Sub-skills and agents (one kit, many entry points)
| Job | Sub-skill | Agent (parallel helper, big jobs only) |
|---|---|---|
| Analyse a song | `music-read` | `music-analyst` |
| Prepare/understand clips | `footage-read` | `footage-scout` |
| Plan: style profile, Director's Vision, storyboard, motion plan, edl | `creative-director` | `director` |
| Choose/build/test a transition, effect, curve, text, colour, SFX | `fx-lab` | `vfx-compositor`, `colorist`, `typographer`, `sound-designer` |
| Break down a reference edit | `reference-breakdown` | `reference-analyst` |
| Lint, render, QA, deliver, learn | `render-deliver` | `render-qa` |
Run stages in the main thread by default. Spawn agents only for big jobs or truly parallel work (music + footage), passing the job's file paths and this folder's path; each spawn starts cold. The main thread owns every check-in and the one `learnings.md`.

## Rule 0: learn, update, work independently
1. **Before:** apply every rule in `learnings.md` (section 0 + your topics) unless the user overrides it. Rules tagged [L:ID] are enforced by `edl_lint.py`.
2. **During:** note every correction, bug, better method or new preference at once.
3. **After each delivered version:** append lessons to `learnings.md` (`- YYYY-MM-DD | lesson | how to apply`) in the source folder. A checkable lesson also becomes an `edl_lint.py` rule (add its ID); a new technique is built into the scripts, tested on real footage and added to `techniques.md`, `fx-library.md` and `playbook.md`; a new curve/style is a preset row. When a rule or step here changes, edit this file in the source, bump `plugin.json`, repackage.
4. **End of a job:** `case-studies/YYYY-MM-<name>/` (brief, music map, storyboard summary, liked/rejected, build scripts) and save every build asset (masks, freezes) in the edit's `edit-work/`.
5. Make reasonable choices, state them, keep going; stop only for decisions that are expensive to redo or truly the user's.

## Rule 1: get the context, never assume it
If missing, ask (`intake.md`; max 4 questions, each with a recommended default): footage + music + exact trim window; output (aspect, resolution, fps; default 1920x1080 at 60) and where to save; vibe, character focus, reference edits; opening/transition wishes; text or branding (what, where, how often); must-use/avoid clips; voice clips; platform and house style (load a house-style skill if one exists). Don't carry over a previous project's choices; only `learnings.md` rules and `presets/user_*.json` carry over.

## Workflow (check-ins in bold)
1. **Intake** (Rule 1). Stage files (retry one at a time if staging fails).
2. **Music first** (`guides/music-analysis.md`): map + graph + vibe points; vocals in every section; mute gaps; reference breakdown now if one exists. **Confirm the drop by ear** before building.
2b. **Cues + features:** `cues_master.py` writes the one cue list every layer reads (never per-pass detectors); `music_features.py` lists risers/dropouts/sub slams/sustain -> one treatment each (playbook 14), confirmed by ear.
3. **Footage** (`guides/footage-clips.md`): segment, catalog, scan long clips, find requested moments and voice lines. **Audio-source check** of every file (`guides/sfx-design.md`).
3b. **Creative read + style profile** (`guides/creative-analysis.md`): `music_mood.py` + `clip_profile.py`, then `style_profile.py` (edit type, mood family + genre, anime era, character persona; music sets timing, character sets look and restraint) + a 3-sentence manifesto + a **theme bible** (max 4 colours from the character's world, one texture, one print style, one phrase-hit motif, one type style, one signature) + a **character row** (arc from their own lines, persona -> density/flash count, 3 signature visuals, hero shot per tier). No technique before this.
4. **Storyboard** as a Docs artifact (`guides/sync-pacing.md`, `playbook.md`): Director's Vision + style profile on top; colour chapter per section; shot table with **Why** (cue + footage + mood); copy plan (every text item's purpose, `text_place.py` positions); **motion plan** (`motion.py plan` writes a Graph Definition per cut; show the summary, not every row); coverage gaps. Offer the drop treatment (hard vs held back) when unclear. **Get a go**; log later changes as dated sections.
5. **Intro preview (3-4 s)** with the music; get approval. **Taste calls** (a cutout, tag placement, a look) get a 3 s A/B clip of 2-3 labelled variants before any full version; measurable calls get a number first.
6. **Build:** `window_check` 0 violations (include transition pre-roll and ramp source lengths) -> `edl_lint.py` (0 errors) -> `--test` stills at every cue type -> `--preview` -> full render in the background (parallel `--range` parts: concat video, mux audio once; poll the log) -> QA (`guides/edit-qa.md`: cut detector, stills, **`motion.py check`**) -> **delivery gate on every version:** `sync_audit.py` (>= 65% on-onset, lag 0/+1 f), `anomaly_scan.py` (review every finding with `--from/--to/--gaps`; fix real ones, list planned ones: gaps, strobes, impact frames; halftone plates can false-flag as mirrored), `pace_report.py` (fix or justify SLOW windows from the build to the last hit), frame count after every pass. **Revisions:** change only what was asked; re-render only the changed window (`--range`, splice from start-1) or the intro; full chain at the end.
7. **Deliver:** 6 Mbps encode -> SendUserFile -> device_commit_files to the user's folder, versioned, never overwrite. Reply: what changed, a time -> music cue -> edit table, the gate numbers (sync %, anomalies, SLOW windows), honest limits with timestamps to check.
8. **Learn** (Rule 0, steps 3-4).
"Just render, I won't assist" = skip check-ins, take defaults, state them; still lint and QA.

## Core rules (details live in the playbook, guides and learnings)
- **Music decides everything.** Every cut, transition and effect points to a named musical event.
- **Read before recipe.** The cue says when; the creative read and style profile say what. Don't reuse the last edit's signature set without a written reason; make at least one hero moment new.
- **Motion is a graph, not a preset** (`guides/motion-graphs.md`): edls use `"motion":"v2"`. Each cut is one speed spike (suction out -> peak on the cut -> snap-and-glide in), velocity-matched, curve shaped by the music's attack/decay; landings get a punch; nothing is ever fully still; never linear motion.
- **Motivated transitions:** a sound texture or a camera move in the clip, else a hard cut (playbook 7-8). One showcase per section; showcase warps only in fast parts.
- **Camera language:** alternate shot sizes, keep screen direction flowing and collide it only on hits, rising motion on lifts, falling on dives, escalate into drops (playbook 8-9).
- **Serve the song:** effect strength follows the mood row (playbook 6); nothing fights a vulnerable vocal or a story beat; breathe after dense stretches.
- **Pace rises with the music:** the picture's event rate follows music density per 3 s and never falls in the climax (`pace_report.py`); raise it with impact frames, 8th-note punch and exposure ticks before adding cuts.
- **One signature device per edit** (theme bible), repeated on a clear clock as a motif (playbook 15); held or repeated vocal figures (`hold`/`repeat`) get one answer for their whole length; fast flicker <= ~2 s per stretch [L:F-01].
- **Hierarchy:** T1 = signature move (rare), T2 = support, T3 = texture. Brightness pops only on real hits; beats get the motion pulse only. Each musical feature gets its own answer (riser = build, vacuum = inhale, sub slam = shockwave, dropout = hold/print, sustain = one shot, one element per note).
- **Pace by phrase:** density changes at phrase starts; ~1-1.3 cuts/s (short vocal hype edits up to ~3 events/s on accents); vocal sections follow words, instrumental sections the drum/808 grid; half-time = cut on the felt pulse.
- **Cut 1 frame early** for hype, 2-3 frames late for laid-back tracks; exact frames for black slots on mute gaps.
- **Every slot inside one real clip** (>= 3 frames margin); verify the render with the cut detector.
- **Slow motion:** native high-fps/Twixtor first; velocity ramps only on >= 48 fps sources; optical flow only below 0.9x on slow shots.
- **Colour:** a colour world per section + audio-reactive grade; texture from the style profile (clean by default).
- **Text:** only what was asked and what has a purpose; never song lyrics; sharp font roles (`presets/fonts.json`); readable >= 1 s before a cut; placed by `text_place.py`.
- **Masks:** no AI roto; traced -> per-shot colour key or seeded grabCut (silhouette/sky seeds; plain grabCut-from-box fails on graded anime) -> flow, slow shots; never mask through a hit flash; skip shots that can't be keyed clean; full-res mask QA before every render. Fast roulettes stay plain (no foreground cutout).
- **Borders:** vertical whips/pushes and zoom-outs reveal render_edit's mirrored border [L:MO-05]; land zooms from > 1x.
- **Branding:** the creator tag is on screen during the outro, kept to the end [L:B-01].
- **Audio:** voice-source check (cut vowels -> extend), every mix is a saved script, voice ducks the bed ~11 dB (never mute).
- **Ending mirrors the music's ending. Flag missing coverage with a workaround. Test new techniques on real footage first.**
- **Be honest:** you can't watch or hear the result; QA is visual and metric; ask the user to judge the feel with timestamps.

## Quick start
```
python3 -I scripts/audio_map.py track.mp3 --start S --dur D --out map/          # grid_confidence >= 3, snare_dominance >= 1.4
python3 -I scripts/cues_master.py trim.wav --out cues.json [--offset O --tail-from T]
python3 -I scripts/music_features.py trim.wav --cues cues.json --out features.json
python3 -I scripts/segment_clips.py footage.mp4 --out seg/
python3 -I scripts/music_mood.py trim.wav --map map/ --out mood/
python3 -I scripts/clip_profile.py footage.mp4 --clips seg/<name>_clips.json --out prof/
python3 -I scripts/style_profile.py --archetype hype --mood aggressive --era modern --persona stoic --out style_profile.json
# storyboard -> edl.json ("motion":"v2", "motion_family", "motion_defaults" = profile.motion, "texture" = profile.texture)
python3 -I scripts/motion.py plan edl.json --map map/ --profile style_profile.json --out edl_motion.json
python3 -I scripts/text_place.py footage.mp4 --t0 A --t1 B --word TITLE --height 0.18
python3 -I scripts/edl_lint.py edl_motion.json [--lyrics Lyrics.txt]
python3 -I scripts/render_edit.py edl_motion.json --map map/ --audio trim.wav --test 200,400   # stills
python3 -I scripts/render_edit.py edl_motion.json --map map/ --audio trim.wav --out prev.mp4 --preview
python3 -I scripts/render_edit.py edl_motion.json --map map/ --audio trim.wav --out edit_v1_60fps.mp4
python3 -I scripts/motion.py check edit_v1_60fps.mp4 --edl edl_motion.json --out qa/         # motion report + speed graph
python3 -I scripts/sync_audit.py edit_v1_60fps.mp4 trim.wav qa/sync       # gate: on-onset %, lag
python3 -I scripts/anomaly_scan.py edit_v1_60fps.mp4 --cues cues.json --edl edl_motion.json
python3 -I scripts/pace_report.py edit_v1_60fps.mp4 --cues cues.json
```
A custom intro can be rendered as its own file and passed as `intro`. Extend render_edit per job when needed and copy improvements back to the source. Old edls without `"motion"` render exactly as before. Job-specific renderers (e.g. YUTA) can import `motion.Rig` for the same camera.

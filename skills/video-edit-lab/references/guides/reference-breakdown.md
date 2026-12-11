<!-- Topic guide of the Video Edit Lab skill (reference-breakdown). Scripts: ../../scripts/. Catalog: ../techniques.md. Where to use what: ../playbook.md. Lessons go in ../learnings.md only. -->

# Reference breakdown

**Covers:** Analyses a reference edit (someone else's AMV or music edit) to learn what was done: picture band, frame rate and holds, cut/transition events, audio sync and audio reaction, A/V offset, and every visible technique; writes an audit, rates replicability and adds new techniques to the catalog. Use for "analyze this edit", "what was done here", "break down this video", "can you replicate this".


## Steps
1. Stage the file into its own folder. `python3 -I scripts/reference_analyze.py ref.mp4 --out refaudit/ [--focus a-b,c-d]` -> `reference_audit.json` + contact sheets. Since v1.9.0 it also writes `cut_sync` (main cuts on a measured hit within +-2 f, median lead; fills excluded), `colour`, `camera`, `sheet_overview.jpg` (every 0.4 s), `focus_<a>-<b>.jpg` (every frame) and `av_plot.png` (spectrogram + cuts + T1/T2 hits + brightness). It runs `cues_master.py` on the reference audio itself unless `--cues` is given.
1b. If the reference uses the same song, cross-correlate its audio envelope with our track first; the lag (usually < 0.1 s) lets you map its events straight onto our music map. Note whether it follows vocals (words on screen, cuts on syllables): that reveals vocal sections we may have missed.
2. Correct the A/V offset (`av_offset_s`) before trusting sync numbers. Read: events/s, unique fps, which band events favour (`sync_percentiles`), luma vs loudness (`luma_loudness_corr` ~0 = discrete state changes, high = continuous reaction).
3. Look at every contact sheet and extract keyframes at each event (ffmpeg `-ss t -frames:v 1`). Name each technique: transitions, masks/outlines, text, colour, textures, motion.
4. Shot-by-shot table: time, music cue, technique, how it's built here (function or recipe), status (built / recipe / limited / no).
4b. Extract every frame of the user's focus window (ffmpeg at the source fps) into labelled sheets; name one technique per state change.
5. Write the audit as a Docs artifact (summary, shot-by-shot, techniques by category, audio sync, replicability %). Add missing techniques to `../techniques.md` (and implement in fx.py when feasible), add a case study folder, append lessons to learnings.md.

3b. Read `av_plot.png` for what you can't hear: harmonic stripes = voice, a bass-less band = drumless intro, a dark gap = breath/silence, cyan clusters off the hit marks = fills or flashes. Run `music_features.py` on the extracted `ref_audio.wav` (with its `cues_master.json`) to name risers, dropouts, slams, `hold` and `repeat` figures.
4c. For each reel name its **signature device** and the clock it repeats on (every beat, every 2 beats, 16ths, held note); that is the replicable lesson (playbook 15). Several references: one audit doc with a section per reel + a cross-reel table.

## Rules
- Learn techniques, don't clone someone else's edit shot for shot.
- Don't copy a reference's on-screen lyrics into the audit or our edit; describe the move and the timing.
- After the audit, add each new technique to fx.py/render_edit.py when feasible, test it on real footage (stills + a short demo edl), and add a row to `../playbook.md` saying where it fits.
- Numbers find WHEN; eyes find WHAT.
- Say what was read from the spectrogram rather than heard (vocals, drops) and what needs the user's ear.
- Gate scripts (`sync_audit`, `anomaly_scan`, `pace_report`, `motion.py check`) read the real fps since v1.9.0, so they work on 25/30 fps references too.
- YouTube references: WebFetch is blocked; use the browser and in-page JS as described in `references/qa-delivery.md`, or ask for the file.

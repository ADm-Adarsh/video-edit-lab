<!-- Topic guide of the Video Edit Lab skill (footage-clips). Scripts: ../../scripts/. Catalog: ../techniques.md. Where to use what: ../playbook.md. Lessons go in ../learnings.md only. -->

# Footage and clip work

**Covers:** Prepares raw footage for an edit: splits compilations into true clips, continuity checks, catalog sheets, clip tagging (motion, colour, character, story beat) and searching for requested moments. Use for "segment these clips", "find the scene where", "which clips do we have", "clip work", or after intake in any music edit.


## Steps
1. Probe every file (`ffprobe` size, fps, duration). Note native high-fps or Twixtor clips (best for slow motion).
2. `python3 scripts/segment_clips.py file.mp4 --out seg/<name>/` once per file -> clip list with continuity data + catalog sheets.
2b. `python3 -I scripts/clip_profile.py file.mp4 --clips seg/<name>_clips.json --out prof/` -> camera move, subject vector, speed + `motion_rank`, key, hues, temperature, punch-in headroom, letterbox, flashes, suggested uses, and a vectors sheet. Check it against the sheet by eye (fire and smoke can read as shake).
3. Look at every catalog sheet. Tag each clip: characters, action, motion (static / slow / fast / camera move), dominant colour, framing (close / mid / wide), story beat, and usability for masks (slow, clean silhouette). Also tag by eye: **shot size** (ECU/CU/MS/WS), **angle** (low/high/eye/Dutch), **emotion and body language**, recurring **motifs**, and the 5-8 **hero shots** (`guides/creative-analysis.md` step 2).
4. Requested moments: scan all files at 1-5 fps sheets before saying a moment doesn't exist (it may be in another file).
5. For any planned window: `from window_check import load, check, best_window` (`check(J, CC, t0, length)`; `best_window` searches a clip) -> must be inside one clip, >= 3 frames from a cut, continuous (min corr >= 0.5, colour-layout change <= 35).

## Output contract
`seg/` folders + `catalog.md` (clip id, file, in/out, tags, best uses: hero / groove / roll / mask / slow-mo / ending).
Plus `prof/<name>_profile.md` with the eye columns filled (shot size + angle, mood / beat), and a short coverage map: which shot sizes, emotions, directions and speeds exist and which are missing.

## Rules
- Never trust coarse cut detection on compilations; in-clip drawing swaps and smears count as cuts.
- Pick clips that match the music's energy per section: fast motion for grooves and rolls, slow clean shots for masks, paper-cut and holds.
- Don't carry clip picks from a previous project.
- Choose clips per section from the matching `motion_rank` band (calm = bottom third, groove = middle, drop/roll = top third); Twixtor packs read "still/slow" in absolute terms, so use the rank.
- What the clip is about (emotion, story beat, motif) matters as much as how it moves: pick for both.

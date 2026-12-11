<!-- Topic guide of the Video Edit Lab skill (music-analysis). Scripts: ../../scripts/. Catalog: ../techniques.md. Where to use what: ../playbook.md. Lessons go in ../learnings.md only. -->

# Music analysis

**Covers:** Understands a music track for an edit: tempo, beat grid, downbeat, half-time feel, sections, drop, vibe points (808 slides/dives, kick rolls, fills, melody turns, breaks), vocal timing, waveform and band envelopes for audio reaction. Use for "analyze this song", "find the beats/drop", "music map", "waveform", "audio reaction", or as the first step of any music edit.


## Steps
1. Trim the exact window: `ffmpeg -ss S -t D -i track -ac 2 -ar 48000 trim.wav`.
2. `python3 scripts/audio_map.py track --start S --dur D --fps 60 --out map/` -> `music_map.json`, `envelopes.npz`, `music_graph.png`.
3. Read the confidence: `grid_confidence` >= 3 and `snare_dominance` >= 1.4, otherwise the grid/downbeat is uncertain: print the 16th drum grid, pick a drum section, and flag it.
4. Read the graph yourself. List sections (4-bar phrases), the drop candidate, and vibe points: land, groove, 808 slide up, 808 dive, kick roll (`turnaround_rolls`), re-land, fill, melody turns, break.
5. Vocal tracks: list vocal entries and the words to sync (mid-band 300-3000 Hz onsets give syllable times; check by graph and ask the user for lyrics if text is wanted).
6. Build the audio-reaction map: which envelope drives which effect (bass -> zoom/saturation/vignette, attacks -> exposure pump, snare -> shake/cool snap, hats -> grain, melody -> flare, dropouts -> colour drain).
6b. Texture and mood: `python3 -I scripts/music_mood.py trim.wav --map map/ --out mood/` -> per-phrase energy, texture (sustained/percussive/sub-heavy/no bass/air/dark/rising/busy/sparse), key/mode estimate, mood candidates and the transition family each texture suggests. Confirm by ear, then describe the track in words: genre, groove pocket, energy arc, signature sounds (`guides/creative-analysis.md` step 1).
7. Hand the user the graph, a section table and the vibe-point list, and **ask them to confirm the drop by ear** before any build.

## Output contract
`map/music_map.json` + `map/envelopes.npz` + graph + a short markdown summary (BPM, feel, downbeat, sections, vibe points with times, vocal words, confidence notes). Plus `mood/music_mood.md` (texture and mood per phrase) and one line on the vibe in your own words.

## Rules
- Methods and thresholds: `references/audio-analysis.md`. Shift STFT events by -0.021 s.
- Half-time: felt pulse = BPM/2. Downbeat from the snare position, never kick counts.
- Report low confidence honestly; never build on an unconfirmed drop.
- librosa is not available; use the bundled numpy/scipy methods.
- Drumless intros break the full-track grid (confidence drops, the drop is mis-detected): analyse drum sections separately and place landings from 1 ms low-band jumps and a 60 fps dB scan.
- Busy phonk kits have no fixed backbeat: cut on the 808 pulse grid; take the strongest snare hit inside each pulse window for shakes.
- Always report vocal sections (even in "melodic" intros) and mute gaps (< -45 dB, >= 5 frames) with exact frame times.
- The vibe-point cycle is trap/EDM vocabulary. For other genres use playbook section 10 (what the listener follows by genre) before mapping effects.
- Mood labels and the key/mode estimate are candidates (808-only or modal tracks give low key margins): the ear decides.
- (v1.9.0) `music_features.py` also lists `hold` (a sung/lead note on one pitch >= 0.7 s) and `repeat` (a short vocal figure repeated >= 2 s): give each ONE answer for its whole length (playbook 15), not drum-grid cuts. Candidates only; confirm by ear.

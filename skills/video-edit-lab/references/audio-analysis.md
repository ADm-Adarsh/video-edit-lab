# Understanding the track

Run `python3 scripts/audio_map.py track.mp3 --start S --dur D --fps 60 --out map/` (numpy/scipy only). It writes `music_map.json`, `envelopes.npz` (per video frame: sub, b808, lowmid, melody, snare, hats, rms) and `music_graph.png`. Then read the graph yourself; the script gives candidates, you decide.

## Methods and thresholds
- **Trim** with ffmpeg to an exact-length WAV for muxing. Analyse a mono 48 kHz copy. Cross-correlate the analysis audio, trim and final video audio (all lag 0) to rule out drift.
- **Bands** (STFT, hop = sr/fps): sub 30-60, 808 60-130, low-mid 130-400, melody 400-2200, snare 1.5-5 kHz, hats 7-15 kHz; normalise to the 99th percentile. Onset = positive diff of log band energy. **Shift STFT events by -0.021 s.**
- **1 ms envelopes** (Butterworth plus abs plus 4 ms smoothing) for exact timing; attacks = peaks of the smoothed log derivative.
- **Tempo:** autocorrelation of the combined kick+snare+hat onset envelope at 100 Hz with a broad prior around 125 BPM; check octave and 3:2 alternatives; refine by the sharpest fold of the hat+snare attack curve onto one beat. (The bpm-analyzer skill's two-stage idea, start_bpm sweep plus recall scoring then tempogram refine, is a good cross-check.)
- **Beat phase** = argmax of that fold (`grid_confidence` = fold peak/mean; below 3 = no steady drums, for example an intro).
- **Downbeat and feel come from the snare, not the kick:** the low band carries both kick and 808, so it doesn't mark beat 1. Measure 1.5-5 kHz attack strength at each of the 4 beat positions. One dominant position (>= 1.4x the others) with a weak opposite beat = half-time, snare on 3, so downbeat = snare - 2 beats. Two opposite strong positions = backbeat (2 and 4); beat 1 = the stronger 150-400 Hz body hit between them. `snare_dominance` < 1.4 = uncertain: say so and confirm with the user.
- **16th drum grid** (print K/S/h per bar) to see patterns, fills and real backbeats.
- **Sections:** per-bar features (rms, sub, 808, melody, snare, hats) plus chroma; novelty; test the 4 possible 4-bar offsets. **Drop** = first bar where hats rise to more than 2x the earlier average (full kit enters). The bar before is usually a lift bar (bass swells, no hats). Confirm with the user.
- **808 notes:** STFT 16384, peak 28-140 Hz with parabolic interpolation, segment at onsets, start vs end pitch -> `slide_up` (more than +1.5 st), `dive` (-4.5 st or lower; the big ones are an octave or more with a noise downlifter, and small ones can be lift-bar or roll artefacts, so rank by size and check the graph). Refine each attack on the <140 Hz 1 ms envelope.
- **Kick rolls:** chains of kicks 40-145 ms apart; take the densest sub-window of at most 1.1 beats with 4 or more kicks. `turnaround=true` when it starts on the last beat of a bar. `turnaround_rolls` = the real phrase turnarounds (verified: all 4 found, no false ones in the test track); other rolls are snare-roll or 808 artefacts. Snare rolls: 3 or more snare attacks per beat. Hat rolls: 6 or more hat onsets per beat.
- **Melody:** chroma 250-2200 Hz (8192-sample STFT) to read the motif; note onsets in the melody band; count notes in runs (a run of N notes can drive N text letters); beat-to-beat chroma change gives the melodic turns.
- **Risers:** a rising high-band (3-16 kHz) slope with high spectral flatness.
- **Bass dropouts:** where sub+808 sink under a roll (a colour-drain zone).

## Vibe-point cycle (what a listener feels)
In a typical trap/EDM phrase:
1. **Land** (head drop)
2. **Groove** (nod on kick and snare)
3. **808 slide up** (lift)
4. **808 dive** (floor drops)
5. **Kick roll** (anticipation)
6. **Re-land** (mini drop)
7. **Fill bar** (momentum)
8. **Melody turns** (light)
9. **Break** (exhale)

Map every phrase onto this cycle, list the times, and assign one strong edit per point (see effects.md). Other genres: find their equivalents (vocal entries, chord changes, choruses, risers, silences).

## What to show the user
The graph (waveform, bass/loudness, drum onsets, melody chroma, with bar and phrase lines), a section table, the vibe-point list, and the drop question.

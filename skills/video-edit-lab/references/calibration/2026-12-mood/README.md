# music_mood calibration, 2026-12-11 (earshot listen models)

**Data:** 14 tracks from past edits and the PC (Luffy "Love Me x Cinematic Synth", Reze "American Girl", Sukuna "glory x aura", Takopi "Stan", Yuta "Hypnotic (Super Slowed)", Toji "money rain", Für Elise trap remix, onyx palace, If looks could kill, noctis edit audio, Rengoku, the-tear-sea score, 2 LoFiLulla tracks as calm controls). First 120 s of each, 260 four-second phrases.
**Reference:** earshot's AudioSet tagger (AST; phrases repeat-padded to its 10.24 s window, positive = label in the phrase's top 10 of 527 classes) and CLAP z-scores of texture descriptions. It's a second opinion, not ground truth.
**Tool:** `scripts/calibrate_mood.py collect ... / analyse ...`. Raw numbers: `rows.json`, `report.md`, `report.json`, `mood/<track>/`.

## Decisions
| Rule | Result | Action |
|---|---|---|
| busy (onsets/s >= 7) | Never fired on any track (p90 = 5.2/s). At 4.5: balanced accuracy 0.77 vs 0.50 leave-one-track-out; 0% on LoFi and the score | **Changed to 4.5** |
| no bass (low_share < 0.05) | 0.135 scored better on paper (LOTO 0.73 vs 0.57) but marks 100% of a LoFi track as "no bass": the reference ("no sub/808") is not "no bass" | Kept 0.05 |
| sub-heavy, high arousal, sustained/pad, near-silent, rising | Agree with the models (BA 0.70-1.00); best thresholds within noise | Kept, now confirmed |
| dark/warm, bright tone, vocals (mid-led), percussive | Near chance (BA 0.47-0.59) at every threshold: the feature doesn't carry the label | Kept; treat as weak, confirm by ear |
| bright hats/air, sparse | No reference positives (Hi-hat never top-10; CLAP "sparse" never z >= 2) | Not calibrated |
| key / mode | Exact key agrees with librosa on 3 of 9 confident tracks, mode on 5 of 9; 3 tracks flip major/minor, which flips the mood words. An 8192-point chroma gave 4/9 and 7/9: too small a sample to change code | Kept; **mode-based valence is the weakest input: confirm the mood by ear** |

Re-run when the feature set changes or after ~10 new tracks; thresholds only move with a >= 0.10 balanced-accuracy gain, >= 8 positives from >= 3 tracks, and an ear check.

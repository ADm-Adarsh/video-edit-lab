# music_mood calibration vs earshot models

260 phrases, 14 tracks. Balanced accuracy (0.5 = chance) of each rule against the model reference; best = best threshold on this data (in-sample: treat small gains as noise).

| Rule | Feature | Current | BA now | Best | BA best | Ref positives (tracks) | Move? |
|---|---|---|---|---|---|---|---|
| sub-heavy | low_share >= | 0.45 | 0.70 | 0.4016 | 0.70 | 99 (11) | no |
| no bass | low_share < | 0.05 | 0.57 | 0.1352 | 0.81 | 16 (6) | **yes** |
| bright hats/air | air_share >= | 0.015 | nan | 0.015 | nan | 0 (0) | no |
| dark/warm tone | brightness_hz < | 1500 | 0.47 | 3238 | 0.55 | 30 (8) | no |
| bright tone | brightness_hz > | 3000 | 0.53 | 4312 | 0.58 | 8 (3) | no |
| vocals (mid-led) | mid_share >= | 0.7 | 0.55 | 0.6454 | 0.59 | 117 (10) | no |
| percussive | sustain <= | -0.06 | 0.55 | 0.075 | 0.59 | 21 (9) | no |
| sustained/pad | sustain >= | 0.75 | 0.72 | 0.65 | 0.75 | 19 (6) | no |
| near-silent | loud_db < | -22 | 1.00 | -19.76 | 0.99 | 2 (2) | no |
| busy | onsets_per_s >= | 7 | 0.50 | 4.5 | 0.77 | 55 (8) | **yes** |
| sparse | onsets_per_s <= | 2.5 | nan | 2.5 | nan | 0 (0) | no |
| rising | riser_slope > | 1 | 0.74 | 0.8343 | 0.89 | 3 (2) | no |
| high arousal | arousal >= | 0.55 | 0.82 | 0.54 | 0.83 | 144 (13) | no |

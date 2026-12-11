# Case study: EDIT Reels reference breakdown (2026-12-11)

8 Instagram anime edits (11-18 s each) broken down with the 8-part reverse-engineering prompt. Full audit (Claude Doc): https://claude.ai/artifact/7wCkdjK21rGVNSDUNvpLJy . Source files: `C:\Users\adars\Downloads\EDIT Reels` (R1-R8 by download time).

| Reel | Anime | Signature device (repeat clock) | Main cuts on a hit (+-2 f) |
|---|---|---|---|
| R1 | Solo Leveling | Flash-in background swap behind an outlined cutout (T1/T2 snares) | 42% (flashes all on hits) |
| R2 | Black Clover | Shape windows on one fixed plate; chevron mosaic one panel per 16th | 88-92% |
| R3 | Dojo fight (Sakamoto Days?) | Beat whip + white high-key pose block (every beat) | 87% |
| R4 | HxH Killua | Defocus whip + dither-to-colour (phrase changes) | 35-39% |
| R5 | Tokyo Ghoul | Slam-in serif, red key words, word behind a hand (syllables) | 47% |
| R6 | Demon Slayer (Hakuji/Koyuki) | Font roulette + 2-frame memory flicker on a repeated word | 53% |
| R7 | Dress-Up Darling | White mattes as transitions and reveals (every 2 beats) | 82-83% |
| R8 | Virtual-idol anime (Cosmic Princess Kaguya!?) | Colour box in a grey frame + framed insets + screen frame | 63% |

## What it changed in the plugin (v1.9.0)
- fx_lab: `flash_in`, `window_reveal`, `defocus_whip`, `silhouette_flash`, `inset_box`; looks `high_key`, `dither`, `color_box`, `screen_frame`; font roulette on lyrics/stack items.
- Analysis: reference_analyze cut_sync / colour / camera / sheets / av_plot.png; music_features `hold` + `repeat` (R6's repeated word found at 7.3-11.1 s); anomaly_scan strobe / flash-risk.
- Playbook 15 (signature device per edit type), learnings 1/3/4/6/8.

## Method that worked (reuse it)
1. Per-frame scan (cuts by HSV histogram distance, flashes, camera) + cues_master on the reel's own audio -> main-cut on-hit %.
2. Spectrogram with cut/hit/brightness overlay (`r2_av_plot.png`) to read voice, drops and silences without listening.
3. Contact sheet every 0.4 s (`r2_overview.jpg`) + every-frame sheets of 2 hero windows per reel.
4. Name each reel's signature device and its repeat clock; build the missing ones; test on real frames.

## Limits
Audio was not heard (spectrogram + onsets only); anime titles for R3/R8 unconfirmed; on-screen song lyrics in R5-R7 were described, never transcribed.

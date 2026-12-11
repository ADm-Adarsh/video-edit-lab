# Case study: LUFFY "Love Me x Cinematic Synth" (2026-11 / 12, v1-v12)

## Brief
Luffy (One Piece) AMV for @admeliodas, 1920x1080 at 60 fps, ~56 s. Four clip packs (incl. the Gear 5 Twixtor pack), "Love Me x Cinematic Synth" with a +1.17 s lead-in, and a Luffy voice line ("King of the Pirates") before the music. Requests: a manga-page intro with a fast frame roulette, a cinematic, music-reactive body, small audio-synced type and the creator tag.

## Music map (what mattered)
- audio_map gave 151 BPM with low confidence (grid 1.25, snare 1.07). The phrase grid fitted by least squares to the hits was **80.5 BPM** (half-time feel): 1/16 = 11 f, 1/32 = 5.6 f.
- One cue list: `cues_master.json` (perceptual flux at 60 fps, 275 cues, T1/T2/T3, soft synth tail from `--tail-from`).
- `music_features.py`: dropouts at 40.4-41.1 and 43.4-44.0, sub slams at 11.317, 41.117 and 44.1, a riser into the climax, then a sustained synth tail (the outro).
- Sections: voice intro -> manga intro + roulette (swung chop) -> hook A -> hook B (26.4) -> climax 38-47 -> synth tail -> tag.

## Theme: INK TO LEGEND (from v5)
Cream / ink / red / gold. Manga page open -> panel slams on phrase hits -> print (ink/halftone) on dropouts, full colour on the comeback -> closing manga page + hanko seal. Off-theme blues and lilacs pulled toward ink-navy and rose.

## Build chain (scripts/)
`build_edl_v5.py` -> render_edit (edl_v11_motion.json) -> `comp_v5.py` (masked moments) -> `impact_v8.py` + `impact_masks_v8.py` -> `react_pass_v9.py` -> `life_pass_v7.py` (music camera) -> `accent_v11.py` (riser build, vacuum inhale, shockwave) -> `drive_v12.py` (reactive grade, 8th punch, impact frames) -> `overlay_text_v9.py` + `typo.py` -> `make_mix_v7.py` -> `assemble_v9.py`. Intro: `intro_manga_v11.py` (roulette scheduler on the chop's measured onsets).

## Versions (what changed)
| v | Change | Why |
|---|---|---|
| 1 | First full cut, manga intro | Brief |
| 2 | One perceptual cue list | "Off-sync": low-band cues were 4-9 f late (37% -> 70% on-onset) |
| 3 | One continuous shot after the last hit | Multiple tail cuts read as unintentional |
| 4 | Softer music start after the voice, extended clipped last word | Voice/music seam |
| 5 | Theme bible INK TO LEGEND, closing page | "Not consistent" |
| 6-7 | Life pass (camera with the groove), voice ducking | "Doesn't feel alive" |
| 8 | Character masking on impacts, roulette pacing, tag only | Requests |
| 9 | Smaller cutout, tag in the outro, change only the first masked moment | Feedback |
| 10 | Cutout composited behind the title (edge light + glow) | "Sticker feels cheap" |
| 11 | Roulette back to plain frames; accent pass (riser/vacuum/shockwave) | Cutout never felt right |
| 12 | Drive pass: reactive grade, impact frames, 8th punch, mid-to-end pace | "Mid to end feels slow" (38-41 s events/s 19 -> 23, motion +42%) |

## Liked
Manga intro + plain fast roulette; panel slams on phrase hits; print-then-colour on dropouts; shockwaves on sub slams; the music camera; tag on the outro; closing manga page.

## Rejected
Foreground cutouts over the roulette (3 tries); sticker-style cutouts; the tag only after the music ends; beat-only brightness pops; a timid grade.

## Open after v12
`pace_report.py` still flags hook B start (26.4-29.4) as SLOW; sync 69% on-onset, offset +1 f. Candidate for v13.

## Lessons
learnings.md 2026-12-05 entries; full notes in learnings-archive.md ("LUFFY").

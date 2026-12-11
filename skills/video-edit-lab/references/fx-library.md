# FX library: transitions and effects by job (v5, 2026-11-22; section 6b added in v1.9.0)

What each transition or effect is for, where it lands in the music, how it feels, how to tune it to the track, and how it's built here. Covers the 44-item study (24 transitions + 20 effects) plus extras. Pick from it **after** the creative read (`guides/creative-analysis.md`): the mood row (playbook section 6), the sound texture (section 7) and the footage motion (section 8) decide; this file says which tool does it.

**Status:** `have` = already built (fx.py / render_edit) · `new` = built in v5 `scripts/fx_lab.py` (edl `in.type` or `look` key) · `approx` = works with a stated limit · `no` = not possible here (closest option given).
**Motion (v1.4.0):** with `"motion":"v2"` every transition here rides on a camera bridge and takes an `"ease"` curve (default `seam_bridge`); curves and bridge kinds: `guides/motion-graphs.md`, picks per cut: `playbook.md` section 13.
**Durations at 60 fps:** hit transitions 2-6 frames, accents 6-12, showcase 12-24, poetic 15-30. Two-shot transitions read the previous slot past its end: extend its window_check by `frames`.

## 1. Motion and camera transitions
| # | Name | Status / key | Use it for (cue, place) | Feel | Tune to music / mood |
|---|---|---|---|---|---|
| 1 | Directional motion-tile slide | new `slide_push` (`dir`, `overshoot`) | Snares/claps between shots moving the same way; fast verses, runs, pans | Fast, continuous momentum | 4-6 frames for trap hats, 8-12 default, 18 for R&B/lo-fi; diagonal for hip-hop action; `dir` = the clip's subject vector (clip_profile) |
| 2 | S-curve crash zoom | new `crash_zoom` (`peak`, `mode`) · have `zoom`, re-land zoom-through | Chorus drops, heavy 808s, sudden close-ups | Punchy, jarring | `mode:"in"` on a riser's peak, `mode:"out"` on the 808 drop (release); peak 2-3 |
| 3 | 3D camera fly-through | new `fly_through` (approx: 2.5D scale + depth blur) · have `panel_wall` | Intros, instrumental bridges, character line-ups | Cinematic, spatial | `sway` 0.5-1 for dreamy ambient; short (8 frames) on orchestral hits |
| 4 | 180/360 whip spin | have `spin_whip`, `spin` · new `pendulum_swing` (`anchor`) | Cymbal crashes, scratches, mid-air flips, section change after a fill | Dizzying, kinetic | Corner pendulum on melodic beats; tight centre spin for phonk/hyperpop |
| 5 | Elastic bounce / overshoot | new `slide_push` `overshoot` 0.05-0.15 · have `spring` zooms | Bouncy percussion: pop, jersey club, anime OP | Playful, springy | 0.03-0.05 for clean hip-hop; 0.12+ for bouncy pop |
| 6 | Parallax depth push / dolly zoom | approx look `depth_parallax` (mask) · recipe: cutout layers (`place`) | Builds, reveals, MMV stills | Trailer-like depth | Slow drift for emotional builds; dolly (fg in, bg out) on eerie vocal builds. Needs a traced mask: slow shots only |

## 2. Masking and compositing transitions
| # | Name | Status / key | Use it for | Feel | Tune |
|---|---|---|---|---|---|
| 7 | Rotoscope pre-reveal | new `pre_reveal` (incoming slot `mask`; `split`, `rim`) | Snare-then-kick pairs; the character lands before the world | Layered, deeply synced | Set `frames` so `split` falls on the kick; `rim` glow colour for dark tracks |
| 8 | Silhouette / shadow fill | new `silhouette_fill` (outgoing `mask` or clean-silhouette key) · have `silhouette` look | Verse starts, hooks, mood or time shift | High-concept, graphic | Black on white for gritty beats; set `bg` to a chapter colour for dreamy ones. Busy frames need a mask |
| 9 | Eye / pupil dive | new `eye_dive` (`center` or `hue` = iris colour) | Memory, flashback, dream, inner emotion; quiet bridges, heartbeat SFX | Psychological, intimate | 18-30 frames; best on a close-up with a clear iris |
| 10 | Action-line / weapon wipe | new `path_wipe` (`p0`,`p1` along the blade/limb, `color`) · have `neon_paths` | Sword slashes, punches, passing objects on sharp hits | Visceral, motivated by the action | Bright streak + metallic whoosh SFX; points by hand from a still |
| 11 | Freeze-frame ghost trail | new `ghost_trail` (outgoing `mask`, `offset`, `tints`) · have `echo`, cutouts carry-over | End of a combo, iconic pose, before a beat switch | Fluid, anime-authentic | Cyan/magenta tints for electronic; `tints:null` for martial arts |
| 12 | Page curl / paper tear | new `page_curl` (`corner`) · have `torn_wipe`, paper-cut | MMVs, indie, scrapbook, nostalgic edits | Tactile, crafty | Slow curl for acoustic/manga; torn_wipe + posterize 12 fps for punk/rap |

## 3. Distortion and optical warps
| # | Name | Status / key | Use it for | Feel | Tune |
|---|---|---|---|---|---|
| 13 | Fisheye bulge | new `bulge_cut` (`amount`), look `bulge` (pinch < 0) | Sub-bass drops, aggressive rap verses, skate-video look | Explosive, wide-angle | 1.0-1.4 + shake + RGB on trap/phonk drops; look 0.2-0.4 for a fisheye aesthetic |
| 14 | Turbulence / liquid warp | new `liquid_morph` (`amp`, `jagged`) · have `turbulent_displace` | Trippy/emotional dissolves, water/fire scenes, cloud rap | Fluid, dreamlike | Slow wide waves for sad/underwater; `jagged:true` for electric/rage |
| 15 | Twirl / vortex | new `twirl` (`deg`) | Reverse cymbals, risers, tempo switches, spinning shots | Hypnotic | Sync to scratches / reverse FX; 180-360 deg |
| 16 | Kaleidoscope fracture | new `kaleido_cut` (`segments`) · have look `kaleido` | High synth peaks, chaotic drops, magical/fantasy | Dazzling | 6-8 segments sharp for EDM; 4 soft for euphoric chorus; 4-8 frames |
| 17 | Slit-scan streak stretch | new `slit_stretch` (`axis`) | Hyper-speed, teleport, fast arpeggios | Ultra-modern | `axis:"v"` on rising arps, `"h"` for bullet/train speed |

## 4. Glitch, impact and stylistic transitions
| # | Name | Status / key | Use it for | Feel | Tune |
|---|---|---|---|---|---|
| 18 | Impact-frame invert | have `negative_frame`, `impact_frame` (`ink`/`red`) | Hardest hits only | Violent punch | Alternate 1-frame black/white on huge drops; red tint for horror |
| 19 | Datamosh (P-frame bleed) | new `datamosh` (starts on the cut; incoming clip must move) | Experimental hip-hop, hyperpop, distorted 808s | Broken, surreal | 18-30 frames; `release` 0.6-0.8; needs a pan/run in the incoming shot |
| 20 | Pixel sort / data tear | new `pixel_sort` (transition + look; `axis`, `reverse`, `thresh`) | Cyberpunk, glitch-hop, tech themes | Corrupted, sharp | Downward melt for melancholic electronic; sideways bursts for aggressive glitch |
| 21 | CRT/VHS tracking roll | new `vhs_roll`, look `vhs` (strength) · have `scanlines` | Phonk, 90s anime, lo-fi | Nostalgic, raw | Heavy (0.8-1) for dark phonk; 0.3 for synthwave/city pop |
| 22 | Halation / exposure burn | new `halation_burn` (`color`, `peak`) · have `whiteout`, `bloom`, `light_leak` | Emotional swells, explosions, sunlight, climaxes | Radiant, euphoric | Warm orange `(40,120,255)` for romantic endings; cold `(255,230,200)` for EDM drops |
| 23 | RGB split shake | have `transform_rgb_split` + `shake_track` | Snare rolls, distorted bass, raw action | Electric, vibrating | 2-frame small splits on rolls; wide on the main hit |
| 24 | Luma fade | have `luma_reveal` / `out: luma_hide` · new `luma_fade` (`mode`) | Ambient intros, emotional outros, ballads, scenic cuts | Poetic, organic | `mode:"shadows"` (darks go first, brights linger) for hopeful; `"highlights"` for somber; 15-30 frames |

## 5. Effects (looks)
| # | Name | Status / look key | Use it for | Feel | Tune |
|---|---|---|---|---|---|
| E1 | Rack focus / DoF | new `rack_focus` (`dur`,`start`,`end`,`target`; mask) · have `bokeh_layer` | Quiet intros, intimate lines; muffled/low-pass moments (whole-frame blur) | Intimate, cinematic | Subject sharp, bg blurred on introspective vocals; whole-frame blur on a filter sweep |
| E2 | Depth-map parallax | approx `depth_parallax` (mask + gradient, no AI depth) | Stills, manga panels, slow builds | Dimensional | Slow drift for melancholic ambient |
| E3 | Tilt-shift miniature | new `tilt_shift` (`center`,`band`) | Landscapes/battlefields as toys; ironic, dreamy openers | Whimsical, detached | Indie pop, hyperpop, a character apart from the world |
| E4 | Prism edge refraction | new `prism_edges` (`inner`,`segments`,`spin`) | R&B, psychedelic trap, euphoric choruses (face stays clear) | Glossy, trippy | Slow spin on long notes and pads |
| E5 | Glowing line-art | have `neon_edges`, `line_art` | Beat switches, builds, stylised combos | Raw, artistic | Neon on black pulsing on snares (electronic); ink on paper (lo-fi) |
| E6 | Posterize time (6-12 fps) | have `posterize_time` | Swung drums, lo-fi, dragging bass, Spider-Verse cadence | Tactile, deliberate | 6 fps on heavy bass, snap back to 60 on the drop |
| E7 | Cel-shade banding | new `cel_bands` (`levels`, `palette`) | Bold pop-art moments, comic look | Graphic, punchy | 3 tones + red palette for rock/phonk; 6 pastel for synth-pop |
| E8 | Oil / paint smear | new `paint_smear` (`amount`) | Flashbacks, hallucinations, surreal breaks | Painterly, emotional | Animate amount with string swells |
| E9 | Heat haze | new `heat_haze` (`region` or mask, `amp`) | Fire attacks, explosions, power-ups, screams | Oppressive heat | Speed with bass growls / feedback |
| E10 | Shockwave ripple | new `shockwave` (`t_hit`,`center`) · have `radial_burst` | Punch, footstep, sword clash, bass drop (anchored to the impact) | Concussive | Pair with a sub thump; 2-frame flash built in |
| E11 | Caustics shimmer | new `caustics` (`strength`, `color`) | Underwater, floating, sad R&B, ambient | Weightless, serene | Slow with reverb-heavy vocals |
| E12 | Smoke / ink overlay | new `smoke` (`mode` multiply ink / screen glow, `color`) | Dark rap, drill, gothic; hides rough mask edges | Mysterious | Crimson/toxic green for villains; pale grey for fog |
| E13 | ASCII / matrix grid | new `ascii` (`cell`, `color`) · have `halftone_overlay` | Hacking, simulation, cyber themes | Digital | Bigger `cell` bursts on hat rolls |
| E14 | HUD / camcorder | new `hud` (`style`: rec / camcorder / scope) | Surveillance, sniper scope, home-video memory | Voyeuristic, tactical | Only when asked (on-screen graphics rule) |
| E15 | Time displacement | new `time_displace` (`frames`, `map`) | Reversed swells, pitch-bent vocals, psychedelic solos | Melting time | 6-12 frames of lag; needs motion |
| E16 | CRT phosphor grille | new `crt` (`strength`,`curvature`) | Synthwave, retro games, 80s/90s anime | Warm, vintage | Flicker on quiet intros |
| E17 | Manga multi-panel | have `split_bands`, `panel_wall` · new helper `manga_layout()` (custom builds) | Rivals, combos, ensemble intros | Comic, hype | One panel per snare in the bar before the drop |
| E18 | Droste recursion | new `droste` (`scale`,`n`,`spin`) | Spiralling vocal runs, panic, hypnotic loops | Claustrophobic | Spin on hyperpop/EDM risers |
| E19 | Selective colour pop | new `color_isolate` (`hue`) · have `hue_mask`, `keep_hue_fade` | Blood, a red scarf, glowing powers; tragic lines | Stark, iconic | Snap to it on a heavy drop |
| E20 | Film border frame | new `film_frame` (`style`, `jitter`) | Archival, nostalgic, indie flashbacks | Personal, warm | Steady for piano/acoustic; jittery for punk. Adds borders: only when asked (no-black-bars rule) |

## 6. Extras (beyond the study)
| Name | Key | Use it for | Tune |
|---|---|---|---|
| Glass shatter | `shatter` (`cells`, `spread`) | One showcase break: a hero's world breaking, a glass/ice hit, a dramatic stop -> re-land | 14-22 frames; ~1 s per frame to render |
| Mosaic | `pixelate` (`max_block`) | Game/retro accents, censor-style jokes, digital glitch fills | 4-8 frames |
| Ink-bleed / smoke reveal | `matte_wipe` `mode:"noise"` (+ `color` glowing edge) | Organic reveals on pads, ink/smoke scenes, horror | soft 0.05-0.12; 14-24 frames |
| Gradient / radial wipe | `matte_wipe` `mode:"linear"` (`angle`) or `"radial"` | Clean directional reveals matched to a camera move | angle = the pan direction |
| Luma fade both ways | `luma_fade` `mode` | Hopeful vs somber poetic cuts | see #24 |

## 6b. Reference-learned (EDIT Reels breakdown, v1.9.0, 2026-12-11)
Built in `scripts/fx_lab.py`, tested on frames from the 8 reference reels. Each one is a reel's **signature device**: pick one per edit and repeat it as a motif rather than mixing many.
| Name | Key (params) | Use it for (cue, place) | Feel | Tune |
|---|---|---|---|---|
| Flash-in (white hold, fade up from white) | `in` `flash_in` (`hold` 0.2, `decay`, `blur` 0-1, `angle`) | T1/T2 snare or clap hits; background swap behind an outlined cutout (R1) | Explosive, clean | 6-10 frames centred on the hit; `blur` 0.4-0.7 when the incoming shot moves; never on beats alone |
| Shape windows / mosaic build | `in` `window_reveal` (`shape` box/band_h/band_v/strips/diag/mosaic, `n`, `gap`, `border`, `resolve`, `expand`) | Vocal chops on 8ths (box, bands, strips), a 16th-note build into a hit (mosaic, one panel per 16th), a band that opens into the next shot (R2, R7) | Graphic, rhythmic | frames ~= n x step; mosaic n 4-6; fixed background plate between windows reads as one world |
| Defocus whip | `in` `defocus_whip` (`peak` px at 1080p, `cross`) | Soft/cute or dreamy edits, R&B, the cut inside a sung phrase (R4) | Gentle, melting | 5-8 frames; peak 30-60; no shakes with it |
| Silhouette whiteout | `in` `silhouette_flash` (`color`, `hold`) | An expression change or a word hit in a close-up (R7); needs the slot `mask` for a clean shape | Pop, graphic | 6-8 frames; best on clean silhouettes; text behind the subject stays half-hidden |
| Framed inset | `in` `inset_box` (`box`, `border`, `slide`, `expand`) | Collage pops, a second character entering, memory inserts (R1, R8) | Layered, editorial | 8-14 frames; `expand:false` keeps it as an inset for the whole transition |
| High-key pose | `look` `high_key` (`amount`, `white`, `desat`, `tint`) | A repeating pose motif on 16th swaps after a whiteout (R3) | Stark, bright | white 0.5-0.65; desat 0.8; reuse as a motif, not once |
| Dither / photocopy | `look` `dither` (`amount`, `cell`, `contrast`, `ink`, `paper`) | Memory, intro or "before" shots; animate `amount` 1 -> 0 over ~6 f for a dither-to-colour reveal (R4) | Gritty, nostalgic | cell 2-3 px at 1080p |
| Colour box | `look` `color_box` (`rects`, `desat`, `invert`, `border`) | Colour in a grey life: flip per onset on vocal chops (R8); a box over the face or eyes | Digital, meaningful | toggle on onsets only; keep flicker stretches <= 2 s |
| Rounded screen frame | `look` `screen_frame` (`inset`, `radius`) | Virtual-world, phone or monitor themes; a fixed "frame in the feed" (R3, R8) | Device, contained | inset 0.015-0.03; only when the theme asks for it (no-bars rule) |
| Font roulette (text) | lyrics/stack item `"fonts":[...]`, `"font_every":2` | ONE held or repeated vocal word / voice-line word (R6); never song lyrics | Restless, emotional | 2 f per font, same size/position; <= ~2 s [L:F-01] |

## 7. Not possible here (say so, offer the closest)
AI depth maps and AI rotoscoping (use traced masks + `depth_parallax`), true 3D cameras and Element 3D (use `fly_through`, `panel_wall`), After Effects plugins (Saber, Deep Glow, Twixtor, RSMB: use `neon_outline`/`glow`/`bloom`, native slow-mo + `flow_interp`, `true_motion_blur`), codec-level datamosh (the `datamosh` here drags pixels with optical flow, same look).

## 8. How these lift the edit (rules of use)
- **Motivation first:** the footage motivates it (path_wipe on a slash, pendulum on a swing, slide_push along the run, eye_dive on a stare) or the sound does (bulge on a sub drop, twirl on a reverse cymbal, halation on a swell, pixel_sort/datamosh on distorted 808s). Story transitions carry meaning: eye_dive = memory, silhouette_fill = time/mood shift, ghost_trail = the pose that ends a chapter.
- **One showcase per section**, never the same graphic transition twice in a row; hard cuts stay the default (most cuts in a pro edit are hard cuts).
- **Families per mood:** aggressive = crash_zoom, bulge, impact invert, shatter; euphoric = halation, kaleido, slide overshoot; melancholic = luma_fade, liquid_morph slow, rack_focus, caustics; retro/lo-fi = vhs, crt, film_frame, posterize time; cyber = pixel_sort, datamosh, ascii; dreamy = prism_edges, paint_smear, tilt_shift.
- **Texture looks are chapters, not sprinkles:** switch a look (vhs, cel_bands, color_isolate) at a phrase start and hold it for the section, or flash it on single accents.
- **Test on real footage first:** `python3 -I scripts/fx_lab.py a.png b.png out/` writes a 4-step strip for every transition and a before/after for every look. Then `render_edit.py --test` stills at each cue.
- **Limits:** `pre_reveal`, `silhouette_fill`, `ghost_trail`, `depth_parallax`, `rack_focus` (subject mode) work best with a traced mask; without one they use a luma key or the whole frame (fine on clean silhouettes, messy on busy frames). `datamosh` needs a moving incoming clip. `shatter` and `liquid_morph` are slower to render.

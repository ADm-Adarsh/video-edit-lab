# Technique catalog (topic guide, musical trigger, how it is built here, status)

Status: **built** = function in `scripts/fx.py` (or render_edit.py feature); **recipe** = combine built pieces as described; **limited** = approximation of a plugin/AI tool, say so to the user; **no** = not possible in this environment (offer the closest built option).
Every technique needs a named musical cue (Core rule 1). Strength defaults live in `effects.md`.

## Creative read (creative-analysis)
| Technique | Use | Build | Status |
|---|---|---|---|
| Music mood + texture read | Per-phrase energy, texture, mood candidates, key/mode, transition family | `music_mood.py` (HPSS above 150 Hz, centroid, band shares, onset density, riser slope, Krumhansl key) | built (labels are candidates; confirm by ear) |
| Clip profile (camera language) | Camera move, subject vector, speed + rank, key, hues, punch-in headroom, flashes, uses | `clip_profile.py` (DIS flow + similarity fit, vectors sheet) | built (shot size, angle, emotion by eye) |
| Director's Vision | Logline, vibe sentence, section mood table, hero cuts, coverage gaps, fresh-recipe check | `guides/creative-analysis.md` -> storyboard | recipe |
| Literal vs contrast cutting | Per section: show what the music does/means, or its opposite | creative read step 3 (lyrics never on screen) | recipe |

## Music and timing (music-analysis, sync-pacing)
| Technique | Cue / use | Build | Status |
|---|---|---|---|
| Waveform / band envelopes | Drives every audio-reactive value | `audio_map.py` envelopes.npz (sub, b808, lowmid, melody, snare, hats, rms) | built |
| Tempo, grid, downbeat, feel (half-time) | Everything | `audio_map.py` (+ confidence: grid_confidence, snare_dominance) | built |
| Vibe points (land, groove, slide, dive, roll, re-land, fill, turns, break) | Strongest edits | `audio_map.py` + graph reading | built |
| Vocal / lyric sync | Vocal tracks: words drive cuts, text, state changes | mid-band (300-3000 Hz) onsets + manual word timings in edl `lyrics` | built (word times by ear/graph) |
| Beat sync / anticipatory cut | Cuts 1 frame early (hype), 2-3 late (laid back) | `cut_frame`, render_edit automatic | built |
| Pacing by phrase | Cut density changes only at phrase starts | storyboard rule + render_edit sections | recipe |
| Tempo feel | Cut on the felt pulse (half-time = every 2 beats) | `feel` in music map | built |
| Time remapping / speed ramps ("velocity") | Builds 100->200%, impacts 200%->25%, slow on holds | `speed_table` knots per slot (`speed`) | built |
| Speed drafts (interpreted as quick speed-ramp passes; confirm with user) | Draft ramp curves fast in preview | `--preview` + `speed` knots | recipe (term unconfirmed) |
| Freeze frame / stutter / reverse | Kick rolls, hits, "rewind" fills | speed knot 0 = freeze; reverse = pre-render the window with ffmpeg `reverse` and use it as a source (negative knots are NOT supported) | recipe |
| Posterize time (12 fps look) | Build bars, cutout/paper animation | `posterize_time` | built |
| Frame interpolation (Twixtor-like) | Slow motion < 0.9x on slow shots | `flow_interp` (DIS optical flow) | limited (smears fast action) |
| Storytelling / arc | 3-5 chapters following song sections; ending mirrors music | director agent + storyboard doc | recipe |

## Clip work (footage-clips)
| Technique | Use | Build | Status |
|---|---|---|---|
| True clip segmentation | Every compilation file | `segment_clips.py` (+ catalog sheets) | built |
| Continuity check | Every slot | `window_check.py` | built |
| Moment search | Requested scenes | 1-5 fps scan sheets | recipe |
| Clip tagging (motion, colour, character, story beat) | Shot choice | catalog review by footage-scout | recipe |

## Transitions (transitions)
| Technique | Cue | Build | Status |
|---|---|---|---|
| Hard cut on beat | Pulse | default | built |
| Whip pan | Groove cuts with motion | `whip_frames`, `directional_blur` | built |
| Zoom-through / re-land | First downbeat after a roll | `spring` from ~128% + echo + RGB | built |
| Slight / smooth transitions | Calm sections, emotional cuts | `dissolve`, `dip`, `zoom_transition`; edl `in: dissolve/dip/zoom` | built |
| Flash / negative frame | Landings | `negative_frame`, edl `in: flash` | built |
| Glitch transition | Fill cuts | `glitch`, edl `in: glitch` | built |
| Light-streak burst (X, circle, rays) | Accents, word hits | `light_burst`, edl `in: light_burst` | built |
| Split-screen bands | Accent triplets, character intros | `split_bands`, edl `in: split_bands` | built |
| Torn-paper wipe | Section change, dive | `torn_wipe`/`torn_mask`, edl `in: torn_wipe` | built |
| Card flip (3D tarot) | Reveal, title card | `card_flip`, edl `in: card_flip` | built |
| Spin | Spins, rolls | `spin_transition` + `mirror_edges` | built |
| Iris / shape wipe (circle, star) | Playful reveals | `iris_wipe`; edl `in: iris` | built |
| Mask transition (character wipes the frame) | Hero entrance | masks + composite next shot behind mask | recipe |
| Luma / light-leak / film-burn transition | Builds, endings | `light_leak` + `dissolve` | recipe |
| Datamosh | Rare showcase | hold previous frame, warp by next frame's flow | limited |
| Vector / direction cut | Flow (same direction) or impact (collision) | `clip_profile.py` vectors -> slot choice | recipe |
| Match cut (shape, action, colour) | Melody turns, section changes | vectors sheet pairs; hard cut or short dissolve | recipe |
| J-cut / L-cut (voice or ambience bleed) | Voice lines across cuts, emotional carry-over | offset voice events 0.2-0.6 s from the picture cut | recipe |
| Mirror flip to fix direction | Missing coverage: wrong screen direction | ffmpeg `hflip` source (check text/asymmetry) | recipe |
| Punch-in reframe | Missing close-up | crop/scale within `punch_in_max` from clip_profile | recipe |

## Motion and impact FX (motion-effects)
| Technique | Cue | Build | Status |
|---|---|---|---|
| Shake (spring, directional, rotational) | Snares, drops | `shake_track` | built |
| Micro shake | 16ths of snare rolls | `shake_track` short | built |
| Tricksters (interpreted as stepped random jitter / flicker presets; confirm) | Glitchy holds, rolls | `jitter_track`, `flicker`, `apply_shake` | built (term unconfirmed) |
| Handheld wiggle | Calm holds, "alive" camera | `wiggle` | built |
| Zoom punch / heavy zooms | 808s, landings | `spring_track` (overshoot) | built |
| Overshoot curves / easing | Every animated value | `spring`, `ease_in_out` | built |
| Echo trails | Landings, re-lands, whips | `echo` (lighten) | built |
| True motion blur (RSMB-like) | Fast action, own camera moves | `true_motion_blur` (flow), `directional_blur`, `zoom_blur` | limited |
| RGB split / chromatic aberration | Bass, punches | `transform_rgb_split` | built |
| Mirror edges (motion tile) | Shakes/spins without black borders | `mirror_edges` | built |
| Impact frame (ink / red) | Biggest hit per phrase | `impact_frame`, `line_art` | built |
| Negative frames | Landings only | `negative_frame` | built |
| Strobe / flash | Roll ends | `strobe_bw` | built |
| Glitch, slice shift | Fills | `glitch` | built |
| Turbulent displace (turbs) | Biggest hits | `turbulent_displace` | built |
| Speed lines | Landings | `speed_lines` | built |
| 2.5D parallax / 3D camera | Stills, paper-cut | cutout layers moved at different speeds (`place`) | recipe |
| Lens distortion / fisheye | Rare accents | `cv2.remap` radial map | recipe |

## Masking, rotoscoping, outlines (masking-roto)
| Technique | Cue | Build | Status |
|---|---|---|---|
| Rotoscoped masks | Hero shots | traced polygon -> `refine_mask` (grabCut) -> `propagate_masks` | limited (no AI roto) |
| Text behind character | Title / lyric words | `composite_text(behind=True)` with slot mask | built |
| Neon outline recoloured per beat | Vocal accents | edl `outline`, `neon_outline` | built |
| Rim light | Hero holds | `rim_light`, edl `rim` | built |
| Eye / weapon glow | Stares, drops | `eye_glow` | built |
| Neon edge lines (whole frame) | Accent shots | `neon_edges`, edl `look` | built |
| Background replacement | Character on splatter/colour | edl `bg`, `splatter_bg` | built |
| Colour pop (subject in colour) | Hero after impact | mask + `grade` | built |
| Letterbox break-out (character over the bars) | Hype moments in 9:16 band edits | mask composited after `to_canvas` band | recipe |
| Chroma key | Green-screen overlays | `chroma_key` | built |
| Alpha channels | Overlay PNG/MOV with alpha | read RGBA (cv2.IMREAD_UNCHANGED / ffmpeg `-pix_fmt rgba`), blend with alpha | recipe |

## Paper-cut and collage (papercut-collage)
| Technique | Cue | Build | Status |
|---|---|---|---|
| Paper-cut cutout (torn border, shadow) | 808 dives, showcase | `papercut_assets/over/dive_pose/flyoff` | built |
| Panels behind cutouts | Half-beat swaps | `panel` | built |
| Paper texture | Collage backgrounds, print look | `paper_texture` + `blend(multiply)` | built |
| Torn-paper wipe | Sections | `torn_wipe` | built |
| Stop-motion cutout | Cutouts animated on 12s | `posterize_time` + `place` | recipe |
| Stencils / tribal ornaments | Accents, frame dressing | `stencil_ornament` | built |
| Scribbles / doodles / line art | Vocal hits, rhythm | `scribble_strokes`, `draw_on`, `line_art` | built |
| Halftone cutouts | Comic look | `halftone_dots` inside cutout | recipe |
| Layered collage (2-4 cutouts, parallax) | Intro, chorus | several `papercut_over` with offsets | recipe |

## Typography (typography)
| Technique | Cue | Build | Status |
|---|---|---|---|
| Kinetic lyrics (pop / slam / slide, per syllable) | Vocal words | edl `lyrics`, `kinetic_word` | built |
| Scramble-lock title | Melody runs | `scramble_text`, `composite_title` | built |
| Text behind subject | Title words | `composite_text(behind=True)` | built |
| Difference / neon / RGB text | Accents | `composite_text(mode=...)` | built |
| Drip text | Horror/blood words | `drip_text_mask` | built |
| Mixed fonts per word | Lyric edits | `font` per lyric entry (check `fc-list`) | built |
| Text as mask (footage inside letters) | Title cards | `text_mask` as alpha over footage | recipe |

## Colour (color-grade)
| Technique | Cue | Build | Status |
|---|---|---|---|
| Chapter grades | Phrase starts | `grade` | built |
| Audio-reactive grade | Bass, hits, snare, dropouts | `audio_grade` | built |
| Gradient map / duotone | Accent shots | `gradient_map`, `PALETTES` | built |
| Colour flips per accent | Rolls, vocal accents | `colour_flip`, edl `flip_on_accents` | built |
| Glow / bloom | Bass | `glow` | built |
| Hue isolation | Colour pop | `hue_mask` | built |

## Textures and overlays (textures-overlays)
| Technique | Cue | Build | Status |
|---|---|---|---|
| Grain, dust, vignette | Always (hats drive grain) | `grain`, `dust`, `vignette` | built |
| Halftone | Impacts, calm pulses | `halftone_overlay` | built |
| Lens flare | Landings, melody | `lens_flare`, `brightest_point` | built |
| Bokeh | Emotional holds | `bokeh_layer` | built |
| Light leaks | Builds | `light_leak` | built |
| Scanlines / VHS / CRT | Retro sections | `scanlines` + `glitch` + RGB | recipe |
| Blending modes | Any overlay | `blend` (screen, add, multiply, overlay, difference, lighten, darken, softlight) | built |
| Splatter / blood textures | Horror accents | `splatter_bg` | built |
| Overlay video packs | User-supplied overlays | `blend` or alpha | recipe |
| Pixel sort | Rare | sort rows by luma above a threshold (numpy) | recipe |

## Sound (sfx-design)
| Technique | Cue | Build | Status |
|---|---|---|---|
| Whoosh on whips/transitions | Transitions | `sfx_whoosh` | built |
| Impact boom | Landings | `sfx_impact` | built |
| Riser | Before the drop | `sfx_riser` | built |
| Glitch blips | Kick rolls | `sfx_glitch` | built |
| Mix with ducking | All SFX | `mix_sfx` | built |
| Real SFX samples | User library | load WAV, add to events | recipe |

## v5: fx_lab (44-item transition/effect study, 2026-11-22) - details and when to use: references/fx-library.md
| Technique | Cue | Build (edl) | Status |
|---|---|---|---|
| Motion-tile slide (+ elastic overshoot) | Snares/claps between same-direction shots | `slide_push` (`dir`, `overshoot`) | built |
| S-curve crash zoom | Drops, heavy 808s, sudden close-ups | `crash_zoom` (`peak`, `mode` in/out) | built |
| 3D fly-through | Intros, bridges, line-ups | `fly_through` | limited (2.5D) |
| Pendulum / corner whip | Crashes, scratches, flips | `pendulum_swing` (`anchor`) | built |
| Rotoscope pre-reveal | Snare then kick | `pre_reveal` (incoming mask) | built (mask) |
| Silhouette fill | Verse start, mood/time shift | `silhouette_fill` | built (mask or clean key) |
| Eye / pupil dive | Memory, dream, quiet bridge | `eye_dive` (`center` or `hue`) | built |
| Action-line / weapon wipe | Slash, punch on a sharp hit | `path_wipe` (`p0`, `p1`) | built (hand points) |
| Freeze-frame ghost trail | End of a combo, iconic pose | `ghost_trail` | built (mask best) |
| Page curl | MMV, scrapbook, acoustic | `page_curl` (`corner`) | built |
| Fisheye bulge / pinch | Sub drops, fisheye look | `bulge_cut`, look `bulge` | built |
| Liquid / turbulence morph | Trippy, sad, water/fire | `liquid_morph` (`jagged`) | built |
| Twirl / vortex | Reverse cymbals, risers | `twirl` | built |
| Kaleidoscope cut | Synth peaks, fantasy | `kaleido_cut` | built |
| Slit-scan stretch | Hyper-speed, arps | `slit_stretch` (`axis`) | built |
| Datamosh (flow-driven P-frame bleed) | Distorted 808s, hyperpop | `datamosh` (moving incoming clip) | built (replaces 'limited' row above) |
| Pixel sort | Cyber, glitch-hop | `pixel_sort` (transition + look) | built (replaces 'recipe' row above) |
| VHS / CRT tracking roll | Phonk, 90s, lo-fi | `vhs_roll`, look `vhs`, look `crt` | built (replaces 'recipe' row above) |
| Halation / exposure burn | Swells, explosions, climaxes | `halation_burn` (`color`) | built |
| Luma fade (shadows or highlights first) | Ballads, ambient intros | `luma_fade` (`mode`) | built |
| Glass shatter | One dramatic break | `shatter` | built (slow) |
| Mosaic | Retro/game accents | `pixelate` | built |
| Matte wipe (ink-bleed noise / linear / radial) | Organic or directional reveals | `matte_wipe` (`mode`, `color`) | built |
| Rack focus | Intimate lines, muffled audio | look `rack_focus` (mask) | built |
| 2.5D depth relief | Stills, slow builds | look `depth_parallax` (mask) | limited (no AI depth) |
| Tilt-shift miniature | Ironic/dreamy openers | look `tilt_shift` | built |
| Prism edge refraction | R&B, euphoric chorus | look `prism_edges` | built |
| Cel-shade banding | Pop-art moments | look `cel_bands` (`palette`) | built |
| Oil / paint smear | Flashbacks, surreal breaks | look `paint_smear` | built |
| Heat haze | Fire, power-ups | look `heat_haze` | built |
| Shockwave ripple | Impacts, bass drops | look `shockwave` (`t_hit`, `center`) | built |
| Caustics | Underwater, floating | look `caustics` | built |
| Smoke / ink overlay | Dark rap, gothic | look `smoke` | built (procedural) |
| ASCII / matrix | Cyber themes | look `ascii` | built |
| HUD / camcorder | Surveillance, home video | look `hud` | built (only when asked) |
| Time displacement | Reverse swells, psychedelic | look `time_displace` | built |
| Droste recursion | Spiralling runs, panic | look `droste` | built |
| Selective colour pop | Blood, powers, tragic line | look `color_isolate` | built |
| Film border frame | Archival, nostalgic | look `film_frame` | built (only when asked: adds borders) |
| Manga multi-panel layout | Rivals, combos, pre-drop bar | `manga_layout()` helper (custom builds) | recipe |

## Not possible here (say so, offer the built alternative)
AI rotoscoping/segmentation (rembg, SAM), depth maps, true Twixtor/RSMB plugins, After Effects/Premiere project files, 3D renders, audio stem separation (use band filters instead).

## v4: learned from the NAYDEH "CSM x Tiffany Day" reference (2026-11-21) - when to use: references/playbook.md
| Technique | Cue | Build | Status |
|---|---|---|---|
| Black frames on mute gaps | Silent gaps between chops | slot `"src":"black","exact":true` | built |
| Eye glow, auto-found | Stare, last note before silence | `eye_glow` + `hue_blobs` (edl `eyes.auto`) | built |
| Glow-only fade with trails | Last note before silence | `keep_hue_fade` (edl `glow_fade`) | built |
| Brightness-threshold reveal / hide | Entry after silence / phrase end | `luma_matte`, `luma_reveal`, `luma_hide` (edl `in: luma_reveal`, `out: luma_hide`) | built (high-key shots) |
| Neon / electric path line | Sung word, energy moment | `neon_path` (edl `neon_paths`, `electric`) | built (hand-placed points) |
| 3D panel wall with pop-ins | Melody/accent run, memory montage | `panel_wall` (edl slot `panel_wall`, camera keys) | built |
| Spin whip | Section change after a fill | `rotational_blur`, `spin_whip` (edl `in: spin_whip`) | built |
| Light-streak cross + ring | Build peak, flash in footage | `light_cross` (edl `bursts` cross, `in: light_cross`) | built |
| Radial light burst | Hit on a close-up, fireworks | `radial_burst` (edl `bursts` radial) | built |
| White-out with light leak | Intro phrase end | `whiteout` (edl `in: whiteout`) | built |
| Kaleidoscope | Hat-roll fill | `kaleidoscope` (edl `look.kaleido`) | built |
| Silhouette (white on black) | Final hit, outro | `silhouette` (Otsu key or mask; edl `look.silhouette`) | built |
| Text with footage inside | Held word, title on a melody run | `footage_text` (edl `text_window`) | built |
| Stacked neon kinetic text | Vocal phrase, several words | `kinetic_stack` (edl `stack`) | built (non-lyric words) |
| Perspective text on a plane | Word living in the scene | `perspective_text` (lyrics `quad`) | built (occlusion needs mask) |
| Colour chapters | Section changes | `chapter_look` + PALETTES blue_pool, warm_city, red_chapter, magenta_red, false_colour, pastel_end | built |
| Clean bloom look | Whole edit (pro/clean briefs) | `bloom`, edl `texture` (grain, dust, bloom, vignette) | built |
| Character over a graphic disc / flag | Hero hold | mask (masking-roto) + drawn background (`bg`) | recipe (slow shots) |
| Lyrics on screen | - | - | no (never reproduce lyrics; use non-lyric words) |

## Motion graphs, direction, text placement, QA (v1.4.0)
| Technique | Use | Build | Status |
|---|---|---|---|
| Style profile (4 vectors + clash rule) | Every edit, before the storyboard | `scripts/style_profile.py` + presets/ | built |
| Speed-graph bridge across a cut (suction -> peak on cut -> snap-and-glide, velocity-matched) | Every cut with motion v2 | `motion.Rig.bridge`, slot `bridge` (push/punch/zoom/whip/swing/spin) | built |
| Audio-shaped curves (attack -> handle steepness, decay -> settle length) | Automatic per cut | `motion.audio_shape`, `motion.py plan` | built |
| Live pre-roll for centred two-shot transitions (no frozen incoming) | Every two-shot transition in v2 | render_edit `pre` + `seam_bridge` ease | built |
| Perspective swing / yaw on bridges | Whips, swings, melody turns | `motion.Rig.matrix` (homography) | built |
| Zoom headroom while displaced (no mirrored doubles) | Pushes, whips | `motion.Rig.matrix` | built |
| Recoil / overshoot hit inside a shot | Heavy 808, clash | slot `hits` | built |
| Drift on every held shot | Holds, calm sections | `motion.Rig.drift` (auto in v2) | built |
| 3-phase velocity ramp fitted to the source | Hit clips from >= 48 fps packs | slot `ramp`, `motion.ramp` | built |
| Blur from real camera speed | Every moving frame | `motion.Rig.apply` (caps from learnings) | built |
| Motion report (stillness, speed around cuts, wind-up, peak offset, frozen runs, speed graph) | QA of every version, reference breakdowns | `motion.py check` | built |
| Text placement (thirds, negative space, subject/face avoidance, colour advice) | Every text item | `scripts/text_place.py` | built |
| Lessons as lint rules | Before every render | `scripts/edl_lint.py` | built |
| Text pop + blur-in entrance, camera-lagged | Vocal onsets | recipe: `snap_glide` scale + blur, `Rig.lagged` | recipe |
| Sidechain ducking under dialogue | Voice lines over music | recipe: ffmpeg `sidechaincompress` / volume envelope in the mix | recipe |

## v1.9.0: reference-learned (EDIT Reels breakdown, 2026-12-11) - when to use: references/fx-library.md 6b
| Technique | Cue | Build (edl) | Status |
|---|---|---|---|
| Flash-in background swap (white hold, fade up from white) | T1/T2 snare/clap hits | `in` `flash_in` | built |
| Shape windows: box / bands / strips / diagonal / chevron mosaic | Vocal chops on 8ths, 16th builds into a hit | `in` `window_reveal` | built |
| Gaussian defocus whip | Soft/cute edits, cuts inside a sung phrase | `in` `defocus_whip` | built |
| Silhouette whiteout | Close-up expression change, word hit | `in` `silhouette_flash` (+ slot mask) | built |
| Framed inset (bordered box, slides, expands) | Collage pops, memory inserts | `in` `inset_box` | built |
| High-key white pose block | Pose motif after a whiteout, swaps on 16ths | `look` `high_key` | built |
| Bayer dither / photocopy, dither-to-colour reveal | Intro/memory shots | `look` `dither` (animate `amount`) | built |
| Colour box in a grey frame | Colour flicker on vocal chops | `look` `color_box` | built |
| Rounded screen frame | Virtual/phone themes | `look` `screen_frame` | built |
| Font roulette on a held word | Held / repeated vocal word, voice line | lyrics/stack `fonts` + `font_every` | built |
| Box-to-word reveal (white bar becomes the word) | Word hit after a single letter | stack items + a white rect layer (recipe) | recipe |
| Held-note / repeated-figure detection | Planning the R6-style answer | `music_features.py` types `hold`, `repeat` | built |
| Reference cut-vs-hit audit + spectrogram plot | Reference breakdowns | `reference_analyze.py` (cut_sync, av_plot.png, --focus) | built |
| Strobe / flash-risk windows | Delivery gate | `anomaly_scan.py` | built |


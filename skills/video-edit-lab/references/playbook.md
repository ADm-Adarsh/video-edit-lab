# Playbook: applying techniques by song section, music cue and footage

Use this when planning a storyboard (storyboard), choosing transitions/effects (guides/transitions.md, guides/motion-effects.md), colour (guides/color-grade.md) or text (guides/typography.md). It turns the technique catalog (`techniques.md`) into decisions. Techniques marked **v4** were learned from a pro reference (NAYDEH, "CSM x Tiffany Day", 2026-11-21) and are built in `scripts/fx.py` + `render_edit.py`; edl keys are documented at the top of `render_edit.py`; a working example is `examples/edl_v4_demo.json`.

## 0. Before choosing anything
1. **Find what the listener follows.** Check for vocals even in "melodic" intros (mid-band onsets + listen + reference edits on the same song). Vocal sections are driven by word accents; instrumental sections by the drum/808 grid. Mixed tracks switch per section.
2. **If a reference edit on the same song exists, run reference-breakdown first** and cross-correlate its audio with the track (offset is usually < 0.1 s, so its times map onto the music map directly).
3. **Give every section a colour world** (chapter) and a density (cuts/s) before picking effects.
4. **Never put song lyrics on screen or transcribe them.** Use the same text moves with words the user supplies that aren't lyrics (title, character names, handle, a countdown) on the same vocal accents.
5. **Do the creative read first** (`guides/creative-analysis.md`): vibe sentence, music texture and mood per section, footage camera language and vectors (`music_mood.py`, `clip_profile.py`). Sections 1-5 are defaults by cue; sections 6-11 decide between them for this song and these clips.

## 1a. Default effect map by music element (moved from SKILL.md in v1.4.0; strengths in effects.md)
Defaults for trap/phonk/EDM cues. Choose between them with the creative read (mood, texture, footage); other genres: playbook section 10.
| Music element | Effect |
|---|---|
| Mute gap / silence | Black frames on the exact gap + voice-line SFX; glow-only fade (one colour or eyes stay) on the note before |
| Calm intro accents | Long holds; brightness reveal/hide (high-key shots), neon line draw-on, 3D panel wall (one panel per accent), white-out at the phrase end |
| Vocal phrase over a calm shot | Footage-filled word, stacked neon words or perspective text (non-lyric words); text behind the character on slow shots |
| Pickups before a drop | Black + flash frames; one word/number per pickup |
| Drop / phrase landing (hype) | 2-frame negative, long echo trail, heavy spring shake with rotation, lens flare, halftone burst, speed lines |
| Drop (held back) | Calm colour chapter, slow motion, long holds; energy saved for the next landing |
| Landing on a close-up | Radial light burst, then an inverted B&W impact frame |
| Groove: 808 hits | Spring zoom punch by hit strength, exposure pump, RGB split, glow |
| Groove: snare | Directional spring shake with rotation, cool contrast snap |
| 808 slide up | Slow zoom creep, glow swell |
| 808 dive (+ downlifter) | Paper-cut cutout that sinks/shrinks/tilts with the bass; background swaps on the beat; colour drains |
| Kick roll | Per kick: 1-frame shutter, alternating hard shake, negative on alternate kicks, colour flip, glitch every 3rd |
| Re-land after a roll | Zoom-through (~128%), echo, RGB burst, flare |
| Hat/snare roll fill | Hyper cuts, glitch transitions, strobes, micro shake per hit; kaleidoscope for 0.2-0.5 s |
| Riser / build | Speed ramp up, zoom creep/blur, light leaks, 12 fps posterize, strobes accelerating, colour drain then slam; light-streak cross + ring on the peak |
| Stop / bass dropout | Freeze or drain, red chapter, one voice line |
| Section change | Colour chapter switch + spin whip, white-out or torn wipe |
| Melody turns / lead | Lens-flare bloom; strength follows melody level |
| Melody run before the drop | Title letters lock one per note (scramble -> name) |
| Break / outro | Remove hits; slow motion, long fading echo, silhouette or pastel chapter, letterbox closing, small credit, fade to black |
| Always | Vignette breathing with bass, motion blur along camera moves, bloom; grain (with hats) and dust per `texture` |

## 1. By song section
| Section | What the listener feels | Do | Don't |
|---|---|---|---|
| Stutter chops with silent gaps | Hook, attention | Clip / **black** / clip / black on the exact mute frames (`"src":"black","exact":true`); voice-line SFX in the gaps; v4 **eye glow** on the first chop | Fill the gaps with picture or music-reactive effects |
| Soft or melodic intro (vocal or not) | Curiosity, mood | Long holds on accents; v4 **glow-only fade**, **brightness reveal/hide**, **neon line**, **3D panel wall** (one panel per accent), **white-out with leak** at the phrase end; light bloom, little grain | Shakes, RGB split, hard flashes |
| Vocal phrase over a calm shot | Words matter | v4 **stacked kinetic text** / **footage-filled text** / **perspective text** on syllables with non-lyric words; text behind the character on slow shots (mask) | Text on fast action; more than one text style per phrase |
| Silence or countdown before a drop | Tension | Black with flash frames on each pickup; one word or number per pickup (outline + glow); voice line in the silence | Effects on every small sound |
| Drop, hype version (phonk, trap, EDM) | Release | Negative 2 frames, echo, heavy shake, halftone, speed lines on the land; cut on the felt pulse; 808 zoom punches | Changing density mid-phrase |
| Drop, held-back version | Emotion, contrast | v4 **chapter** blue_pool / warm_city, slow motion, 1.5-3 s holds; spend energy on the next phrase landing and the last drop | Using this on a track whose drop is the climax |
| Phrase landing inside a drop | Head nod peak | v4 **radial burst** on a close-up (eye, object) then an inverted B&W impact frame | Repeating the same landing effect every phrase |
| Stop / bass dropout | Breath | Freeze or drain; v4 **red_chapter** gradient map; one voice line | Moving camera, flares |
| Build / riser | Anticipation | Speed ramp, zoom creep, 12 fps stutter, strobes accelerating; v4 **light-streak cross + ring** peaking on the land (great with a flash in the footage) | Starting the showcase effect before the last bar |
| Final drop | Climax | Fastest cuts only in rolls/fills; v4 **false_colour** / magenta flips on hits, **kaleidoscope** on one fill, **electric line** on a straight edge (ground, blade, barrel) | Using every effect at once; hiding story beats |
| Outro / 808 tail | Resolution | v4 **silhouette** or pastel_end chapter, slow zoom, echo, letterbox close, small credit on black | New information |

## 2. By music cue (v4 additions)
| Cue | Technique | Strength / timing default |
|---|---|---|
| Last note before a silence | `glow_fade` (glow-only fade), 0.2-0.35 s | keep one colour (eyes/blood/fire); trails only if the shot moves |
| First note after a silence, vocal entry | `in: luma_reveal` 12-20 frames | needs a high-key shot (windows, sky, café) |
| End of a phrase before a pause | `out: luma_hide` 10-16 frames | darkest areas vanish first |
| A sung word / melody accent (calm) | `neon_paths` draw-on 0.1-0.15 s, hold to the next accent | colour = chapter accent; 3-6 px at 1080p |
| Run of melody notes / accents | `panel_wall`, one panel `pop` per note | 4-8 panels; camera drifts 15-30° yaw over the phrase |
| Section change after a fill | `in: spin_whip` 8-12 frames | `deg` 90-140 |
| Phrase end in an intro | `in: whiteout` 14-20 frames | leak colour from the next chapter |
| Build peak / hero reveal / flash in footage | `bursts` kind cross (0.6-1.6 s) | centre on the flash; linger with the riser tail |
| Hit on a close-up | `bursts` kind radial 0.3-0.5 s | centre on the eye/object |
| Hat-roll fill | `look: kaleido` 0.2-0.5 s | 6 segments, slow rotation |
| Held vocal word / title on a melody run | `text_window` letters on syllables, `glitch_from` on the next hit | height 0.3-0.42; outline in the accent colour |
| Vocal phrase, several words | `stack` items, one per syllable | mixed heights 0.12-0.2, neon colours, leave together on the next downbeat |
| Word that "lives" in the scene | lyrics entry with `quad` (wall, floor, sign) | match the plane's perspective by eye from a still |
| Electric/energy moment | `neon_paths` with `electric` 4-10 | change seed per frame (automatic) |

## 3. By footage
| Footage | Works | Avoid / note |
|---|---|---|
| High-key (café, sky, windows) | luma reveal/hide, white-out, silhouette (dark subject), stacked text | glow-only fade looks flat unless there is a coloured element |
| Night / dark | glow-only fade, neon lines, light cross, radial burst, eye glow | luma reveal shows almost nothing; silhouettes need bright backgrounds |
| Close-ups of faces | eye glow (`eyes.auto` = iris colour), radial burst, text behind (mask) | panel wall (faces get too small) |
| Many short similar shots (montage) | panel wall, kaleidoscope | single-clip techniques |
| Fast action | hard cuts, spin whip, electric lines, gradient flips | text behind subject, hand masks, optical-flow slow motion |
| Letterboxed sources (Twixtor packs) | crop to fill for drops, keep bars for intros | silhouette/keys: bars are excluded automatically (luma <= 6) |

## 4. Colour chapters (v4 `chapter`)
blue_pool (calm, night, underwater) · warm_city (romance, lights) · red_chapter (violence, stop, tension) · magenta_red (accent duotone behind big words) · false_colour (single hit frames) · pastel_end (resolution). Change only at phrase starts; amount 0.5-0.8 keeps line art. Pair with `texture: {"grain":0.5,"dust":false,"bloom":0.3-0.4}` for the clean pro look; keep full grain only for gritty/retro briefs.

## 5. Limits to tell the user
- Eye auto-detection needs a saturated iris colour; otherwise give `pts` by hand.
- Text behind a character, neon lines along a character and background replacement need hand masks: slow shots only.
- Transitions out of a `panel_wall` slot read that slot's base clip, not the wall: leave the wall with a hard cut, `out: luma_hide` or `whiteout`.
- Panel walls render at about 0.5 s per frame at 1080p (6 panels).
- No real 3D camera tracking; electric lines are drawn, not tracked.

## 6. By mood (set from the creative read; scales sections 1-5)
| Vibe | Pacing | Motion / speed | Transition family | Colour + texture | Effect budget | Avoid |
|---|---|---|---|---|---|---|
| Aggressive, menacing, cold confidence (phonk, drill, dark trap) | Holds that suddenly snap; hard cuts on the felt pulse | Slow-mo walks and stares between fast impacts; low angles | Hard cuts, negatives, zoom-throughs, spin whips on fills | Red/black, desaturated with one hot colour; crisp contrast | 0.8-1.0 on drops, 0.3 between | Pastels, soft dissolves on hits, bouncy springs |
| Euphoric, triumphant, playful (EDM, J-pop OP, hype pop) | Fast but bouncy; density rises each chorus | Upward and forward motion, push-ins, spins | Whips carrying motion, light bursts, white-outs, iris/card reveals | Saturated, warm highlights, flares, bloom | 0.7-0.9 | Drains, horror textures, long black |
| Tense, urgent, restless | Accelerating cut rate through the phrase | Handheld, fast pans, push-ins | Hard cuts, glitch on stabs, strobes at the peak | Cold, high contrast, flicker | 0.6-0.8, rising | Lingering dissolves before the release |
| Melancholic, longing, intimate (ballad, sad pop, slowed) | Long holds 2-4 s; cut on breaths and phrase ends | Slow push-ins, slow-mo, still faces | Dissolves, luma reveal/hide, white-out, L-cuts with voice | Blue/teal or faded warm; soft bloom, light grain | 0.2-0.4; one glow/eye moment per section | Shakes, RGB split, flash frames on soft vocals |
| Brooding, mysterious, detached | Slow, then one sharp event per phrase | Static frames, slow tilts, silhouettes | Luma hide to black, dip, slow zoom transitions | Low-key, single accent hue, deep shadows | 0.3-0.5 | Busy overlays, bright flares |
| Warm, nostalgic, dreamy (lo-fi, city pop, chill) | Relaxed, on the beat or just behind it | Gentle drift, parallax, slow pans | Dissolves, light leaks, panel walls, soft zooms | Warm faded, pastel_end, grain, light leaks | 0.3-0.5 | Negatives, glitch, heavy shakes |
| Laid-back, cool, groovy (R&B, chill trap) | One cut per felt pulse, 2-3 frames late | Sway, slow walks, smooth gimbal-like moves | Hard cuts and smooth whips, match cuts | Warm city / magenta, clean bloom | 0.4-0.6 | Hyper cuts outside fills |
Mood can change per section (an intimate intro into an aggressive drop is common): switch the row at the section change, on a phrase start.

## 7. By sound texture (what motivates a transition or effect)
| Sound | Feels like | Transition / effect that matches it |
|---|---|---|
| Snare crack, clap | A hit, a slap | Hard cut 1 frame early; directional shake; cool snap |
| Kick + 808 together (land) | Floor drop | Negative 2 frames, zoom-through, impact frame, flare |
| 808 swell / long sub note | Weight, pressure | Slow zoom creep, glow swell, RGB rumble; hold the shot |
| 808 slide up | Lift | Upward camera or subject motion, rising zoom, tilt up |
| 808 dive, downlifter | Falling | Downward motion, camera fall, paper-cut sink, colour drain |
| Kick roll | Stutter, anticipation | Per-kick shutters/flips, freeze-stutter, glitch every 3rd |
| Hat roll, snare roll | Acceleration | Hyper cuts, micro shakes, strobe at the end, kaleidoscope (short) |
| Riser, reverse cymbal, white noise up | Inhale before release | Speed ramp up, push-in, accelerating strobe, drain then slam on the hit |
| Tape stop, pitch-down | Time breaks | Speed ramp down to freeze, desaturate, slow spin |
| Pad swell, synth wash, choir | Air, memory | Dissolve, superimposition, light leak, white-out, slow push |
| Piano or pluck notes | Clean points | One clean change per note: panel pop, neon line draw-on, text letter lock, colour flip |
| Guitar strum / chug | Momentum | Cuts on strums, whips on slides, shakes on palm mutes |
| Strings swell | Rising emotion | Slow push-in on a face, slow-mo, warm glow up |
| Vocal entry, held note | A person speaking | Cut to a face or eyes on the entry; hold on the note; no effects on top |
| Vocal breath, ad-lib, vocal chop | Intimacy, texture | J-cut (sound first), flash frame or stutter on chops |
| Reverb or echo tail | Fading memory | Echo trail, glow-only fade, luma hide, L-cut into the next shot |
| Glitchy stutter edit in the beat | Fracture | Glitch, slice shift, RGB split, datamosh-like hold |
| Silence, mute gap | Breath, shock | Black or a held frame; a voice line; nothing music-reactive |
| Vinyl crackle, lo-fi noise | Old memory | Grain, scratches, light flicker (a 4:3 window only if the user asks: no black bars by default) |
Every transition must answer "which sound or which camera move made me do this". If neither, use a hard cut.

## 8. By camera move and motion vector (clip_profile.py)
| Situation | Do | Why |
|---|---|---|
| Subject moves L->R in shot A | Next shot also moves L->R (or the camera pans the same way) for flow; whip in that direction | Momentum carries across the cut |
| Hard hit, drop, clash | Slam A (L->R) into B (R->L) or into a frontal shot | Collision reads as impact |
| 808 slide up, lift, riser | Clips with upward motion, tilt up, push-in | Picture rises with the pitch |
| 808 dive, downlifter, fall | Downward motion, tilt down, pull-out, camera fall | Picture falls with the bass |
| Camera roll / spin in footage | Spin whip in the same rotation | The move becomes the transition |
| Push-in ends on a face/eye | Cut on the next hit to an ECU or a zoom-through | Escalation |
| Pull-out | Phrase end, reveal, ending | Release |
| Static shot after fast ones | Use on a stop, break or held vocal | Contrast resets the eye |
| Matching shapes, actions or colours across clips | Match cut on a melody turn or section change | Joins places seamlessly |
| Handheld shake | Tense sections; avoid in calm ones unless intended | Shake reads as anxiety |
| Wrong direction for the plan | Mirror the clip (check no text or asymmetric marks) or pick another | Keeps the vector plan |
Pick per section from the matching `motion_rank` band: calm sections from the bottom third, grooves from the middle, drops and rolls from the top third.

## 9. Shot-size grammar
- Alternate wide, medium and close. Don't cut medium -> medium or CU -> CU of the same framing unless it's a deliberate rhythmic jump-cut sequence (on repeated hits, a stutter chop or a kick roll).
- Wide shots open sections and set place; close-ups carry vocals and emotion; ECUs (eyes, hands, a weapon) land hits.
- Escalate into a drop: wide -> medium -> close -> ECU across the pickups, then land on the strongest image.
- Low angles for power and menace, high angles for weakness, Dutch for unease: match the section's mood.
- After a run of close-ups, a wide shot lets the viewer breathe.

## 10. Beyond trap and phonk (what the listener follows by genre)
| Genre | Cut on | Pacing | Transitions | Watch for |
|---|---|---|---|---|
| Vocal pop / ballad | Words, breaths, phrase ends; snare in the chorus | Slow verses, faster chorus | Dissolves, L-cuts, luma reveals; hard cuts in the chorus | Never bury the vocal under effects |
| Rock / metal | Snare and guitar accents; double-kick runs = rolls | Driving, steady | Hard cuts, whips, shakes on palm mutes, flash on crashes | Breakdowns = drops; solos = showcase moments |
| EDM / house (four-on-the-floor) | Kick every beat; changes every 8/16 bars | Steady pulse, big builds | Ramps and strobes in builds, white-out or negative on the drop | Don't cut every kick: cut every 2nd or 4th |
| Lo-fi / chill / city pop | Behind the beat, chord changes | Relaxed, long holds | Dissolves, light leaks, drifts, panel walls | Low effect budget, warm texture |
| Orchestral / cinematic / OST | Swells, hits, choir entries | Phrases of 8+ bars | Slow push-ins, dissolves, hard cut on the big hit | Silence before the hit is the biggest moment |
| J-pop / anime OP | Vocal lines and drum fills; key change = climax | Fast and bright, with title moments | Whips, card flips, light bursts, iris reveals | Credits-style text moments only if asked |
| R&B / slow jam | Snare on 2 and 4, vocal runs | Laid back | Smooth whips, match cuts, slow zooms | Cut 2-3 frames late |
| Acoustic / folk | Strums, vocal phrases | Gentle, story first | Dissolves, slow pans, natural cuts | Effects mostly off |

## 11. Missing coverage: workarounds
| Gap | Workaround | Limit |
|---|---|---|
| No close-up of a key moment | Punch-in crop within the clip's `punch_in_max` | Soft sources blur above ~108% |
| Motion goes the wrong way | Mirror the clip (ffmpeg hflip source) | Not on text, logos, scars or asymmetric designs |
| Need upward motion but have downward | Reverse the window (pre-render ffmpeg `reverse`) | Check reversed physics (smoke, hair, fire) |
| Shot too short for the hold | Slow it (native slow-mo, then `flow_interp` < 0.9x on slow shots) or freeze the last frame on the cue | Optical flow smears fast action |
| No establishing / wide shot | Brightest wide-ish clip + slow pull-out, or a colour chapter card with the title | Say it's a workaround |
| Nothing fits a short accent | Flash frame, black, light leak, colour flip on the previous shot | Use sparingly |
| Same shot needed twice | Second use in a different chapter look, crop or speed | Not within ~8 s of the first use |
| No transition shot between two places | Match cut on shape/colour, whip, white-out | Needs a sound to motivate it |
| Too few clips for a dense drop | Panel wall, paper-cut of stills, split bands, in-clip punches on accents | Tell the user which clips would help |
Always flag the gap in the storyboard and the reply; never hide it.

## 12. v5 transitions and looks: quick picks (full table: fx-library.md)
| Moment | First choice | Alternatives |
|---|---|---|
| Same-direction shots on a snare | `slide_push` (dir = subject vector) | whip, spin_whip |
| Riser peak -> drop | `crash_zoom` in, then out on the 808 | bulge_cut, halation_burn (euphoric) |
| Slash / punch on a sharp hit | `path_wipe` along the blade | impact invert, shockwave look |
| Snare then kick, hero entrance | `pre_reveal` (mask) | silhouette_fill |
| Into a memory / dream / quiet bridge | `eye_dive` | liquid_morph slow, luma_fade |
| End of a combo, beat switch | `ghost_trail` | echo, cutout carry-over |
| Reverse cymbal / scratch | `twirl` | pendulum_swing |
| Distorted 808 / glitch section | `datamosh` (moving clip) | pixel_sort, vhs_roll |
| Emotional swell / climax | `halation_burn` | whiteout, luma_fade shadows |
| Ballad / ambient phrase end | `luma_fade` | matte_wipe noise, dissolve |
| Section look (held for the section) | `vhs`, `cel_bands`, `color_isolate`, `caustics`, `tilt_shift` | chapter grades |

## 13. Motion graphs by cue (motion v2; full guide: guides/motion-graphs.md)
Bridges are planned automatically (`motion.py plan`) from the mood family + each cut's attack/decay; override per slot only when this table says otherwise.
| Cut / moment | Bridge kind | Out -> in curves | Settle (fi) | Note |
|---|---|---|---|---|
| Groove cut, same screen direction | `push` (dir = subject vector) | suction -> razor_snap / snap_glide | 8-12 | the default flow cut |
| Drop / phrase landing | `punch` | suction -> razor_snap | 6-10 | lands zoomed in on the hit, glides out; never a travel move [L:MO-04] |
| After / before a black slot | `none` | - | - | hard cut + negative + shockwave [L:T-05] |
| Riser peak into the drop | `zoom` (zoom-through) | riser_in -> razor_snap | 8 | out curve mirrors the riser's swell |
| Whip in the footage, fill, fast change | `whip` | suction -> snap_glide | 8-10 | big smear, perspective yaw |
| Melody turn, pad, dreamy phrase | `swing` or `zoom` | sine_drift -> long_glide | 24-48 | long tail = reverb tail |
| Roll in the footage / section change after a fill | `spin` | suction -> snap_glide | 10 | pairs with spin_whip |
| Heavy 808 / clash inside a shot | slot `hits` (recoil) | recoil | 14 | overshoot 3-9% then settle |
| Hit clip from a >= 48 fps pack | slot `ramp` | 3.5x -> 0.32x on the hit -> 0.85x | - | fitted to the source length [L:MO-02] |
| Held calm shot | drift (automatic) | sine_drift | - | never fully still; <= 4% zoom |

## 14. Music feature -> visual answer (new in 1.5.0; `music_features.py` finds candidates, confirm by ear)
| Music does | Visual answer | Notes |
|---|---|---|
| Riser (high band climbs) | BUILD: speed lines creep in, slow push, radial colour stretch, edges close, exposure lift | Release everything on the hit; never cut mid-riser unless on its own onsets |
| Vacuum / pre-hit dip | INHALE: ink drain or print, darken, inward blur, 5-7 f | Mirrors the audio dip; makes the hit land bigger |
| Sub slam (>= 20 dB) | SHOCKWAVE ring + 2-f impact frame + shake | Signature: max ~6 per minute |
| Dropout (sub falls >= 7 dB) | HOLD one shot or print it (ink/halftone), colour returns on the comeback | Colour can be earned |
| Sustained tail note | ONE continuous shot, one element per note (tag, seal, page close) | No cuts after the final hit |
| Dense hit stretch | Raise pace: impact frames on T2, 8th-note punch, exposure ticks on T3 | Check `pace_report.py`: no SLOW window |
| Silence / gap | Black or held frame, exact frames | Planned gaps go into `anomaly_scan.py --gaps` |
| Swung chop (roulette) | Swap on measured onsets, 1/32 mid-swap only after T1/T2, last clip plays into the fade | Roulettes stay plain |

### Pace curve
Picture rate (cuts + impact frames + punches per s) must track music density: intro low, build rising, climax highest, tail one shot. Measure per 3 s window; fix SLOW climax windows before delivery.

### Theme method
1. Start from what the user already approved (the intro look, a reference frame). 2. Find the character's origin world (manga page, ink, crest colours). 3. Write the bible: <= 4 colours, one texture, one print style, one phrase-hit motif, one type style, one signature. 4. Pull off-theme source colours toward the palette (hue-targeted). 5. End in the opening's world. Example: LUFFY -> INK TO LEGEND (cream/ink/red/gold, panel slams, closing page, hanko seal).

### Impact frames
2-frame manga treatment (ink outline + halftone + red/gold flash) on T2 hits in dense stretches; full-colour hero frame on T1. Never on beats alone.

## 15. Signature devices learned from references (new in 1.9.0; EDIT Reels breakdown 2026-12-11)
Every strong reference carried ONE signature device, repeated on a clear rhythm. Pick one per edit in the theme bible (the "signature" slot) and repeat it as a motif; the rest stays hard cuts + motion.
| Edit type / music | Signature device (key) | Repeat it on | Reference |
|---|---|---|---|
| Hype, voice-line intro, big drop | Flash-in background swap behind an outlined cutout (`flash_in` + `bg`/`outline`) | T1/T2 snares only | R1 Solo Leveling |
| Saga / ensemble montage, chopped intro | Shape windows on one fixed plate (`window_reveal` box/bands/mosaic) | 8th chops; mosaic one panel per 16th into a hit | R2 Black Clover |
| Raw flow fight edit | Beat whip (motion.py spike) + high-key pose block (`high_key` on 16th swaps) | Every beat after the drop | R3 |
| Soft / cute character edit | Defocus whip + dither-to-colour (`defocus_whip`, `dither`) | Phrase changes | R4 Killua |
| Emotional voice-line edit | Slam-in serif, key word in a colour, word tucked behind a hand (`typographer` + masks) | Syllables of OUR words / voice lines | R5 Tokyo Ghoul |
| Love / memory edit | Font roulette + memory flicker on the held or repeated word (`fonts`, `music_features` hold/repeat) | One held note, <= ~2 s | R6 Demon Slayer |
| Bright romcom / idol | White mattes as transitions and reveals (`silhouette_flash`, `window_reveal` band_h) | Every 2 beats | R7 Dress-Up Darling |
| Lonely-to-connected, virtual world | Colour box in a grey frame + framed insets + screen frame (`color_box`, `inset_box`, `screen_frame`) | Vocal-chop onsets; chorus doubles the pace | R8 |

**Rules from the breakdown**
- Lock main cuts to ONE grid level (every beat, or every 2 beats); faster moves are fills inside it. The best-synced refs (R2, R7) put 82-92% of main cuts within 2 f of a hit, about 1 f early.
- The section change drives the look change: drop = new look, drone/dropout = darkness or one held colour world, breakdown = long hold (<= 2.5 s on reels), chorus = pace doubles.
- Held or repeated vocal figures get ONE answer for their whole length (hold, glow hold, font roulette, memory flicker on a fixed clock), not drum-grid cuts through them.
- Text behind the character is the strongest premium cue; keep our rule: voice lines, titles, our own words, never song lyrics.
- Fast flicker (roulettes, colour flips) <= ~2 s per stretch; `anomaly_scan.py` flags strobe / flash-risk windows.
- Bookend: end in the opening's world (plate, shot or look).


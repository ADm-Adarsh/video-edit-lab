# Learnings (read section 0 + your stage's topics before a job; append after every version)

Live, condensed log. Format: `- YYYY-MM-DD | lesson | how to apply` (the "why" of older lessons is in `learnings-archive.md`, not read by default). **[L:ID]** = enforced by `scripts/edl_lint.py`; the linter catches it, so plan with it but don't re-check by hand. Project details go in `case-studies/`. A lesson that changes a core rule also updates SKILL.md.
Folded 2026-12-11 (v1.9.0): TAKOPI v1-v4 and SUKUNA v1-v2 pending files + the EDIT Reels breakdown.
Stage -> topics: music 1 · footage 2 · director 3,4,11 · vfx 4,7,11 · colour 5 · type 6 · sound 12 · reference 8 · render/QA 9,11 · everyone 0,10.

## 0. Always (every stage)
- Music decides everything: every cut/effect names a musical moment; no cue, no effect. [L:S-01]
- Creative read before any recipe; case studies are examples, not templates; at least one new hero moment per edit.
- Never transcribe or show song lyrics, even when asked; lyric files are for timing only. [L:X-02]
- Masks: no AI roto here; QA every masked shot at full res (face, hair, belt): solid, no holes, no ghost doubles. [L:M-01]
- Never overwrite or delete: version renders (`<edit>_vN_60fps.mp4`), archive old material.
- You can't watch or hear renders: QA is visual + metric (`motion.py check`, cut detector, stills); tell the user what to check with timestamps.
- Save every build asset (masks, freezes, helper modules) into the edit's `edit-work/` on the PC, not only the container. Without them a later version can't be rebuilt.
- Taste calls get a 3 s A/B preview (2-3 labelled variants side by side) before any full render; measurable calls get a number first. (LUFFY: 4 cutout and 3 tag rounds were guesses built as full versions.)
- Change only what was asked; never copy a fix into another section unasked.
- Delivery gate on EVERY version (v1 too): `sync_audit.py` + `anomaly_scan.py` + `pace_report.py` + frame counts after every pass.
- Every mix is a saved script (make_mix_vN.py), never inline.

## 1. Music understanding
- 2026-11-21 | Map the music before footage; show the graph | audio_map.py -> sections + vibe points -> storyboard
- 2026-11-21 | Confirm the drop by ear | Present "does it hit at X?"; the felt drop is where the full kit enters, not the first bass swell
- 2026-11-22 | candidate_drop can pick the hats entry | Cross-check with the first big sub/b808 jump in bar_features
- 2026-11-21 | Check every section for vocals (melodic intros are often vocal) | Mid-band onsets + listening + same-song reference; vocal sections cut on words
- 2026-11-21 | Drumless intros break the grid (confident wrong BPM/drop) | Map drum sections separately; ask when grid_confidence < 3 or snare_dominance < 1.4
- 2026-11-21 | Mute gaps: 60 fps dB scan (< -45 dB, >= 5 frames) | Report exact frames; they become black or voice-line slots
- 2026-11-21 | Feel decides the pulse (half-time = BPM/2) | Cut on the felt pulse; downbeat from snare position, not kick counts
- 2026-11-21 | Busy phonk kits have no fixed backbeat | Cut on the 808 pulse grid; shake on the strongest snare per pulse window
- 2026-11-21 | Snare detectors catch hats/claps | Use the 16th grid + bar position; real backbeats repeat each bar
- 2026-11-21 | Phrases are 4 bars; rolls end phrases | Use turnaround_rolls; test 4-bar offsets with novelty
- 2026-11-21 | Listen for flow, not only hits | Mark 808 slides/dives, kick/hat rolls, melody runs/turns, bass dropouts; each gets its own edit
- 2026-11-21 | STFT onsets are ~21-25 ms late | Shift by -0.021 s or use 1 ms envelopes
- 2026-11-21 | librosa/torch can't be installed | Use the bundled numpy/scipy scripts
- 2026-11-22 | Same song, different file = different map | Re-run per file; compare the hook first
- 2026-11-22 | Describe texture and mood, not only timing | music_mood.py: genre, groove pocket, energy arc, signature sounds, vibe sentence; confirm by ear
- 2026-11-22 | Sustain/brightness are measured above 150 Hz (808 fools HPSS) | Built into music_mood.py; thresholds are relative to the track
- 2026-11-22 | onsets.json is per track; onsets.py needs mono 16-bit wav | Regenerate per track (per-band flux, -21 ms); ffmpeg -ac 1 -c:a pcm_s16le
- 2026-12-05 | ONE cue source for every layer: perceptual broadband log-spectral flux at 60 fps, tiered T1/T2/T3 | `cues_master.py` (+ `--tail-from` for soft synth outros); low-band envelopes were 4-9 f late (LUFFY v2 "off-sync": 37% -> 70% on-onset)
- 2026-12-05 | Fit the beat grid to the phrase hits by least squares; name speeds in note values from the beat (80.5 BPM: 1/16 = 11 f, 1/32 = 5.6 f) | Never "every 3 frames" (that was a 1/64 and read too fast)
- 2026-12-05 | Plan effects from what the music DOES, not only where it hits | `music_features.py`: risers, dropouts, sub slams, silences, sustained tails, density per 3 s -> one treatment each; confirm by ear
- 2026-12-05 | Voice-line sources can be clipped mid-word | Print a 10 ms envelope of the last word; > 30 dB fall in < 50 ms while voiced = cut vowel -> extend with grains + decay + room tail before touching timing
- 2026-12-05 | The final section of a track (synth tail) is its own section | Never fade before the last musical idea; one visual element per tail note
- 2026-12-11 | music_mood calibrated against earshot (AST + CLAP) on 14 edit tracks | "busy" 7 -> 4.5 onsets/s (7 never fired); sub-heavy, arousal, sustain, silence, riser confirmed; dark/bright tone, vocals, percussive near chance = weak hints; detail in references/calibration/2026-12-mood
- 2026-12-11 | Key/mode is the weakest music_mood input: 3 of 9 tracks flip major/minor vs librosa, which flips the mood words | Confirm the mood by ear before it drives colour or pacing; never trust the valence alone
- 2026-12-02 | Slow bass-less vocal intros give a low grid confidence (Stan 1.54) | Cut on mid-band onsets in the intro and sub onsets after the bass enters; the bass entry is the drop (TAKOPI)
- 2026-11-24 | Low grid confidence: re-anchor the downbeat on the drop's repeating accents | Downbeat = first full-kit beat; check the accents land on bar lines (SUKUNA: 18.38 + k*1.594)
- 2026-12-11 | Held notes and repeated vocal figures are musical events too | `music_features.py` types `hold` (one pitch >= 0.7 s) and `repeat` (short figure repeated >= 2 s); one visual answer per figure (playbook 15); confirm by ear

## 2. Footage
- 2026-11-21 | Compilations hide fast cuts | segment_clips.py always; every window inside one clip, >= 3 frames margin (window_check)
- 2026-11-21 | Twixtor packs hide dissolves; long clips hide swaps/hard cuts | Scan clips > 3-4 s (2 fps / d30 ±15 frames); run the cut detector on the finished render
- 2026-11-21 | In-clip drawing swaps and smears read as cuts | Continuity: min frame correlation >= 0.5, colour-layout change <= 35
- 2026-11-21 | Requested moments may be in another file | Scan every file at 1-5 fps before saying it doesn't exist
- 2026-11-21 | Clean-voice clips are SFX for silent moments | Detect speech, normalise ~-3 dBFS, place in mute gaps, pre-drop silence, stops, outro tail
- 2026-11-22 | Twixtor pack audio is usually the uploader's music bed | Spectrogram with cut lines before promising original audio (audio-source check, guides/sfx-design.md)
- 2026-11-22 | "4K" packs can be soft upscales | Dedupe by Laplacian variance; keep the sharper/longer copy
- 2026-11-22 | Profile camera language before picking shots | clip_profile.py + eye columns (shot size, angle, emotion, beat) -> vector plan; slot "vector" feeds the bridge direction
- 2026-11-22 | Twixtor packs read 'still' in absolute motion | Pick by motion_rank thirds (calm / groove / drops)
- 2026-11-22 | Fire, smoke, flicker can read as camera shake | Check camera labels against the vectors sheet
- 2026-12-02 | segment_clips misses in-clip drawing swaps and hard cuts between two dark shots | Run the cut detector on the render against the planned cut list; contact sheet every 0.8 s for single-clip files (TAKOPI, SUKUNA)
- 2026-12-02 | Packs can be duplicates or subsets; compilations can end on an editor logo | Dedupe by shot, use the 60 fps master; mark logo clips never-use
- 2026-12-03 | Key scenes can sit in dark segments whose mid-frames look empty | Scan dark/low-motion segments at 3 frames each and ask which story beats the user expects before saying a scene isn't there (TAKOPI v4)
- 2026-12-03 | Death/suicide beats in a tribute edit | Keep them implied (feet, silhouette, the witness), short, inside a musical breath; skip close-ups; mention Instagram may add a sensitive-content screen

## 3. Pacing and story
- 2026-11-21 | Too many cuts overwhelm | ~1-1.3 cuts/s; density changes only at phrase starts; hyper cuts only in fills; 10-15 s vocal hype edits up to ~3 events/s on accents [L:P-01]
- 2026-11-21 | A held-back first drop can read more pro | Offer hard vs calm drop 1 when unclear
- 2026-11-21 | Ending mirrors the music's ending | Start on the last snare before the break; slow, echo, fade
- 2026-11-21 | Don't hide story beats under effects | Skip or move the effect
- 2026-11-22 | Density quotas are not technique quotas | Keep the density, choose techniques that fit this song and these clips
- 2026-11-22 | Flag missing coverage with a workaround | Coverage gaps table in the storyboard; never fill silently
- 2026-11-22 | Breathe after dense stretches | >= 1.6 s hold before the next build [L:P-03]
- 2026-12-05 | The picture's rate must rise with the music's density and never fall in the climax | `pace_report.py` per 3 s window; LUFFY v11 ran 1.0-1.3 cuts/s under the densest hits ("feels slow mid-to-end")
- 2026-12-05 | Raise pace without re-cutting | 2-frame manga impact frames on T2 hits, 8th-note punch, exposure ticks on T3 (drive pass); cuts stay on the grid
- 2026-12-05 | After the final hit: ONE continuous shot, one element per tail note, no cuts | Multiple cuts after the beat ends read as unintentional (LUFFY v3)
- 2026-12-05 | The ending returns to the opening's world | LUFFY: opened on a manga page, closed on one
- 2026-12-03 | "Felt like a slideshow" = ~1 cut/s while the track hits every 0.41 s | Cut on the felt beat (double-time on accents), a transition on every drop cut, ramps on 60 fps shots; measure near-still % per section (TAKOPI v2: drops 25-29% -> 9-18%)
- 2026-12-11 | The best-synced references lock main cuts to ONE grid level (every beat or every 2 beats) and lead the onset by ~1 f | R2/R7: 82-92% of main cuts within 2 f of a hit; faster moves are fills inside the grid

## 4. Effects and transitions
- 2026-11-21 | Effects must be assertive AND on cue | Strong effects tied to a named event only; weak = useless, random = overwhelming
- 2026-11-21 | Showcase transitions need time | >= ~0.4 s on heavy moments; mark fast fill cuts `"fill":true` [L:T-02]
- 2026-11-23 | Showcase warps (twirl, liquid, matte) in slow sections read as a slideshow | Slow sections: hard cuts with camera motion carried through (bridges), or paper-cut swaps [L:T-03]
- 2026-11-22 | No two-shot transition out of black; land drops with hard cut + negative + shockwave + punch | [L:T-05, MO-03, MO-04]
- 2026-11-21 | Kick rolls want rhythmic chaos | kick_roll_look on every kick
- 2026-11-21 | Pro edits switch discrete states on accents | Look flips, outline recolours, bg swaps on accents over constant pulsing
- 2026-11-22 | More reactivity = more change points, not stronger shakes | Auto-split drop slots > 0.85 s at the strongest onset + micro events on onsets (~3.6 changes/s worked)
- 2026-11-21 | Brightness reveals only read on high-key shots | luma_reveal on bright shots; neon lines/light bursts on dark ones
- 2026-11-22 | Radial bursts > 0.4 s hide the shot; cross bursts can run 0.9 s | [L:T-06]
- 2026-11-21 | Test every new technique on real footage first | Stills + a short demo edl (fx_lab.py strips)
- 2026-11-22 | Adarsh wants dense effects | Plan 3-4 paper-cuts, 2-3 character carry-overs, flash events on vocal line starts and every 3rd snare
- 2026-11-22 | Character carry-over = frozen cutout + neon stencil over the next shot, then flies off | edl 'cutouts', 0.45-0.6 s, neon flips on 808 accents
- 2026-11-23 | Paper-cut swap sequence: freeze cutout stays, bg becomes another live clip on the next accent, then the cutout swaps, end on the real shot | 'pc' slots; single-frame masks per freeze; scale close-ups ~0.8
- 2026-11-22 | Paper-cut bgs swap on real 808 hits with a neon flash | papercuts 'swaps' + 'neon'
- 2026-11-22 | Cut-outs over real-clip plates with a treatment per swap (halftone/riso/manga/neg) beat flat panels | 'bgswaps' + bgfx list on low-band onsets
- 2026-11-22 | Outline glows must be bold and pulse with the music | glowfx gain 1.6 + 1.8 x onset envelope; width grows with it
- 2026-11-22 | A title on a pad with no transients still needs rhythm | Swap footage inside the letters on the tempo grid
- 2026-11-22 | render_v5 applied turnaround rolls in calm intros | Filter roll cues to drop sections
- 2026-11-22 | Every transition needs a motivation (sound texture or camera move) | Playbook 7-8; write it in the Why column; none = hard cut
- 2026-11-22 | Effect strength follows the section's mood | effects.md mood scaling; serve vulnerable vocals
- 2026-11-22 | Build missing transitions as tested functions | fx_lab.py + fx-library.md; test on two real frames first
- 2026-11-22 | Mask-dependent transitions fail on busy frames without a mask | Traced mask or a clean silhouette shot
- 2026-11-22 | Datamosh must start on the cut | fx_lab 'at_cut' flag
- 2026-11-22 | 'I won't assist, just render' = skip check-ins | Take defaults, state them, still run stills + lint + cut detector
- 2026-12-05 | Effect hierarchy: T1 = signature move, T2 = support, T3 = texture; signature effects stay rare | LUFFY: 6 shockwaves in 56 s, only on the biggest sub slams + the two releases
- 2026-12-05 | Riser -> BUILD (speed lines creep, slow push, radial colour stretch, edges close, exposure lift), release on the hit; vacuum dip -> INHALE (ink drain, darken, inward blur); sub slam -> SHOCKWAVE ring | accent pass (case study 2026-12-luffy-love-me)
- 2026-12-05 | Fast frame roulette: swaps on the chop's measured onsets (swung chops sit 4-5 f off a grid), gaps > 9 f split evenly, 1/32 mid-swap only after T1/T2, no swaps after a cut-off (last clip plays into the fade), new bgs slide in alternating sides with blur | intro_manga roulette scheduler
- 2026-12-05 | A foreground character over a fast roulette competes with it | Adarsh rejected 3 cutout versions; default = plain roulette
- 2026-12-05 | Brightness pops only on real hits; beats keep the motion pulse only | Beat-only exposure pops read as random flicker
- 2026-12-05 | "Alive" = the camera moves with the groove | Life pass: handheld float, per-shot push/pan alternating per cut, beat bounce (8ths in loud sections), T1/T2 shake + roll, motion blur on zoom/push bridges; scaled by section gain
- 2026-12-05 | Vertical whips/pushes and zoom-outs reveal mirrored borders | Zoom landing from > 1x or punch-in [L:MO-05]; check the 3 frames after each cut
- 2026-12-03 | "Reactive" for Adarsh = masked bg swaps exactly on beats + outlines pulsing with the bass + events tiered by beat strength | Measured strength: flash > 3.9, palette flip 3.3-3.9, ghost trail > 3.0; envelopes drive continuous effects (bass in drops, vocal mid-band in soft parts) (TAKOPI v3)
- 2026-11-24 | A radial burst on an extra landing hides the face even at 0.35 s when stacked with negative + flare + echo | Extra landings: negative + punch only; bursts on main drops (SUKUNA)
- 2026-11-24 | render_edit applied kick-roll strobes in calm intros | Fixed in 1.9.0: rolls only where section gain >= 0.9
- 2026-12-11 | Every strong reference carries ONE signature device repeated on a clear clock | Pick one in the theme bible (playbook 15, fx-library 6b: flash_in, window_reveal, defocus_whip, silhouette_flash, inset_box, high_key, dither, color_box, screen_frame, font roulette)
- 2026-12-11 | Fast flicker (roulettes, colour flips) longer than ~2 s strobes on phones | <= ~2 s per stretch; anomaly_scan strobe / flash-risk windows [L:F-01]

## 5. Colour and texture
- 2026-11-21 | Each section gets its own colour world | Slot `chapter`, switched at phrase starts
- 2026-11-21 | Clean pro look = bloom, little grain, no dust | `texture: {"grain":0.5,"dust":false,"bloom":0.35}` unless the brief is gritty (era preset) [L:C-02]
- 2026-11-21 | red_black crushes dark night shots | Lift exposure / contrast grade; still-check dark shots
- 2026-11-22 | No black bars anywhere | Crop-fill letterboxed sources; no closing letterbox [L:C-01]
- 2026-12-05 | Consistency = a written theme bible, not more effects | Max 4 colours from the character's world, one texture, one print style, one phrase-hit motif, one type style, one signature (guides/creative-analysis.md)
- 2026-12-05 | Colour can be earned: print (ink/halftone) before a hit, full colour on it | Turns the palette into a sync device
- 2026-12-05 | Music-reactive finishing grade: S-curve contrast 0.20 + 0.14 x sub, vibrance 1.20, warm halation 0.16, chapter lean | A timid grade (0.10 / 1.12) was invisible; compare before/after side by side
- 2026-12-05 | Off-theme source colour (blue/cyan skies, lilac shadows, magenta lightning) breaks the theme | Hue-targeted pulls: blues sat -50% / value -30% to ink-navy, lilac -> rose, pure ink for wide shots with stray colour fringes
- 2026-12-03 | One grade on every frame read as "way too red" | Colour chapters with a share check before rendering (~40-50% signature colour), 1-frame palette flips on strong beats (TAKOPI v2)
- 2026-12-03 | Graded-only edits read pale and plain | Keep ~25-30% of shots near original colour (S-curve, +sat, teal/warm split, halation) with a story arc: memories in colour, present in the theme grade (TAKOPI v3)
- 2026-12-03 | Dark sources vanish under a gradient map | Per-shot gamma until median luma ~62 (gamma 0.55-1.1) before grading

## 6. Text and branding
- 2026-11-21 | Text only where asked; default once (title + handle) | Ask where and how often; every text item needs a purpose (copy plan) [L:X-01]
- 2026-11-21 | Heavy, sharp, extended font; rounded was rejected | presets/fonts.json roles (display_sharp default); serif only by persona
- 2026-11-21 | Readable before it leaves | Fully formed >= 1 s before a transition; width <= 85% [L:X-03]
- 2026-11-21 | Solid fill + outline + shadow on busy frames; difference blend only for short impact words | text_place.py gives the colour from the luma under the box
- 2026-11-22 | Difference words go muddy on fire; white vanishes on bright windows | White + RGB split on fire, dark plum on high-key; still-check every word
- 2026-11-22 | No random floating words | Voice cards (waveform, no name tag), voice-line translations, title, handle
- 2026-11-22 | Voice line placed by syllable onsets (300-3000 Hz envelope) | syll.py; first syllable on a downbeat; say the language/words are assumed
- 2026-11-22 | Translation on a voice line: name letter by letter, then verbs slam on their syllables; holds through the riser, explodes on the drop | text items with t_on per syllable
- 2026-11-22 | Behind-mask text hides the middle of centred translations | Behind-mask only for titles still readable when covered; translations in front with outline + glow
- 2026-11-22 | Voice waveform on black centred with glow + RGB ghosts; over footage low and blended | voicecards pos/blend
- 2026-12-05 | The creator tag must be on screen while people still watch | Stamp it during the outro (strongest tail note), keep it to the end (~5 s); tag-only after the music fades [L:B-01]
- 2026-12-05 | Audio-synced type without rebuilding the type engine | Draw words onto a copy, take the difference as the text layer, transform it per frame (beat pulse 1.8%, onset jolt 2.2% + roll, 6 px red/gold edge split, voice-envelope lift)
- 2026-12-05 | Sticker cutouts (paper border + drop shadow, off to the side) read as cheap | Composite in-frame: centred behind the title, colour edge light + outer glow (only when a cutout is wanted at all)
- 2026-11-25 | Translations showed a word the audio never says (taken from the source subtitles; second time) | Match each subtitle word to a syllable group in the voice envelope; a word with no syllables is dropped and flagged (SUKUNA v2)
- 2026-11-25 | A flat serif title has no depth | 3D title: extruded layers, gradient face + gold stroke, music-pulsed glow, drifting echo outline, light sweep on a downbeat, drawn between a treated bg and the masked character (SUKUNA title3d_layer)
- 2026-12-03 | Whole-word stamps lack emphasis | Per-letter slams on the syllable with extrusion, chroma ghosts, voice-envelope glow, ring on key words; render each word on a local layer (TAKOPI tktext3); distress noise cell = font px / 5
- 2026-11-24 | fx.text_mask crashed on spaces and the glyph cache ignored the font | Fixed in 1.9.0; punctuation still scales to cap height, so keep one text entry per word
- 2026-12-11 | Font roulette works only on ONE held or repeated word | lyrics/stack `"fonts":[...]`, `"font_every":2`, same size and position; never song lyrics [L:F-01]

## 7. Masks
- 2026-11-21 | Traced polygon -> grabCut -> flow propagation; slow shots only | Image and mask from the same frame; zoom on leaks
- 2026-11-21 | Eyes don't need masks | hue_blobs (edl eyes.auto)
- 2026-11-22 | Exclusion keys beat hand boxes | GC_BGD from sky (B>R+25,V>140), foliage (G>R+12), coloured light (S>165 warm); fill small holes; never box over hair
- 2026-11-22 | Luma keys fail on lit edges; grabCut + fire hue/value subtraction works | Largest component; drop shots that leak
- 2026-11-22 | Moving masks: exclude bg touching hair, track every frame with a band limit | propagate_tight (±6 px); 3x zoom check before propagating
- 2026-11-22 | Colour-exclusion keys work first try on saturated bgs | Keep props (blades) inside the polygon or pick windows where they stay inside
- 2026-11-23 | Parallax / bg treatments need a clean plate | Inpaint the dilated mask (TELEA, quarter res); parallax <= 3%; off when the mask loses a prop
- 2026-11-23 | Luma key over black leaks on dark line art | luma_solid(): blurred luma > 5, close ~21 px, largest blob, fill holes; hole-fill every mask before compositing
- 2026-11-23 | A clean plate makes every mask hole visible | Audit masks for holes (fill_holes) before adding plates or bg swaps
- 2026-12-05 | grabCut from a box fails on graded anime frames (swallows sky/fire) | Per-shot colour keys (hue/sat/value + region limits) on clean frames; QA on green at 4 frames per shot
- 2026-12-05 | Never mask through a hit flash | Start the cutout when the flash clears (hit + 8 f): flash -> cutout over printed bg -> blend back
- 2026-12-05 | Manga panel cutout without AI | White bg = large or edge-touching white components (eyes/teeth are small enclosed whites) + traced outline to drop speed lines; full-body frames scale cleanly, cropped panels show flat edges when scaled down
- 2026-12-05 | Skip shots that can't be masked cleanly | Close-ups, motion-blurred and tiny figures; a broken mask costs more than a missing effect
- 2026-12-02 | Backlit silhouettes: a traced torso polygon gave a stick neck | Seeded grabCut: fg gray<70 (sure)/<120 (probable), bg sky hue (B>R+18, V>110) + bright haze > 60 px from dark; half res, largest blob + hole fill, temporal 0.65/0.35; plain blue sky uses a sky-exclusion key (B>R+28, S>60, V>70) instead (TAKOPI make_masks)
- 2026-11-25 | A "very dark = background" key cut blood, tattoos and hair out of the body | Colour keys only (sky, foliage); re-open enclosed sky holes after hole-fill; convex hull below the chin for edge notches; skip shots whose shaded skin shares the sky's hue (SUKUNA masks.py)
- 2026-11-25 | A red overlay hides mask holes | QA every mask on a flat green plate + contour at full res; label WIP mask stills "pre-QA"

## 8. Reference edits
- 2026-11-21 | Same-song reference: cross-correlate audio first; correct the A/V offset | reference_analyze.py av_offset_s
- 2026-11-21 | Vocal edits sync to the voice | Cut and place text on words; drums for shakes
- 2026-11-21 | Numbers find WHEN, eyes find WHAT | Labelled frame sheets of the focus window
- 2026-11-21 | Turn what you learn into tools | Build, test, add to techniques.md + playbook.md
- 2026-11-24 | Measure a reference's motion, not just its cuts | `motion.py check ref.mp4`: speed around cuts and wind-up ratio show how it moves
- 2026-12-11 | The reference audit needs cut-vs-hit numbers, colour, camera and a picture of the sound | `reference_analyze.py` (v1.9.0): cut_sync (main cuts on-hit % +-2 f, median lead), colour, camera, sheet_overview (0.4 s), `--focus a-b` (every frame), av_plot.png (spectrogram + cuts + hits + brightness)
- 2026-12-11 | You can't hear a reference; the spectrogram shows voice (harmonic stripes), drops, breaths and silences | Read av_plot.png before naming sync; say what wasn't confirmed by ear
- 2026-12-11 | The replicable lesson is each reel's signature device and its repeat clock, not its shot list | Write it as a playbook 15 row; build missing devices in fx_lab and test on real frames
- 2026-12-11 | anomaly_scan, pace_report, sync_audit and motion check assumed 60 fps | Fixed in 1.9.0 (real fps); numbers from 25/30 fps files before 1.9.0 were wrong; trust av_offset_s only when its r is clearly above r at zero

## 9. Render, QA and delivery
- 2026-11-21 | Generic renderer + preview modes | render_edit.py --test stills, --preview, then full render; extend per job, copy improvements back
- 2026-11-21 | Never cache whole slots at 1080p; store plates as uint8 | Stream frames; 2 parallel --range parts fit in 8 GB
- 2026-11-21 | Storyboard before building, intro preview before the full render | Workflow check-ins
- 2026-11-21 | Delivery transfer | 6 Mbps encode -> SendUserFile -> device_commit_files
- 2026-11-21 | Check a black frame's context before calling it a bug | Print the luma run around it
- 2026-11-21 | Code pitfalls | remap maps float32; addWeighted Python floats; cast numpy floats before JSON
- 2026-11-21 | Remove obsolete cues when restructuring | Re-audit cue lists after moving shots
- 2026-11-21 | Unconfirmed terms "tricksters", "speed drafts" | Stepped jitter/flicker and quick ramp drafts; confirm with the user
- 2026-11-22 | Wide sources must not be stretched | sources as {file, vf} crop-to-fill
- 2026-11-22 | Never split one ffmpeg input twice | Open the same file as two inputs
- 2026-11-22 | Render speed | ~1.9 fps per process at full FX; ~25 s wall time per edit second with moving masks + bgswaps
- 2026-11-22 | Plugin manifest description max 500 characters | Check len() before packaging
- 2026-11-22 | One kit, many entry points | Thin sub-skills + agents pointing at one set of references and scripts
- 2026-11-24 | Lint before every render | edl_lint.py: fix ERRORs, justify WARNs in the storyboard
- 2026-12-05 | Delivery gate | sync_audit (>= 65% on-onset, lag 0/+1) + anomaly_scan (off-cue jumps, freezes, stray flashes, black, mirrored edges) + pace_report (SLOW climax windows fixed or justified) + frame count after every pass; findings are flags to review, not hard blocks
- 2026-12-05 | Iterate surgically | Re-render only the changed window (render_edit --range starts 1 f early -> splice from start-1; verify on 6 pre-cut frames) or only the intro (passes are identity before the body); full chain only at the end
- 2026-12-05 | Each yuv420 encode generation darkens slightly | Splice on black frames; long term: one single-pass renderer
- 2026-12-05 | 8 GB box: one heavy job at a time, chained with && in one nohup sh -c + a done-file; write full paths (shell variables don't survive calls) | Parallel tests OOM-killed renders
- 2026-12-05 | Parallel sessions overwrite shared status docs | Read the latest project doc before writing; merge, never overwrite
- 2026-12-11 | Levels were never measured before delivery | `audio_measure.py --check deliver` (LUFS ~-14, true peak <= -1 dBTP, clipping, faded end); first runs: an @admeliodas narrated mix -11.5 LUFS / -0.4 dBTP, an Akira reel -0.1 dBTP: both flagged
- 2026-12-11 | `python3 -I` hides user-installed numpy on the Windows PC | On the PC run scripts without -I (the sandbox has numpy system-wide)
- 2026-12-02 | Full-res GaussianBlur bloom cost ~1.2 s/frame | Bloom/halo/rim blurs at 1/4-1/2 res and upscale: 2.4 -> 0.3 s/frame (TAKOPI)
- 2026-11-24 | device_commit_files caps a stagedPath at 25 MB | SendUserFile first, then commit with its fileUuid
- 2026-11-25 | A two-shot transition out of a bg-swapped slot shows the original background | Leave bg-swap slots with a hard cut + camera bridge
- 2026-12-03 | --test stills shared echo history (false ghosts) | Fixed in 1.9.0
- 2026-12-11 | "break" before the end draws closing letterbox bars (no-bars rule) | `"break_bars": false` or break past the end [L:C-03]
- 2026-12-11 | The .plugin zip was refused for "invalid characters" (calibration folders named after song files: spaces, brackets, #, accents); the 22 MB 1.8.0 package likely failed for this too | Package paths ASCII letters/digits/-/_/. only: slug folder names when packaging (calibrate_mood now writes safe names), build with zip -D, check every entry before shipping

## 10. User preferences (Adarsh; also in presets/user_adarsh.json)
- Follow-up questions when needed (max 4, each with a default); storyboard before builds; 1080p60 16:9; cinematic openings; dense, highly reactive on-cue effects; transitions and effects must move; branding once; honest limits; one consolidated plugin.
- 2026-12-05 (LUFFY): plain frame roulettes (no foreground cutout); tag visible during the outro, tag-only as the music fades; theme consistency over effect count; no sticker-style cutouts; mid-to-end must keep pace with the music; asks for honest reasons when a recommendation is overridden.

## 11. Motion and graphs
- 2026-11-22 | "Everything must move" on slow packs | A camera on every slot: drift + keyframed moves; 2.5D parallax <= 3% on masked shots
- 2026-11-22 | Spring/overshoot curves feel edited, plain decays feel pasted | Named curves (presets/curves.json); never linear
- 2026-11-22 | Blur follows speed | Shakes: > 7 px/frame, 0.8 x v, <= 32 px; inside a bridge 0.35 x v up to 110 px (motion.py)
- 2026-11-24 | Flat = no wind-up into the cut, camera reset at every cut, one symmetric curve, frozen incoming frames, blur-only whips | motion v2: one speed spike per cut (suction -> peak on the cut -> snap-and-glide), velocity-matched; transitions centred with live pre-roll; seam_bridge ease
- 2026-11-24 | Transitions that start ON the cut delay the incoming shot ~5 frames | Keep two-shot transitions centred on the cut (v2 pre-roll); landings use a punch bridge [L:MO-04]
- 2026-11-24 | Big pushes expose mirrored doubles | Auto zoom headroom while displaced (motion.py); push amp 0.10-0.15 of width
- 2026-11-24 | Velocity ramps only on >= 48 fps sources | motion.ramp fits the curve to the source length; 24/30 fps clips get the camera graph instead [L:MO-02]
- 2026-11-24 | Measure flatness | `motion.py check`: stillness ratio, speed around cuts, wind-up ratio, peak offset; YUTA v3 baseline: ~3-4 px/frame before cuts, no wind-up

## 12. Audio layers
- 2026-11-21 | SFX support the music, never mask the drop or vocals | Few well-placed SFX; duck 0.25; check the mixed waveform
- 2026-11-24 | Check every audio source before planning (dialogue / original SFX / music bed / silence) | Spectrogram + cut lines; then the placement map (guides/sfx-design.md)
- 2026-12-05 | Voice clarity over a busy bed = duck ~11 dB (never mute) + 2-4.5 kHz cut in the music + voice +2 dB (voice ~8 dB on top) | LUFFY "King of Pirates" line
- 2026-12-05 | Impact comeback | 7-frame vacuum dip (-16 dB) before the hit, then full level + 3 dB bump decaying over 0.5 s; mirror it in the picture (inhale -> shockwave)
- 2026-12-11 | Measure SFX, don't guess | `audio_measure.py --synth-sfx`: built-in impact stops at ~-29 dB (no full 30 dB decay inside 0.6 s) and shows 2 cheap-synth signs (no noise floor, tonal tails); whoosh/riser/glitch show none by signal (earshot realness may still call them synthesized). Peaks over 0 dBFS are pre-gain (x0.35 in mix_sfx)
- 2026-12-11 | Pro impacts swell in before the hit (peak 0.05-0.6 s after the file start), so start-aligned placement lands them late | Place bank sounds by their PEAK on the cue (mix_sfx bank mode); measured within +-5 ms on 9 test cues (gated riser -37 ms, still ends on the cue)
- 2026-12-05 | A softer music start after a voice intro | Longer file of the same track aligned by cross-correlation, curved fade-in that starts audible (~40%), the hit tight against the last word
- 2026-12-03 | "Dialogue cut off" with the voice already over the music | >= 0.8 s before the first word, no reverb on dialogue, HP 90 Hz + light compression, adeclip, duck -10..-13 dB + 1.2-4.5 kHz dip; target >= 20 dB voice over music in the speech band; peak-normalise short clips in numpy (loudnorm is unpredictable) (TAKOPI v2)
- 2026-12-03 | Block ducks leave the music loud in pauses and soft under words | Sidechain from the voice envelope (15 ms attack, 300 ms release) + presence dip scaled by it; sub thumps < 120 Hz on key-word slams (TAKOPI v3)
- 2026-12-03 | One long voice line up front hooks less | Split it at its pauses; land each part's first syllable on a musical swell (TAKOPI v4)

## 13. Direction and theme (new in 1.5.0)
- 2026-12-05 | Direct in this order: listen like a score -> one-line story -> theme bible + character row -> cast shots by meaning -> one visual answer per musical event (tiered) -> 3 s previews for risky choices -> build -> gate -> learn | guides/creative-analysis.md
- 2026-12-05 | The character sets meaning and look; the music sets timing | Arc from the character's own lines, persona row (expressive vs stoic sets density/colour/flash count), 3 signature visuals kept in colour through every print, hero shot per tier
- 2026-12-05 | Theme from the character's origin, extending what the user already approved | LUFFY: approved manga intro -> INK TO LEGEND (cream/ink/red/gold, panel slams, closing page, hanko seal)

## 14. Iteration and feedback (new in 1.5.0)
- 2026-12-05 | After each correction ask "what rule produced this?" and fix the rule (renderer, lint, checklist), not just the symptom | Mirrored whips shipped 8 versions because only symptoms were patched
- 2026-12-05 | When overriding the user's pick, show the measurement that justifies it | e.g. "9/24 onsets sit 4-5 f off the grid"
- 2026-12-05 | Ask with numbers when a request is ambiguous | "Luffy ends 2.43, hit 2.50; the fade starts 1.33 - which do you mean?"
- 2026-12-05 | A reference frame from our own edit is the spec | Copy its treatment exactly (edge light, glow, placement) instead of inventing a new one

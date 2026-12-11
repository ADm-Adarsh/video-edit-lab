# Learnings archive (full wording, frozen 2026-11-24)

Not read by default. The live, condensed log is `learnings.md`; every rule here is kept there in short form or enforced by `scripts/edl_lint.py` (rule IDs). Read this only to see the full 'why' behind a lesson.

# (original) Learnings

One log for the whole skill. Format: `- YYYY-MM-DD | lesson | why | how to apply`. Keep entries project-independent (project details go in `case-studies/`). Add new lines under the right topic; when a lesson changes a core rule, also update SKILL.md (propose the skill update). Consolidated 2026-11-21 from all earlier logs (duplicates removed).

## 1. Music understanding
- 2026-11-21 | Map the music before touching footage | Edits built on a beat list felt random and overwhelming | Run audio_map.py, find sections and vibe points, show the graph, then storyboard
- 2026-11-21 | Confirm the drop by ear | A bass swell (lift bar) was mistaken for the drop; the felt drop was where hats and snare entered | Present a candidate and ask "does it hit at X?" before building
- 2026-11-21 | Check every section for vocals, even "melodic" intros | Reze v1 treated a vocal intro as melody only; a reference edit cut on its words | Mid-band onsets + listening + any same-song reference; vocal sections are cut on word accents
- 2026-11-21 | Drumless intros break the full-track grid | Grid confidence 2.09; drop guessed at 41.2 s (real 25.8 s); intro also gave a confident wrong 140 BPM | Map drum sections separately; place landings from 1 ms low-band jumps and a 60 fps dB scan; ask when grid_confidence < 3 or snare_dominance < 1.4
- 2026-11-21 | Find mute gaps with a 60 fps dB scan (< -45 dB, >= 5 frames) | The user wanted black frames exactly on silent gaps | Report them with exact frames; they become black or voice-line slots
- 2026-11-21 | Feel decides the pulse | In half-time trap the felt pulse is BPM/2; cutting every beat doubles the felt speed | Check which beat carries the snare; cut on the felt pulse
- 2026-11-21 | Downbeat from the snare position, not kick counts | Kick and 808 share the low band; kick-count downbeats were a beat off | audio_map.py uses snare attack strength per beat position (+ snare_dominance)
- 2026-11-21 | Busy phonk kits have no fixed backbeat | 16-step folds were flat in both drops | Cut on the 808 pulse grid; shake on the strongest snare hit inside each pulse window
- 2026-11-21 | Snare detectors catch hats and claps | 66 "snares" vs about 16 real backbeats in 27 s | Use the 16th grid and bar position; real backbeats repeat on the same beat each bar
- 2026-11-21 | Phrases are 4 bars; rolls are fills ending a phrase | A roll treated as a phrase start misplaced every change | Test the 4-bar offsets with novelty; real turnaround rolls start on the last beat of a bar (use turnaround_rolls)
- 2026-11-21 | Listen for flow, not only hits | Beat-only edits felt flat | Mark 808 slides/dives, kick rolls, hat rolls, melody runs/turns, bass dropouts; give each its own edit
- 2026-11-21 | STFT onsets are about 21-25 ms late | Effects lagged hits | Shift STFT event times by -0.021 s or use 1 ms envelopes
- 2026-11-21 | librosa/torch can't be installed | pip is blocked | Use the numpy/scipy methods in the bundled scripts
- 2026-11-22 | Same song, different file = different map | v2's music file shared the hook gaps but every later section moved 4-6 s | Never reuse a map for a new file; re-run and compare the hook first
- 2026-11-22 | audio_map candidate_drop can pick the hats entry, not the drop | Toji: candidate 3.15 s, real 808 drop 12.56 s (grid confidence 5.0, so not flagged) | Always cross-check candidate_drop against the first big sub/b808 jump in bar_features before presenting it
- 2026-11-22 | Describe the track's texture and mood, not only its timing | Technique choice was cue-only, so phonk and pop tracks got the same treatment | Run music_mood.py; write genre, groove pocket, energy arc, signature sounds and a vibe sentence; confirm labels by ear
- 2026-11-22 | Measure sustain above 150 Hz | With the 808 included, HPSS called every section 'sustained' (Toji, Reze tests) | music_mood.py uses 150 Hz-8 kHz for sustain and a magnitude centroid above 150 Hz for brightness; texture thresholds are relative to the track
- 2026-11-22 | onsets.py fails on stereo wav (STFT on 2-D input) | 'noverlap must be less than nperseg' | Feed a mono 16-bit wav (ffmpeg -ac 1 -c:a pcm_s16le)

## 2. Footage
- 2026-11-21 | Compilations hide many fast cuts | Coarse detection found half the clips; windows crossed cuts | Always run segment_clips.py; every window inside one clip with >= 3 frames margin
- 2026-11-21 | segment_clips misses dissolves/fades in Twixtor packs | 5 missed cuts inside long clips | Scan clips longer than 4 s at 2 fps; check the lowest-continuity frames; add the splits to the window check
- 2026-11-21 | In-clip drawing swaps and smears read as cuts | Windows that passed the cut check still jumped | Continuity: min frame correlation >= 0.5, colour-layout change <= 35 inside a window
- 2026-11-21 | Requested moments may be in another file | "The melt clip" was in the high-fps file | Scan every file at 1-5 fps before saying a moment doesn't exist
- 2026-11-21 | Clean-voice clip files are SFX for silent moments | The user asked for dialogue in mutes and transitions | Detect speech segments, normalise to about -3 dBFS peak, place them in mute gaps, the pre-drop silence, stops and the outro tail
- 2026-11-21 | Verify the final render with the cut detector | Catches what planning missed | Every abrupt change must be a planned cut, swap, flash or shutter
- 2026-11-22 | Twixtor pack audio is usually the uploader's music bed, not original sound | Reze v2: 2 of 3 packs had a steady drum bed unrelated to cuts, 1 was silent | Check a spectrogram with cut lines before promising original-audio SFX; use clean-voice files instead
- 2026-11-22 | "4k" Twixtor packs can be soft upscales | Free 4K pack had Laplacian sharpness 6-20 vs 90-570 for the same shots elsewhere | When deduping, keep the sharper/longer copy by Laplacian variance
- 2026-11-22 | segment_clips can drop real hard cuts as flashes, and long clips hide swaps | 3 missed hard cuts in pack C; a hidden swap inside A28 jumped at 29.20 in the render | Scan d30 (frames ±15) over every clip > 3 s and run the cut detector on the finished render; fix by moving the window
- 2026-11-22 | Profile camera language before picking shots | Shots were chosen by story and energy only; direction, camera move and shot size were never planned | clip_profile.py per file + eye columns (shot size, angle, emotion, beat) -> vector plan and shot-size alternation
- 2026-11-22 | Twixtor packs read still/slow in absolute motion | Toji pack: 51 of 85 clips 'still'; speed classes alone don't separate them | Pick per section by motion_rank (bottom third calm, middle groove, top third drops/rolls)
- 2026-11-22 | Fire, smoke and flicker can read as camera shake | Reze #6 (explosion) came out 'handheld/shaky' | Check clip_profile camera labels against the vectors sheet before trusting them

## 3. Pacing and story
- 2026-11-21 | Too many cuts overwhelm | 67 cuts in 27 s on every sound | About 1-1.3 cuts/s; density changes only at phrase starts; hyper cuts only in fills
- 2026-11-21 | Short vocal hype edits can run ~3 events/s | 35 clean state changes in 11 s read as energetic | Allowed for 10-15 s vocal edits if every event sits on an accent; keep the default for longer tracks
- 2026-11-21 | A held-back first drop can read as more pro | The reference kept drop 1 calm (blue, slow) and spent energy on the phrase hit and drop 2 | Offer the user hard vs calm for drop 1 when it isn't obvious
- 2026-11-21 | The ending should mirror the music's ending | The user wanted the closing clip to match the resolution | Start it on the last snare before the break; slow, echo, close the letterbox, fade
- 2026-11-21 | Don't hide story beats under effects | A cutout would have covered the ending clip's first frames | Skip or move the effect
- 2026-11-22 | Do the creative read before any recipe | Audit: Toji v1 reused the Reze renderer and much of its signature set (bgswaps, papercut, cutouts, kaleidoscope) because nothing forced a fresh read | guides/creative-analysis.md: Director's Vision, Why column per slot, fresh-recipe check, at least one new hero moment per edit
- 2026-11-22 | Density quotas are not technique quotas | 'Paper-cuts in 3-4 places' was being applied as a recipe | Keep the density; choose the techniques that fit this song's texture and these clips
- 2026-11-22 | Flag missing coverage with a workaround | Gaps were filled silently with whatever clip was free | Coverage gaps table in the storyboard (punch-in within headroom, mirror, reverse, freeze, flash, chapter card)

## 4. Effects and transitions
- 2026-11-21 | Effects must be assertive AND on cue | Subtle versions felt useless; random strong ones felt overwhelming | Strong effects tied to a named musical event only
- 2026-11-21 | Showcase transitions need time | A paper-cut on a short kick roll went unnoticed | Put them on heavier moments (808 dives, >= ~0.4 s)
- 2026-11-21 | Kick rolls want rhythmic chaos | Shutters, shakes, colour flips and negatives per kick matched | Use kick_roll_look on every kick
- 2026-11-21 | Spring curves feel edited, plain decays feel pasted | The user asked for "curves" | spring() for zooms and shakes; slight motion blur along camera moves
- 2026-11-21 | Pro edits switch discrete states on accents | Brightness didn't follow loudness in references | Prefer look flips, outline recolours and background swaps on accents over constant pulsing
- 2026-11-21 | Brightness reveals only read on high-key shots | A reveal on a dark night shot stayed black | luma_reveal on bright shots; neon lines or light bursts on dark ones
- 2026-11-21 | Test every new technique on real footage before using it in an edit | Hand-placed eye points missed; the glow-only fade lost the glow; silhouettes went grey on sky shots | Stills + a short demo edl; auto eye finding (hue_blobs), Otsu silhouette key with letterbox excluded
- 2026-11-22 | Adarsh wants dense effects: paper-cuts in 3-4 places, character carry-over cuts in 2-3 | v2 felt thin ('echo + shakes only') | Plan per edit: 3-4 papercuts (hats-out/dives/calm accents), 2-3 cutouts on landings, flash events (neg/edges/gradient map/luma key/glitch/RGB) on vocal line starts and every 3rd snare
- 2026-11-22 | Character carry-over transition = frozen cutout + neon stencil stays over the next shot, then flies off | Built as edl 'cutouts' in render_v3 | Use on landings; 0.45-0.6 s; neon colour flips on 808 accents
- 2026-11-22 | Paper-cut backgrounds should swap on real 808 hits, with a neon outline flash per swap | Even swaps missed the hits | papercuts 'swaps' + 'neon' keys
- 2026-11-22 | Luma-key masks fail on silhouettes with lit edges; grabCut + hue/value subtraction of fire works | A29 tests | Trace polygon -> refine_mask -> remove saturated warm pixels -> largest component; drop shots that leak (C12)
- 2026-11-22 | Masks can follow slow live shots | propagate_masks every 2nd frame from one traced key (C31, C30) or luma key for silhouettes (A64) held clean | Use 'mmask' + 'mfx' (char/bg treatments, glow, timed events) on slow shots; fast action keeps whole-frame effects
- 2026-11-22 | Cut-outs over real-clip plates with a treatment per swap (halftone/riso/manga/neg) read richer than flat paper panels | Adarsh asked for real clips behind cutouts | 'bgswaps' with plates + bgfx list, swaps on low-band onsets, comet/ripple/orbit glow
- 2026-11-22 | More reactivity = more change points, not stronger shakes | v3 felt under-reactive at ~1.9 changes/s | Auto-split drop slots >0.85 s at the strongest onset (rotating transitions) + micro events (expo/rgb/stutter/slice/art-style) on onsets; v4 ~3.6 changes/s
- 2026-11-22 | A title on a pad with no transients still needs rhythm | 3.6-5.4 had almost no onsets | Swap footage inside the letters on the tempo grid (8ths while letters lock, 16ths after)
- 2026-11-22 | Moving-mask key must exclude background that touches the hair; track every frame with a band limit | v4 C30 mask grabbed a shelf behind the bun, giving a staircase glow at ~9 s | Zoom-check the key edge at 3x before propagating; use propagate_tight (frame-by-frame, grabCut limited to +-6 px of the warped mask)
- 2026-11-22 | Outline glows must be bold and pulse with the music | Adarsh: glow not prominent/reactive enough | glowfx gain 1.6 + 1.8 x onset envelope; width/spread/jitter grow with the envelope
- 2026-11-22 | Voice waveform cards: no name tag; on black put the waveform centred with glow + RGB ghosts; over footage keep it low and blend it (difference / invert / negative-key) | Adarsh preference | voicecards pos=center / blend=difference|invert|key, y to dodge the handle
- 2026-11-22 | Radial bursts > ~0.4 s on a landing hide the shot | Toji test still 22.2 s was all rays | Radial 0.3-0.4 s; cross bursts can run 0.9 s on bright clashes
- 2026-11-22 | render_v5 applies the map's turnaround rolls everywhere, including calm intros | Intro kick flutter would have fired shutters/negatives | Always pass cues.rolls filtered to drop sections
- 2026-11-22 | 'I won't assist, just render' = skip check-ins | Adarsh asked for a full autonomous render | Take the defaults, state them, still run stills + cut-detector QA before delivery
- 2026-11-22 | Every transition needs a motivation: a sound texture or a camera move | Transitions were picked by cue type only | Playbook sections 7-8; write the motivation in the Why column; no motivation = hard cut
- 2026-11-22 | Effect strength follows the section's mood | The same assertive stack suits menace, not intimacy | effects.md mood scaling multiplies the section gain; serve the song on vulnerable vocals
- 2026-11-22 | Study a transition list by job, then build what is missing as tested functions | 44-item list: ~10 already built, ~30 missing; all but true 3D/AI depth were buildable in numpy/OpenCV | fx_lab.py (23 transitions + 20 looks) + fx-library.md; test with fx_lab.py on two real frames before using
- 2026-11-22 | Mask-dependent transitions fail on busy frames without a mask | silhouette_fill/ghost_trail luma keys grabbed chains and background on a Toji action frame | Use a traced mask (or a clean silhouette shot); ghost_trail without a mask falls back to untinted whole-frame ghosts
- 2026-11-22 | Motion-tile slide blur must follow speed, not stay on | First pass blurred both shots through the whole move | Blur length = 0.25 x per-frame travel, capped at 3.5% of width
- 2026-11-22 | "Everything must move" on slow Twixtor packs = a virtual camera on every slot (keyframed zoom/rot/pan + a slow sin drift) plus 2.5D parallax on masked shots (character layer scaled/moved ~1.3x the background) | Adarsh asked that transitions and effects never feel still; the packs measured mostly 'still' | yuta_render.py cam_of() + parallax compositing; check stills for edge reflection when zoom < 1.04
- 2026-11-22 | Camera-shake motion blur must be capped | Velocity x1.6 up to 60 px turned drop shots to mush in stills | Blur only above 7 px/frame velocity, length 0.8 x velocity, max 32 px at 1080p
- 2026-11-22 | A crash-zoom transition on the drop frame delays the hit when the outgoing slot is black | The first 5 frames of the drop showed black | Land drops with a hard cut + negative + shockwave + camera zoom-out; keep two-shot transitions for cuts between pictures
- 2026-11-23 | Showcase warps (twirl, liquid morph, ink matte wipe) on slow intro accents read as slideshow transitions | Adarsh: first transitions "very slow and basic, as if done in a presentation"; those tools only suit fast sections | Slow sections: hard cuts on melody accents with camera motion carried through (flash-in with a fast zoom settle, short motion-blurred slide push), or paper-cut swaps; keep twirl/liquid/matte for fills and fast changes
- 2026-11-23 | Paper-cut swap sequence = live shot -> next accent: freeze cutout of that character (paper border, drop shadow, glow) stays while the background becomes another live clip -> next accent: the cutout swaps (old one flies off) -> end: cut to the real shot of the last cutout | Adarsh asked where the "mask the character, swap the background on the next beat, then swap the masking" moves were | yuta_render.py 'pc' slots with steps [{t, bg:{src,t0,look|treat}, fg:freeze}]; single-frame masks per freeze (poly + grabCut + colour exclusion); scale close-up freezes to ~0.8 so the new background shows

## 5. Colour and texture
- 2026-11-21 | Give each section its own colour world | References use red/blue/warm/magenta chapters via gradient maps | Slot `chapter`, switched at phrase starts
- 2026-11-21 | Clean pro look = bloom, little grain, no dust | Reze v1 used one grade plus heavy grain | Default `texture: {"grain":0.5,"dust":false,"bloom":0.35}` unless the brief is gritty
- 2026-11-21 | The red_black grade crushes dark night shots | Silhouette shots vanished | Lift exposure or use a contrast grade on dark clips; check stills of every dark shot
- 2026-11-22 | No black bars anywhere | Adarsh: letterboxed clips looked unfinished; closing letterbox read as bars on the outro | Crop-fill letterboxed sources (vf crop+scale) by default; skip the closing letterbox

## 6. Text and branding
- 2026-11-21 | Never transcribe the song's lyrics or put them on screen | Copyright | Same text moves with words the user supplies that aren't lyrics (title, names, handle, countdown), on the vocal accents
- 2026-11-21 | Text only where asked | Text throughout was rejected; once in the intro was wanted | Ask where and how often; default once
- 2026-11-21 | Heavy, sharp, extended font | Rounded glyphs were rejected | Inter Display Black, stretch about 1.35
- 2026-11-21 | Readable before it leaves | A name finished locking as the transition hit | Fully formed >= 1 s before a transition; width <= 85% of the frame
- 2026-11-21 | Solid fill + outline + shadow on busy frames | Difference-blend numbers and titles turned muddy | Difference blend only for short impact words; dark text + shadow on light backgrounds
- 2026-11-22 | Lyric file = timing only | Adarsh supplied lyrics with timestamps for typography | Place our own impact words on the line starts; check each word isn't in the lyric file
- 2026-11-22 | Difference-blend words go muddy green on fire shots; white text vanishes on bright windows | v3 stills | White + RGB split on fire, dark plum on high-key, check stills of every word
- 2026-11-22 | No random floating words | Adarsh: v3 words made no sense | Typography only where it means something: voice cards (name tag + waveform from the line's audio + subtitles he supplies), title, handle
- 2026-11-22 | Lyrics on screen stay off even when asked | copyright + project rule | Offer lyric-timestamp-driven visual events instead; dialogue subtitles he supplies are fine
- 2026-11-22 | A voice-line file can be placed by syllable onsets: 300-3000 Hz envelope + log-derivative peaks gave one onset per mora (8 + 7 for "Itadori Yuji wa / boku ga korosu") | Translation typography needs syllable timing, and the language can't be heard here | scripts/syll.py on the voice file; offset the line so its first syllable sits on a downbeat; say the language/words are assumed
- 2026-11-22 | Translation text on a voice line: phase 1 = the name letter by letter on the syllables, phase 2 = the name drops to a small line and the verb words slam on their syllables; the full line holds through the riser and explodes outward on the drop | Reads in English order while syncing to Japanese order | text items with t_on per syllable, "moves" for the name line, "explode" on the drop frame
- 2026-11-22 | Text behind a centred character hides the middle letters of a translation | Planned behind-the-mask text for the voice shots would have made ITADORI unreadable | Use behind-mask text only for titles that are still readable when partly covered; translations go in front with outline + shadow + glow

## 7. Masks
- 2026-11-21 | No AI segmentation | rembg/torch can't be installed | Traced polygon -> grabCut -> optical-flow propagation; slow shots; zoom on leaks; holes for sky/smoke between limbs
- 2026-11-21 | Mask and image from the same frame | A mismatched cutout looked broken | Freeze a frame and mask that exact frame
- 2026-11-21 | Eyes don't need masks | Saturated iris colours are easy to find | hue_blobs (edl `eyes.auto`) per frame; hand points as fallback
- 2026-11-22 | Loose polygon -> grabCut -> 3x zoom -> exclusion keys gives clean anime masks | Toji #77 leaked sky between arm and body; #33 kept the orange tunnel glow between arm and head | Add GC_BGD from colour keys: sky (B>R+25, V>140), foliage (G>R+12), coloured light (S>165, warm hue); fill small holes; never hand-place an exclusion box over hair (it notched the head)
- 2026-11-22 | Mask key with colour exclusion worked first try on saturated backgrounds (purple/red bg, autumn leaves, red moon) | poly_mask + exclusion key (S>120-150 in the bg hue range) + propagate_tight | Blades/staffs that leave the polygon get lost late in the window: pick windows where the prop stays inside, or include it generously in the polygon
- 2026-11-23 | Parallax/bg treatments on a masked live shot need a clean plate | YUTA v1: the character stayed in the background plate, so moving the character layer or inverting the bg showed a ghost double (grey silhouette, second sword); Adarsh: "masking very weird and wrong" | Inpaint the dilated mask area at quarter res (cv2.inpaint TELEA) before any bg move/treatment; parallax <= 3%; turn parallax off when the mask loses a prop (blade) mid-window
- 2026-11-23 | A luma key on a character over black leaks wherever the line art or hair is dark, and a clean plate then shows through as smudges | YUTA v2: holes in the glowing-Yuta key showed blurred patches on the face and belt and broke the outline at the waist, in all 4 uses of the shot (Adarsh caught it) | luma_solid(): blurred luma > 5, close ~21 px, largest blob, fill interior holes (small ones always, big ones only if not pure-black bg); hole-fill every mask before compositing; zoom-check faces/hair/belt of every masked shot at full res before rendering
- 2026-11-23 | A clean plate makes every mask hole visible | Before the clean plate, a hole showed the same character underneath, so it was invisible | When adding clean plates or bg swaps, audit masks for holes first (fill_holes)

## 8. Reference edits
- 2026-11-21 | Same-song reference: cross-correlate its audio first | Lag was 0.036 s, so its times mapped straight onto our map | Envelope cross-correlation before comparing sections
- 2026-11-21 | Correct the A/V offset before judging sync | A download had video 0.10-0.13 s ahead | reference_analyze.py av_offset_s
- 2026-11-21 | Vocal edits sync to the voice | Events favoured mid/vocal onsets | Cut and place text on words; drums for shakes
- 2026-11-21 | Numbers find WHEN, eyes find WHAT | Techniques were only identifiable from keyframes | Extract every frame of the focus window into labelled sheets
- 2026-11-21 | Turn what you learn into tools | Audit-only knowledge gets forgotten | Build each new technique into fx.py/render_edit.py, test it, add it to techniques.md and playbook.md

## 9. Render, QA and delivery
- 2026-11-21 | Use the generic renderer with preview modes | Rebuilding the pipeline per job wastes hours | render_edit.py + --test stills + --preview before the full render
- 2026-11-21 | Never cache whole slots at 1080p | Long shots + dissolves ran out of memory (3 GB) | render_edit streams frames per slot (Reader); 2 parallel --range renders fit in 8 GB, then concat video and mux the audio once
- 2026-11-21 | Storyboard before building, intro preview before the full render | Saves full re-renders | Follow the workflow check-ins
- 2026-11-21 | Delivery transfer | stagedPath commits cap at ~25 MB; SendUserFile took 52 MB | Encode at 6 Mbps, SendUserFile -> fileUuid -> device_commit_files
- 2026-11-21 | Version every render, never overwrite | The user compares versions | name_vN_60fps.mp4
- 2026-11-21 | Check a black frame's context before calling it a bug | It was an intended shutter | Print a luma run around it
- 2026-11-21 | Code pitfalls | remap maps must be float32; addWeighted weights Python floats; numpy floats not JSON-serialisable | Cast explicitly
- 2026-11-21 | Remove obsolete cues when restructuring | An old crossfade fired over a new ending | Re-audit cue lists after moving shots
- 2026-11-21 | Unconfirmed terms "tricksters", "speed drafts" | Not found on the web | Read as stepped jitter/flicker presets and quick speed-ramp drafts; confirm with the user
- 2026-11-22 | Wide 2.4:1 sources must not be stretched to 16:9 | render_edit scaled every source to W×H | render_v2 accepts sources as {file, vf} (crop-to-fill or crop letterbox first)
- 2026-11-22 | Splicing a fixed range: never split one ffmpeg input twice | filter split buffered the whole video and was OOM-killed | Open the same file as two inputs and trim each
- 2026-11-22 | Render speed reference | 1080p60 full FX ran ~1.9 fps per process; 2 parallel ranges = 67 s edit in ~18 min | Plan background renders accordingly
- 2026-11-22 | Two parallel renders OOM'd with float plates | 20+ full-res float32 plates per process | Store plates/stills as uint8, convert per frame; split the long part into halves if memory is tight
- 2026-11-22 | onsets.json must be regenerated per track | v5's map2/onsets.json was container-only | scripts/onsets.py (per-band spectral flux low/mid/all, -21 ms shift) before build_edl
- 2026-11-22 | Render speed with 2 moving masks + 2 bgswaps + papercut | 2 parallel ranges ran ~1.25 fps each; 33.8 s took ~14 min | Plan ~25 s of wall time per edit second
- 2026-11-22 | Plugin manifest description max 500 characters | v1.2.0 package failed to install ('Plugin description must be at most 500 characters') | Keep plugin.json description short; check len() before packaging
- 2026-11-22 | Datamosh must start on the cut | Before the cut the incoming frame is held, so there is no motion to drag pixels | fx_lab 'at_cut' flag: render_edit starts these transitions at the slot's first frame
- 2026-11-22 | One kit, many entry points | A single big skill was the only way in; stage-only requests (just analyse the song, just add a transition) loaded everything | 6 thin sub-skills + 9 agents all pointing at the main skill's references and scripts (no duplicated files)

## 10. User preferences (apply only for the same user)
- 2026-11-21 | Adarsh (@admeliodas, Cowork001) | Follow-up questions when needed, storyboards before builds, 1080p60, cinematic openings (barn doors with masked characters), paper-cut, negative blends, halftone, flares, echo, shakes, audio-reactive grade, branding once in the intro, honest limits; wants one consolidated plugin (video-edit), not parallel copies | Load house-style skills for page work

## LUFFY (2026-11/12) full pending notes, v1-v12

### v1
# Pending learnings: LUFFY v1 (2026-11-27)
Fold these into `03-skills/video-edit/skills/video-edit/references/learnings.md`. Only EDITS/LUFFY was connected this session, so the source file couldn't be written.

## 1. Music
- 2026-11-27 | Mashup/"cinematic synth" tracks give low grid confidence (1.25) with noisy kick/snare lists (300+ kicks) | Anchor on felt phrase hits (mute-gap returns, big sub re-lands; here every ~2.97 s) and on my own low/full-band flux peaks with strengths (onsets_mine.json); curate the map's turnaround_rolls and empty kick_rolls / snare_roll_beats before rendering
- 2026-11-27 | A music start after a voice intro means two time bases | Build one mix.wav (voice + music + ducked voice lines) and a shifted map (map_e: times + offset, envelopes padded with zeros) so render_edit cues sit in edit time

## 4. Effects and transitions
- 2026-11-27 | Adarsh liked: manga-page intro (ink + halftone on cream paper, red kept only in the hero panel), panels ink-wiping in on the voice syllables, a suction zoom into the last panel that colourises bright-first and lands on the first music hit | intro_manga_v2.py; a reusable "manga page assemble" technique
- 2026-11-27 | Adarsh asked for: after the strip expands on the music start, an instant cut into a constant clip flicker (a new clip every 3 frames, mixed colour / ink / red duotone looks, a negative frame on strong onsets, a punch + shake on every swap) | It "feels alive"; use on a chopped vocal intro hit instead of holding one shot

## 6. Text
- 2026-11-27 | Flat stamped words read static; Adarsh wanted movement + effects | typo.py Word: per-letter slam (spring scale + drop + spin), 3D extrusion that grows in, RGB ghosts on entry, stepped 12 fps boil while held, manga impact ticks; the title adds a brush stroke, speed burst, colour flips per flicker swap and a stretch exit
- 2026-11-27 | Treat "D." as one token, not separate letters (the sheared "." read as a dash) | Word(tokens=[...])

## 9. Render
- 2026-11-27 | render_edit closes a letterbox after "break" (line ~387), which breaks the no-black-bars rule [C-01] and wasn't caught by edl_lint | For now: set break past the end and add a low-gain outro section. Fix: remove the letterbox from render_edit, or add a lint rule for "break" < duration
- 2026-11-27 | fx_lab slide_push takes "dir" as a name ("right", "up_left"), not a vector | Add a lint check, or accept vectors in fx_lab
- 2026-11-27 | No device_bash in this session: staged the files, rendered in the container, committed outputs | Stage the large files one at a time if a batch upload fails

### v2
# Pending learnings: LUFFY v2 (2026-11-27)
Fold these into `03-skills/video-edit/skills/video-edit/references/learnings.md` (only EDITS/LUFFY was connected).

## 0 / 3. Story and coverage
- 2026-11-27 | Adarsh: "we could do quite better": check every pack for the best scenes, don't settle for the first catalog pass | A new pack (Gear 5 Twixtor, 64 clips) gave the climax and the outro their hero shots and a story beat (the awakening: lying down -> smile -> rising, under "...and become the King of Pirates!")

## 1. Music
- 2026-11-27 | v1 missed the track's ending "cinematic synth" (music 47.72-53.5: a loud sustain, then arpeggio pulses ~0.2 s apart through the decay) and faded the music at 49.6 | Map the tail as its own section; never fade a track before its last musical idea; give each synth note a visual event
- 2026-11-27 | An abrupt music start after a voice intro: use a longer file of the same track (here +1.17 s lead-in, aligned by cross-correlation, 0.97), keep the hit time, and fade the lead-in in on a curve that starts audible (~40% gain -> full on the hit, 0.12 s anti-click) | Adarsh approved; a near-silent start (u^2.4) was "too low"

## 4. Effects
- 2026-11-27 | Flicker blocks follow the chopped vocal intro: flicker until each chop's gap (edit 2.53-4.99 and 5.35-7.85), slowing 4/5/6/8 frames in the decay, a fresh clip exactly on every accent, black on the gaps | intro_manga_v3.py swaps()
- 2026-11-27 | "More reactive" = an onset-driven pass over the whole edit: zoom punch + exposure kick + RGB split by onset strength and section gain, bass-breathing glow (bloom adaptive to frame brightness), 2-frame ink/invert/false-colour flips on the strongest hits | react_pass.py; keep bloom adaptive or bright fire blows out
- 2026-11-27 | Synth outro: glow + anamorphic streak pulse per synth note, slow-mo Twixtor shots, a title that locks one letter per synth note ("MONKEY D. LUFFY", bookending "I am Monkey D. Luffy") | overlay_text_v2.py + react_pass.py

## 6. Text
- 2026-11-27 | Voice-line typography v2: mixed sizes (small connector words, big key words on their own syllable), a brush band behind the last line, voice-reactive glow + scale, older lines recede in depth, light sweep on gold words, letters shatter outward on the landing | Glow must be drawn BEHIND the letters (two passes) or it washes white text out; a red keyword on a red chapter disappears, so use white + red extrusion
- 2026-11-27 | typo.py Word: tokens=[...], times=[...] per letter, alpha, ex (explode), pulse

### v3
# Pending learnings: LUFFY v3 (2026-11-28): A/V sync
Fold these into `03-skills/video-edit/skills/video-edit/references/learnings.md`. Several are lint/QA-tool candidates.

## 1. Music
- 2026-11-28 | Low-band (<150 Hz) envelope onsets mistime sub-swell hits by 4-9 frames and fire on noise; Adarsh heard v2 as "off sync" | Cue from perceptual broadband log-spectral flux (cues_master.py: STFT 1024, 60 fps, frame-exact), tiered T1 >= 1.6 / T2 >= 0.55; a separate 200-3000 Hz pass for soft synth tails
- 2026-11-28 | Fit the grid to the phrase hits with least squares (here G(k) = 2.8501 + k * 0.18631, residual < 10 ms) | In soft vocal-led sections with no transients, cut on the grid beat (+ 8th fills), not on detected onsets
- 2026-11-28 | Check what a "stop" really is before treating it | The climax "stops" were 16th-note stutter rolls -> per-hit strobe cuts, not a calm drain
- 2026-11-28 | A "music drops" gap in a chopped intro = a cut-off transient then silence | Fade to black from the cut-off following the music's own RMS (floor -44 dB, gamma 1.6), black in the silence, picture back on the hit frame

## 4. Effects / 9. Render (sync rules)
- 2026-11-28 | One cue source for every layer | Disable render_edit flares/shakes; replace the map's sub/b808 envelopes with a cue-impulse envelope so springs/attacks/vignette follow the same cues; drive the reactivity pass from cues only
- 2026-11-28 | render_edit places phrase effects (NEG/ECHO/bursts/roll looks) with cut_frame() = 1 frame early | With "exact" cuts, shift phrases, bursts and roll kicks +1 frame, or the flash lands before the cut. Fix in the plugin: an "exact" flag for PH/bursts
- 2026-11-28 | A 2-3 frame flip reads as a second, LATE hit when it snaps back | Flips last 1 frame, right after the renderer's negative frame
- 2026-11-28 | Duck release must finish before the hit after a voice line | Release by hit - 0.07 s
- 2026-11-28 | Flicker swaps locked to tempo subdivisions (1/16 beat ~2.8 f) with a fresh clip on each measured accent; the first swap must not leave a hole before it | landing frames until SW[0]

## 9. QA
- 2026-11-28 | Measure sync, don't eyeball it | sync_audit.py: visual-event strength vs audio-onset strength at 60 fps -> lag correlation, % events on an onset (+-2 f), early/late counts, strong hits with no visual. v2 -> v3 (body 8.4-47.5 s): 37% -> 70% on-onset, off-beat 85 -> 28, missed strong hits 15 -> 4, correlation at lag 0 0.02 -> 0.28. Note: d = onset - picture; d < 0 means the picture is late
- 2026-11-28 | Scan black frames after every splice/schedule change | Caught a one-frame hole at 2.53

### v4
# Pending learnings: LUFFY v4 (2026-11-28): masks, bg swaps, intentional outro
Fold these into `03-skills/video-edit/skills/video-edit/references/learnings.md`; comp_v4.py + keys_v4.py are plugin candidates (bg-swap compositor).

## 4. Effects / 7. Masks
- 2026-11-28 | Adarsh: v3 was good but missing halftone backgrounds, character masking and mask-driven transitions; masking + bg swaps approved in v4 | Plan 3-4 masked moments per edit, each on a phrase, with swaps on beats/8ths
- 2026-11-28 | Keys must run on RAW frames: the renderer's grade/bloom/vignette breaks colour keys | Build masked moments from raw footage in a job compositor (comp_v4.py) and write them over the render before the reactivity/text passes
- 2026-11-28 | No-AI keys that worked: sky key (blue hue OR soft low-sat white with Canny line density < 0.05; small white patches and enclosed holes < 15k px stay foreground; wider close for bandages), luma key for dark subjects on pale bgs, circle-fit moon window (fit the disc edge outside the subject band, inset 55 px so the subject's hair stays in the bright rim) | keys_v4.py; zoom-check teeth, bandages, hair
- 2026-11-28 | Mask moments that read well: sky swap behind a real character (halftone -> speed lines -> rising-sun rays), cutout + paper border + beat-pulsed outline over live/halftone/riso bgs, cutout of the hero in front of the villain on the voice line, silhouette zoom-through into the next shot (mask grows, next clip inside), print-to-colour roll reveal (same shot printed CMY/riso/ink per 16th, full colour on the re-land) | Dark/abstract shots make muddy prints: print the bright shot that lands
- 2026-11-28 | Memory: full-res float frames are 25 MB each; hold composited frames as uint8 in disk-backed memmaps and index decoded frames for speed changes (no copies) | comp_v4.Sink / Seq

## 0. Ending
- 2026-11-28 | Adarsh: multiple cuts after the music's beat ends read as unintentional; subtle light streaks and camera moves are fine | After the final hit: ONE shot to the end; change content inside a mask window on synth notes (dissolves), slow push, gentle glow/streak; no bridges
- 2026-11-28 | Moon window ending: Luffy cutouts inside the window while its background shakes on each synth note, a different effect per state; crew kept minimal | comp_v4.moment_G45
- 2026-11-28 | Outro tag with blending modes: multiply-blend gold letters printed into the light + multiply shadow halo + screen glow pulsing on synth notes + light sweep; overlay alone vanished on a pale moon | overlay_text_v4.tag_blend
- 2026-11-28 | A compositor that replaces the last shot also replaces the renderer's fade-out | Re-apply the end fade (ffmpeg fade out over the music's decay)

### v5
# Pending learnings — LUFFY v5 (2026-11-28)
Append to 03-skills/video-edit/skills/video-edit/references/learnings.md under the named topics.

## Creative analysis / theme
- 2026-11-28 | "Missing the theme / not consistent" means no single visual language, not missing effects | v4 had every technique the user asked for, but each section used its own palette (violet, cyan, blue, amber) and the ending introduced a new idea (moon portal) | Before building, write a one-line theme and a theme bible (palette of max 4 colours, one texture, one print style, one motif on phrase hits, one type style, one signature) and filter every flip, plate, burst and grade through it.
- 2026-11-28 | Make colour something earned: print (ink/halftone) before the hit, full colour on the hit | It turns the palette rule into a sync device and keeps the theme readable at speed | Use for rolls/risers into a hit: print the coming shot, reveal colour on the downbeat.
- 2026-11-28 | Mirror the opening in the ending: the edit opened on a manga page, so it closes on one | The user called the moon-window ending "arbitrary"; a callback to the intro makes it intentional | Ending = the intro's device in reverse, one continuous camera, each synth note gets one element (panel slam, title letter, seal).

## Sync / ending synth
- 2026-11-28 | On a cinematic synth outro, map one visual element per measured note and put the page "breath" on the decay pulses | Soft synth notes are low-flux; the audit flags them as off-beat even when they are on a note | Take note times from the flux cue list, then check by ear; don't read audit off-beat counts in an outro as errors.

## Colour / masks
- 2026-11-28 | Some anime sources have lilac/violet shadow art (One Piece Wano/Egghead); grades push it to purple that breaks a warm palette | Seen at the A60 hat-tip shot | Hue-shift hue ~118-162 (OpenCV) toward rose (172) and drop saturation ~55% on the foreground after keying on the RAW frame (warm_shadows in comp_v5).
- 2026-11-28 | A "keep red" print (ink_red) also turns magenta/pink fringes (e.g. lightning glow) red, which reads as a crack/glitch | Seen on the G45 bolt on the closing page | Use pure ink for wide shots; keep ink_red for close-ups where the red is the straw hat.

## Render / scripts
- 2026-11-28 | When a looks list changes length, index with len(list), never a hard-coded modulo | FLIPS went 3 -> 2 and react_pass crashed mid-render (broken pipe, 858 of 3360 frames) | Always check frame counts after each pass (ffprobe -count_frames) before muxing.
- 2026-11-28 | On 8 GB, never run test stills alongside a full render; chain passes in one sh -c | Parallel tests OOM-killed the intro render; a pgrep watcher matched its own shell and never fired | Chain with && in one nohup sh -c and poll a done-file.

### v6
# Pending learnings — LUFFY v6 (2026-11-28)
Append to 03-skills/video-edit/skills/video-edit/references/learnings.md under the named topics.

## Sync / flicker (frame roulette)
- 2026-11-28 | A frame roulette must swap at a musical note value; "every 3 frames" (a 1/64 note at 80 BPM) read as too fast | Adarsh: "a little fast, match the BPM" | Name note values from the beat (beat = 1/4 note): at 80.5 BPM a 1/16 = 0.186 s (11 f), 1/32 = 5.6 f. Don't call the 1/16 grid step "1/4 beat" in code.
- 2026-11-28 | Over swung vocal chops, lock roulette swaps to the measured onsets, not a strict grid | 9 of 24 chop onsets sat 4-5 f off the 1/16 grid; a rigid grid would visibly miss them (the v2 off-sync complaint) | Swap on every cue in the chop (averages ~1/16), add a 1/32 mid-swap only after T1/T2 hits (never on a cut-off), no swaps after the cut-off (the last clip plays on and fades with the decay). Strength picks the look: T1 negative, T2 red/gold duotone, T3 colour/ink with punch scaled by onset strength.
- 2026-11-28 | When the user asks for a "meaningful decision" and I change their pick, show the measurement that justifies it | Adarsh asked for a solid reason before overriding his recommendation | Put the number in the reply (e.g. "9/24 onsets off-grid by 4-5 f").

## Audio / voice lines
- 2026-11-28 | A voice line over a busy section needs ~8 dB of voice-over-music, a duck (not mute) of ~11 dB plus a 2-4.5 kHz cut on the music | Adarsh: "King of Pirates" not clear, but "don't mute the song" | make_mix_v6.py: duck in 0.18 s before the first word, presence-band cut via STFT, voice +2 dB.
- 2026-11-28 | Impact comeback = 7-frame vacuum dip (-16 dB) right before the hit, then full level + 3 dB bump decaying over 0.5 s on the hit | Gives a ~14 dB jump on the climax without muting under the voice | Use on any voice line that leads into a drop.
- 2026-11-28 | Save the mix as a script, never inline | mix_v4 was built inline and had to be recovered by per-window least squares (music + each voice line as regressors) | Every mix change goes through make_mix_vN.py; print a before/after level table per section.
- 2026-11-28 | "Start the song after the voice, no pause" can mean the join, not the fade | Measured: "Luffy" ended 2.43 s, hit 2.50 s; Adarsh chose to keep the lead-in fade and tighten the join | Measure the voice tail vs the hit and ask with the numbers; moved voice 1 +0.07 s (intro word times shifted with it).

## Render
- 2026-11-28 | render_edit --range 0,8.3333 gives 499 frames, not 500 | Range end is exclusive and rounds down | Render a little long (8.4) and trim with ffmpeg trim=end_frame before splicing into the base.
- 2026-11-28 | Shell variables don't survive between calls; a nohup chain with $S silently gets an empty path | Second step would have failed after the intro | Write full paths into chained commands.

### v7
# Pending learnings — LUFFY v7 (2026-12-02)
Append to 03-skills/video-edit/skills/video-edit/references/learnings.md under the named topics.

## Audio / voice lines
- 2026-12-02 | Check the voice SOURCE for a clipped word ending before blaming timing | "Luffy" in the supplied clip drops -32 -> -77 dB in 40 ms (vowel cut), so it sounded unfinished whatever the music did | Print a 10 ms envelope of the last word; if it falls >30 dB in <50 ms while voiced, extend the vowel: 40 ms Hann grains from the steady vowel, level-matched, ~0.3 s exp decay (tau 0.10), 25 ms crossfade, small room tail (0.7 s exp-noise IR, 22% wet). Place the line so the decay ends on the music hit; dip the lead-in 3 dB under the tail (make_mix_v7.py v1_natural).

## Motion / "feels alive"
- 2026-12-02 | "Doesn't feel alive" = shots don't move between cuts and reactions are brightness/zoom flashes, not camera motion | Adarsh after v6 | Add a life pass under the text: handheld float (incommensurate sines + tiny roll), per-shot push/pan alternating per cut, down-and-spring bounce on beats (8ths in loud sections), decaying 2D shake + roll on T1/T2, radial/directional motion blur on cut bridges, gold light sweep after phrase hits. Scale everything by section gain; closing page float only.
- 2026-12-02 | Don't stack extra blur on render_edit's whip bridge (it already smears and mirrors) | Seen at 18.78 | Life pass skips blur on whip cuts.
- 2026-12-02 | Measure "alive" before/after: % near-still frames + median frame-to-frame change per section | v7 vs v6: still frames to 0% in every music section, climax median motion +38%, quiet sections unchanged | Report this table with every motion change.
- 2026-12-02 | Use reflect borders and a 2-3.5% base crop so float/shake never shows edges; smaller on framed layouts (manga page) | Closing page border must stay in frame | sc 1.035 body, 1.02 closing page.

### v8
# Pending learnings — LUFFY v8 (2026-12-02)
Append to 03-skills/video-edit/skills/video-edit/references/learnings.md under the named topics.

## Sync / flicker (frame roulette)
- 2026-12-02 | Onset-only roulettes feel slow where the chop's softer syllables don't register as onsets (gaps of 12-23 f) | Adarsh: "pacing somewhat correct but slow at some points (both)" | Keep the onsets as anchors and split any gap > 9 f evenly (max ~8-9 f between swaps at 80 BPM).
- 2026-12-02 | Roulette with a constant cutout: the hero stays in front, only the background swaps on the hits | Adarsh asked for the manga-panel character masked during the roulette | Cut the hero from the panel the intro zooms into (continuity: he steps out of the page); keep him at >= panel size so the source's cropped edges stay off-frame (a scaled-down crop shows a flat hair edge); paper border + theme outline pulsing per swap.

## Masking
- 2026-12-02 | Manga panel cutout without AI: white bg = white components that are large or touch the border (eyes/teeth are small enclosed whites), bounded by a traced outline to drop speed lines, hole-fill, largest component | Flood fill alone failed: speed lines split the white bg into islands | impact/intro v8 (luffy_manga_cut.png).
- 2026-12-02 | grabCut from a box fails on graded anime frames (swallows sky/fire); per-shot colour keys on clean frames work | 3 impact shots: navy sky, sky+sand, dark clouds+fire | Write one small key per shot (hue/sat/value + region limits), close, hole-fill, keep big components; QA on green at 4 frames per shot.
- 2026-12-02 | Don't mask through the renderer's hit flash; start the cutout when the flash clears (hit + 8 f) | First 8 frames after a T1 are washed white | Sequence: flash on the hit -> cutout over printed bg -> blend back by +0.67 s.
- 2026-12-02 | Impact masking look: bg printed (halftone multiplied into red/gold plate) + radial speed lines + zoom blur, character pops 4.5 % forward with a cream paper edge and theme glow | impact_v8.py | Pick only mid shots with a clear silhouette; close-ups and blurred frames are skipped, not forced.

## Typography
- 2026-12-02 | Audio-synced type without re-architecting: draw the words onto a copy, take the difference as the text layer, then transform that layer per frame (beat scale pulse, onset jolt + roll, red/gold edge split, voice-envelope lift) | overlay_text_v8 type_fx | Keep it subtle: 1.8 % beat, 2.2 % onset, 6 px split max.

## Ending / branding
- 2026-12-02 | Viewers leave as the music fades, so the creator tag must own the end alone | Adarsh: show only the tag around 52 s | Measure the fade start (here the last synth note, 52.10); flood the frame to paper with a rough ink edge, stamp the seal big (~2x) 6 frames after the note, ink flecks, breathe on synth decay pulses, one light sweep, hold to the end fade. The title that sat in that window is dropped (name already in the intro).

### v9
# Pending learnings — LUFFY v9 (2026-12-02)
Append to 03-skills/video-edit/skills/video-edit/references/learnings.md under the named topics.

## Masking / roulette
- 2026-12-02 | A cutout in front of a roulette must leave the roulette readable: ~55-65 % frame height, off-centre (~30 % of the frame) | v8's panel-size cutout hid the swaps; Adarsh: "too large, couldn't see the background" | Pick a source where the character is fully inside the frame (no cropped edges) so it can be scaled down; place it clear of other type.
- 2026-12-02 | Higher-quality manga cutout: full-body frame on a plain textured bg -> grabCut from a box at half res, second pass seeded with the first mask plus traced hint polygons for missed thin parts (legs/feet on a shadow), refine at full res (blur 1.6 + contrast) | M.mp4 27.4 s | QA the full figure and a full-res zoom of the thin parts on green.
- 2026-12-02 | Give roulette swaps motion: each new background slides in from alternating sides over 4 frames with horizontal blur | "add movement during the transition" | intro_manga_v9.

## Branding
- 2026-12-02 | The tag must appear before/during the outro, not only after it | v8 tag at 52.2 s was "too late" | Stamp it on the outro's strongest note on a bright/cream area of the page (readable), keep it on screen, then glide + grow it to centre with a short trail when the page closes -> ~5.4 s on screen. Same seal throughout (continuity).

## QA ("things feel off")
- 2026-12-02 | Scan for off-cue anomalies before delivery: big frame jumps not within 4 f of a cue/cut, freezes, 1-frame luma spikes; then look at each | Found: vertical whip bridges mirror (BORDER_REFLECT) into a kaleidoscope smear (18.78/31.45/39.52); beat-only exposure pops at 12.1/13.7/14.0/31.7 not on audible hits | Replace whips with pushes (re-render just the windows: render_edit --range starts 1 frame early -> splice from start-1); brightness only on real T1/T2 hits, beats keep motion only.
- 2026-12-02 | Re-render a short window instead of the whole base when a bridge changes | 3 x 56 frames in ~1.5 min vs a 25 min base | Verify alignment by matching 6 pre-cut frames at offsets -1/0/+1.
- 2026-12-02 | Any vertical whip/push AND a zoom that lands from zoomed-out reveals render_edit's mirrored (reflect) border | 18.78 zoom was fine; 31.45/39.52 still mirrored as zoom | Use punch-in (starts > 1x, settles) where the source has no spare frame; check the 3 frames after the cut for symmetric edges.
- 2026-12-02 | Don't copy a technique into a second section just because it worked in the first | Adarsh: roulette 2 didn't need the cutout, only the pacing fix | Apply a requested change only where it was asked; ask or keep the rest as approved.

### v11
# Pending learnings — LUFFY v11 (2026-12-03)
Append to 03-skills/video-edit/skills/video-edit/references/learnings.md under the named topics.

## Masking / roulette
- 2026-12-03 | After 3 cutout iterations (panel-size, side sticker, centred glow) Adarsh preferred the plain frame roulette | A foreground character competes with a fast roulette; the roulette itself is the effect | Default: roulettes stay clips only (with steady pacing + slide-ins); offer a cutout only if asked, and test it as a 3 s preview first.

## Effects ("intentional and synced")
- 2026-12-03 | Find effect slots from the music, not the timeline: measure risers (high-band ramp into a hit), sub-bass slams (sub jump after a dropout), and our own mix events (vacuum dip) and give each ONE matching effect | LUFFY v11 accent_v11.py | Riser -> speed lines + push + radial colour stretch + closing edges + exposure lift into the drop; vacuum -> inhale (ink drain, darken, inward blur); biggest sub slams + releases -> expanding distortion ring with thin gold edge. Six shocks only, never on every hit.
- 2026-12-03 | Use only scale >= 1 for "inhale/pull-back" looks (zoom-out reveals render borders); fake the inhale with darken + desaturate + vignette + inward blur | accent_v11 vacuum | Same rule as the bridge mirror fix.

### v12
# Pending learnings — LUFFY v12 (2026-12-03)
Append to 03-skills/video-edit/skills/video-edit/references/learnings.md under the named topics.

## Pacing / sync
- 2026-12-03 | "Mid-to-end feels slow" = picture rate fell while the music peaked: 38-50 s ran 1.0-1.3 cuts/s under 5-7 strong + ~14 lighter hits per 3 s; hook B start had the lowest motion | Adarsh after v11 | Measure per 3 s window: cuts/s, strong hits, T3 onsets, hits answered, big-change events/s, median motion. Visual rate must rise with the music's density, never fall in the climax.
- 2026-12-03 | Raise pace without re-cutting: 2-frame manga impact frames on T2 hits (inverted ink + red + radial ink lines, then a hard colour split), 8th-note punch, exposure tick + 2 px split on T3 onsets | drive_v12.py | Skip during voice lines and shockwave windows; impact frames only in the climax.

## Colour
- 2026-12-03 | A timid grade reads as no grade; check before/after side by side | First pass (contrast 0.10, vibrance 1.12) was invisible | Contrast 0.20 + 0.14 x sub, vibrance 1.20, warm halation 0.16; pump contrast/saturation with the sub-bass envelope.
- 2026-12-03 | Off-theme source colour (Gear 5 blue/cyan climax) flattens the theme | Climax looked blue, not ink/red/gold | Pull blue/cyan saturation -50% and value -30% toward ink-navy, warm highlights to gold (0.24), ink-red shadows.

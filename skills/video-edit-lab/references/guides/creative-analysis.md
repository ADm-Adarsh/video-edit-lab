<!-- Topic guide of the Video Edit Lab skill (creative-analysis). Scripts: ../../scripts/. Catalog: ../techniques.md. Where to use what: ../playbook.md (sections 6-11). Lessons go in ../learnings.md only. -->

# Creative read (the director's analysis)

**Covers:** Understanding THIS song and THESE clips before choosing any technique: what the music feels like (groove, energy arc, sonic textures, mood, lyrical subtext), what the footage is about (story, characters, emotion, camera language, motion vectors, light, motifs), the mood where the two meet, the motion plan, the transition grammar, coverage gaps, and a check that the plan isn't a copy of the last edit. Use on every edit, after the music map and footage segmentation and before the storyboard. Also for "what should this edit feel like", "which transitions suit this song", "analyse the clips", "director's vision".

**Why it exists:** `audio_map.py` says WHEN things happen and the playbook says what usually goes WHERE. Neither says what this track and these clips are. Without this step, technique choice falls back to the last edit's recipe (same renderer, same signature set). The read makes every choice answer three questions: which musical moment, what in the footage, which mood.

## Steps
0. **Style profile (4 vectors):** edit type (hype / character / atmospheric / narrative / mograph), music mood family + genre, anime era (modern / retro / pastel / stylized), character persona (stoic / chaotic / tragic / royal / hero). `python3 -I scripts/style_profile.py --archetype .. --mood .. --era .. --persona .. --out style_profile.json` merges the presets with the user's standing preferences. **Clash rule:** the music sets cut timing and motion speed; the character and era set palette, fonts, wobble and restraint (a stoic character on phonk gets sharp cuts on every beat with clean framing and no messy distortion). Write a 3-sentence **manifesto** on how the four blend (`--manifesto`). Fill steps 1-2 first if unsure, then come back.
1. **Music character** (`python3 -I scripts/music_mood.py trim.wav --map map/ --out mood/`):
   - Read `mood/music_mood.md`: key/mode estimate, energy arc, per-phrase texture (sustained/pad, percussive, sub-heavy, no bass, bright air, dark tone, rising, busy/sparse), mood candidates, suggested transition family.
   - Confirm by ear and by the graph; the labels are candidates. Then write it in words: genre and feel, **groove pocket** (driving on-top, laid-back behind the beat, half-time, swung, syncopated, four-on-the-floor), **energy arc** (e.g. sparse vocal intro -> pre-drop lift -> wall-of-808 drop -> stripped tail), **signature sounds** per section (808 slides, claps, pads, plucks, vocal chops, guitar, strings, risers, vinyl, silence).
   - **Lyrical subtext** (only if a lyric file or vocals exist): one line on what the song is about emotionally. Use it to pick images and the literal/contrast decision. Never quote, transcribe or show the lyrics.
2. **Footage character** (`python3 -I scripts/clip_profile.py file.mp4 --clips seg/<name>_clips.json --out prof/`):
   - Read `prof/<name>_profile.md` and the vectors sheet. The script measures camera move, subject vector, speed (absolute + `motion_rank` within the pack), key, hues, temperature, punch-in headroom, letterbox, in-clip flashes.
   - Fill the eye columns from the sheet: **shot size** (ECU / CU / MS / WS), **angle** (eye level, low/heroic, high/vulnerable, Dutch), who, **emotion and body language**, **story beat**.
   - Write a short footage sheet: what the clips are about (story, characters, relationships, key actions), the visual world (light, palette, setting), **motifs** that recur (fire, blood, rain, phone, money, eyes, a weapon) and **hero shots** (the 5-8 strongest images).
3. **Mood synthesis:** one **vibe sentence** where the audio mood meets the visual mood (e.g. "cold confidence: a relaxed killer moving slowly through a violent world"; "intimate vulnerability turning into rage"). Then per section decide **literal** (show what the music is doing or saying: the hit lands on the punch, the lift on a rising shot) or **contrast** (show the subtext: a still, calm face on the loudest drop; a smile over a dark lyric). Write why. Avoid a literal slideshow unless the style calls for it.
4. **Kinetic map** (playbook section 8): per section set a motion target from energy + texture (still / slow / medium / fast, or a `motion_rank` band) and pick clips from that band. Plan vectors: continue screen direction for flow; collide or reverse it on a hard hit; rising motion on lifts and slides up, falling motion on dives and downlifters; push-ins on builds, pull-outs on phrase ends and endings; rolls into spin whips.
5. **Transition grammar** (playbook section 7): every transition must be motivated by a **sound** (texture of the event) or a **camera move** in the footage. Hard cut is the default; J/L-cuts bleed voice lines or ambience across a cut; whips and match cuts when the music accelerates or joins two places; dissolves, luma reveals and white-outs for memory, dream, pads and washed vocals; glitch, strobe and flash frames only for harsh stabs, drops and psychological fracture; speed ramps into the hit (fast -> slow on impact) or out of a held word (slow -> fast into the next section).
6. **Effect budget by mood** (playbook section 6): set how loud the effects are per section from the mood, not from the last edit. **Serve the song:** if an effect fights a vulnerable vocal or a key story beat, drop it. Keep a breathing stretch after every dense one.
7. **Shot-size plan** (playbook section 9): alternate wide, medium and close; escalate size into drops; same-size cuts only as deliberate rhythmic jump cuts.
8. **Coverage gaps** (playbook section 11): list every planned beat with no fitting clip (missing shot size, emotion, direction, motion speed, establishing shot) and the workaround (punch-in within `punch_in_max`, reverse, mirror flip, freeze, speed ramp, flash frame or black, colour chapter, B-roll hold, paper-cut or panel wall from stills). Tell the user which gaps a new clip would fix.
9. **Fresh-recipe check (no copy-paste):** list the signature techniques of the last 1-2 edits (newest case studies and the project status). For each one you plan to reuse, write the cue + footage + mood reason that justifies it here. At least one hero moment must be new to this edit, or a clear variation driven by this footage. Density preferences in `learnings.md` (e.g. "3-4 paper-cuts") set **how much** happens, not **which** techniques: meet them with what fits this song and these clips.

## Output contract
A **Director's Vision** section at the top of the storyboard doc (with the style profile line + manifesto first):
- **Logline** (2-3 sentences: emotional core and visual arc) and the **vibe sentence**.
- **Pacing and rhythm strategy:** how the cut rate evolves from start to end, where it breathes.
- **Visual and colour treatment:** chapter per section, grade direction, texture/grain, aspect (16:9 default, no black bars).
- **Section table:** section | time | music texture | mood | motion target | transition family | literal or contrast | colour chapter | effect budget (0-1).
- **Footage sheet** summary, hero shots, motifs.
- **Coverage gaps** + workarounds.
- **Fresh-recipe check** (reused signatures with reasons; what is new).
- **3 hero cuts:** the most important moments (first drop, a bridge/stop climax, the final shot) and why that clip + motion + transition gives the biggest payoff.
The shot-by-shot table gets a **Why** column: music cue + footage reason + mood reason. A slot with an empty Why is merged or cut.

## Rules
- The read comes before any recipe. Case studies and the playbook are examples and defaults, not templates.
- Numbers find movement, light and loudness; eyes and ears find meaning. Fill the eye columns yourself; never claim an emotion the script measured.
- Mood words from `music_mood.py` are candidates. If they clash with what you hear or what the user says, the ear and the user win.
- In "no assisting, just the output" mode, still do the read; put the Director's Vision at the top of the delivery reply instead of waiting for a go.
- Keep it short: the read should take minutes, and its tables feed the storyboard directly.

## Theme bible + character row (v1.5.0)
Write both before the storyboard; every later choice is checked against them.
- **Theme bible:** name (2-3 words), <= 4 colours from the character's world, one texture, one print style, one phrase-hit motif, one type style, one signature move. Extend what the user already approved.
- **Character row:** arc in the character's own lines (voice clips), persona (expressive -> more flashes/colour; stoic -> restraint), 3 signature visuals kept in colour through every print, hero shot per tier (T1/T2/T3).
- **Director's order:** listen like a score -> one-line story -> bible + character -> cast shots by meaning -> one answer per musical event (playbook 14) -> 3 s previews for risky calls -> build -> gate -> learn.
- **Alive checklist:** camera never still (float, push/pan per shot, beat bounce); pace rises with density; every hit has a tiered answer; colour earned on comebacks; ending returns to the opening's world.

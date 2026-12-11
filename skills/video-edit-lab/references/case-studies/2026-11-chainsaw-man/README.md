# Case study: Chainsaw Man x Für Elise (Klutch dubstep/trap remix), Nov 2026

An example of the full process. Use it as a reference, not as rules.

## Brief
- Footage: a Twixtor compilation (1080p60, 31 s, 21 clips) and a scenes compilation (1080p30, 7 min, 292 clips, median 0.57 s).
- Music: track 1:01-1:28 = 27 s edit. Output 1920x1080 at 60 fps; saved to the user's Cowork001 folder.
- Asked for: beat-synced AMV, vertical barn-door opening on a chosen first clip with both characters masked, paper-cut transitions, negative blends, halftone, lens flares, echo trails, shakes, zooms, curves, motion blur, audio-reactive grading, story, "ADMELIODAS" once in the intro (big orange-outlined extended letters behind the characters, negative where they overlap, scrambled glyphs resolving to the name).

## Music map (edit time)
- 150 BPM, half-time trap (kick on 1, snare on 3); beat = 0.4 s, bar = 1.6 s; beats at 0.256 + n x 0.4; downbeats at 1.456 + n x 1.6.
- 0-1.456 pause / held note; 1.456-3.056 lift bar (808 swells, no hats; 10-note piano run 1.056-2.856); **drop 3.056** (full kit; confirmed by the user's ear).
- Phrases start at 3.056, 9.456, 15.856, 22.256; fill bars 7.856 (hat roll), 14.256 (snare roll + hook), 20.656 (loudest bar); break 25.456-27.0.
- 808 dives 5.477, 11.870, 18.277, 24.681; kick rolls 5.88, 12.29, 18.68, 25.14 (6.4 s apart); 808 slides up 4.33, 6.11, 8.73, 23.53; melody turns 6.26, 7.86, 10.66, 14.26, 17.46, 23.46.
- See music_graph.png and music_map.json.

## Final structure (35 shots)
- **Intro:** masked fighters over vertical barn doors; ADMELIODAS scramble locks on 16ths from 1.056 s and is readable from 1.96 s; doors open at the drop.
- **Phrase A, "devil":** Chainsaw Man rampage, teal-orange.
- **Phrase B, "human":** Denji close-ups, warm-faded, letterbox; build with 12 fps posterize and a 100-200% ramp into a red-black snare roll.
- **Phrase C, "roar":** masked colour pop, climax cuts.
- **Phrase D:** "CHAINSAW MAN" title behind the masked hero, mono with orange pop.
- **Ending:** the clip of the chainsaw melting off Denji's face (from 24.656 through the break), with heat glow, slow motion, echo, closing letterbox and fade.
- **Paper-cuts on dives 1-3** (skipped dive 4 so the melt stays visible); kick-roll looks on all 4 rolls; zoom-through re-lands; glitch fill cuts.

## What the user liked / rejected
- Liked: masked barn-door intro, paper-cut, masking, halftone and flares, vibe-point placement, the melt ending.
- Rejected: cutting on every sound (overwhelming); grid one beat late; text throughout; rounded font; unreadable name; a paper-cut too short to see; effects too timid; clips changing instantly inside shots.

## Scripts (exact build, hard-coded to this project)
`scripts/`: bpm_port.py (librosa-free bpm-analyzer port), feat.py, cuts.py, classify.py, cont.py (segmentation and continuity), masks.py and mask.py (grabCut + flow masks), papercut.py, font.py, intro4.py (masked barn-door intro + scramble title), render4b.py (shot plan/EDL + grades + cues), render7.py (full effect pipeline). The generic versions live in ../../../scripts/.

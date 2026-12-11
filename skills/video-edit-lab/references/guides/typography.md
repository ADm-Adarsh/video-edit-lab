<!-- Topic guide of the Video Edit Lab skill (typography). Scripts: ../../scripts/. Catalog: ../techniques.md. Where to use what: ../playbook.md. Lessons go in ../learnings.md only. -->

# Typography and kinetic text

**Covers:** Designs and animates text in music edits: kinetic text synced to syllables (supplied words, voice-line translations; never song lyrics), titles and branding, scramble-lock titles, text behind the subject, difference/neon/RGB text, drip text, mixed fonts, text masks. Use for "kinetic text", "lyrics on screen", "title", "add my name", "typography", "text behind character".


## Steps
1. Ask what text, where and how often (default: once, in the intro). Never transcribe or render the song's lyrics; for vocal sections use non-lyric words the user supplies (title, names, handle, countdown) on the vocal accents.
2. Time each word/syllable from the vocal onsets (guides/music-analysis.md) and the graph.
3. Choose fonts from the style profile (`presets/fonts.json` roles): `display_sharp` default (Inter Display Black ~1.35), `display_condensed` (Anton) for phonk/aggressive, serif roles only for tragic/royal personas, `kanji_accent` (Noto Serif CJK) for a meaningful Japanese side accent. User fonts (Bebas Neue, Cinzel, Playfair) go in `Cowork001/fonts/` and `presets/fonts.json` 'user'. Never rounded unless asked.
4. Build: edl `lyrics` entries (`word, t_on, t_off, syllables, style pop|slam|slide, pos, height, color, behind, mode normal|difference|neon, outline, rgb, font`), or `scramble_text` + `composite_title` for a melody-run title.
5. Behind-subject text needs a slot `mask` (guides/masking-roto.md).
5b. v4 moves (playbook section 2): `text_window` = word as a window onto the footage, letters on syllables, blur in, glitch out on the next hit; `stack` = stacked neon words in mixed sizes/colours, one per syllable; lyrics entry `quad` = word in perspective on a wall/floor/sign; countdown words = outline + glow, one per pickup.
6. Position: `python3 -I scripts/text_place.py clip.mp4 --t0 A --t1 B --word W --height H [--mask m.npy] [--behind] [--vertical]` scores rule-of-thirds boxes over the whole hold (detail, motion, subject, face zone) and returns `pos` + colour advice; it says when a frame has no clean area.
7. Test stills at each word; check width <= 85% of the frame and contrast.

## Functions
`kinetic_word`, `composite_text`, `text_mask`, `place`, `drip_text_mask`, `scramble_text`, `composite_title`, `glyph`, `word_boxes`, `fit_height`, `footage_text`, `kinetic_stack`, `perspective_text`.

## Rules
- Text only where asked. Readable: fully formed >= 1 s before a transition (titles); lyric words may be shorter but must land on the syllable.
- Solid fill + outline + shadow for numbers and titles on busy frames; difference blend only for short impact words.
- Light backgrounds: dark text + shadow. Inside safe zones for the platform (load a house-style skill if present).

## Copy plan (before any text is built)
List every text item with: purpose (title / handle / voice-line translation / supplied quote / chapter card / number / kanji accent), its music cue, font role, position (text_place) and motion. No purpose = no text. Never song lyrics (lint X-02).
## Text motion (v1.4.0)
Entrance: scale-pop 115% -> 100% + blur 10 -> 0 px over ~4 frames on the vocal onset (`snap_glide`); exit on the next snare (slide along the camera's direction or a fast fade). Text rides the camera with a 1-2 frame lag (follow-through, `Rig.lagged`), so it feels attached to the shot, not pasted.

## Audio-synced type + tag (v1.5.0)
- Reactive type without rebuilding the engine: draw words onto a copy, diff = text layer, transform per frame (beat pulse 1.8%, onset jolt 2.2% + roll, 6 px red/gold edge split, voice-envelope lift).
- Creator tag: stamped on the outro's strongest tail note, kept to the end (~5 s); tag-only after the music fades [L:B-01].

## Font roulette (v1.9.0)
One held or repeated word (a voice line, a title word, our own word; never song lyrics) can cycle fonts: lyrics/stack item `"fonts":["a.ttf","b.otf",...]`, `"font_every":2` (frames). Keep size and position fixed so the word is the anchor while the picture changes; offset the font clock 1 f from picture cuts; <= ~2 s [L:F-01]. Start/stop it on the `hold`/`repeat` figure from `music_features.py`. Thin scripts are unreadable on phones: mix weights, avoid hairlines.

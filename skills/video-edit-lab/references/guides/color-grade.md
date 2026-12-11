<!-- Topic guide of the Video Edit Lab skill (color-grade). Scripts: ../../scripts/. Catalog: ../techniques.md. Where to use what: ../playbook.md. Lessons go in ../learnings.md only. -->

# Colour grading

**Covers:** Plans and applies colour for music edits: chapter grades, audio-reactive grade (bass saturation, hit exposure pumps, snare cool snaps, bass-dropout drains), gradient maps and duotones, colour flips on accents, glow/bloom, hue isolation. Use for "color grade", "colour", "duotone", "gradient map", "make it pop", "color flips".


## Steps
1. One base palette or chapter grades that change only at phrase starts (`grade`: teal_orange, warm_faded, red_black, mono_pop, cold).
2. Audio-reactive grade from envelopes (`audio_grade`): saturation 1+0.22(bass-0.35), contrast +0.10 bass, exposure +9% on attacks, cool snap on snares, drain to ~0.12 saturation as the bass sinks.
3. Accent looks for hype/vocal edits: `gradient_map` with `PALETTES` (neon_pink, cyan_red, purple_blue, red_mono, cyan_mono, fire); `colour_flip` per accent (edl `flip_on_accents`); slot `look: {"gradient": name}`.
4. Glow with bass (`glow`), colour pop with masks (`hue_mask` / mask + grade).
4b. v4 colour chapters: slot `chapter: {"name":..., "amount":0.5-0.8}` with blue_pool (calm/night), warm_city (romance), red_chapter (violence/stop), magenta_red (accent duotone), false_colour (single hit frames), pastel_end (resolution). One chapter per section, switched on phrase starts. `texture.bloom` 0.3-0.4 for the clean pro look; grain 0.5, no dust unless the brief is gritty.
4c. `keep_hue_fade` (edl `glow_fade`): everything sinks to black except one colour family or the eye mask; use on the last note before a silence.
5. Check stills from every chapter side by side for consistency.

## Rules
- Short hype edits: discrete looks per accent beat constant brightness pulsing.
- Keep skin/key colours readable; don't grade away a story beat.

## Theme + finishing grade (v1.5.0)
- Grade to the theme bible (<= 4 colours). Hue-target off-theme source colours: blues sat -50% / value -30% toward ink-navy, lilac -> rose, pure ink for wide shots with stray fringes.
- Earned colour: print (ink/halftone) on dropouts/vacuums, full colour on the hit.
- Music-reactive finish: S-curve 0.20 + 0.14 x sub, vibrance 1.20, warm halation 0.16, chapter lean. Compare before/after side by side; a timid grade is invisible.
- Brightness pops only on real hits.

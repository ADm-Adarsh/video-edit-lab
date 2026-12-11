# Effects: trigger, default strength, fx.py function

Strengths are for 1920x1080 at 60 fps and tuned to read as **assertive**. Scale down for calm sections with a section gain (for example 0.35 in emotional holds, 0.25 in breaks, 0 in the intro).

| Effect | Musical trigger | Defaults | fx.py |
|---|---|---|---|
| Spring zoom punch | 808 attacks (strength-scaled), cut points in rolls | A = 0.075 x strength^1.6, f 5.5 Hz, decay 0.075 s, 2-frame rise | `spring_track` |
| Spring shake + rotation | Snares; heavy on drops | heavy 50-70 px, 1.6 deg; normal 30-40 px, 0.9 deg; f 13 Hz, decay 0.085 s | `shake_track` |
| Micro shake | Every 16th of a snare roll | 12 px, 0.35 deg, 16 Hz, decay 0.045 s | `shake_track` |
| Bass rumble | Bass > 0.3 | about 3.5 px x (bass-0.3), smooth noise | (noise x bass) |
| RGB split | Bass, punches, builds, snaps | 0.5-16 px; more on dives and re-lands | `transform_rgb_split` |
| Camera motion blur | Our own shake/zoom speed | line blur 0.45 x px/frame (> 2.5 px); zoom blur on fast zoom | `directional_blur`, `zoom_blur` |
| Whip-pan | Cuts between fast shots in the groove | 6 frames in, peak on the cut (about 100 px), 6 out; direction = motion across the cut | `whip_frames` |
| Echo trail | Landings (about 22 frames), re-lands (12), whips, roll cuts | lighten max of the previous 6 frames, weight 0.95, decay 0.78 | `echo` |
| Negative impact | Drop and phrase landings only | 2 frames: inverted hi-contrast B&W, then B&W | `negative_frame` |
| Kick-roll look | Every kick of a kick roll | f0 shutter x0.12, f1 negative blend (alternate kicks), colour flip (orange/blue/green/magenta), glitch every 3rd; plus 22 px alternating shake and a small zoom tick | `kick_roll_look` |
| Glitch | Fill-bar cuts, some roll kicks | slice shifts 30-140 px, RGB roll 18 px, 2 frames | `glitch` |
| Strobe / flicker | Last beat of snare rolls (16ths) | B&W or black/white alternation | `strobe_bw` |
| Re-land zoom-through | First downbeat after a kick roll | incoming shot springs from about 128%, plus echo, RGB burst, flare | `spring` |
| 808 dive | Dive attack to the next roll or downbeat | paper-cut (below) or camera fall (zoom out 2-6%, roll 1-3 deg, colour drain) | `papercut_*` |
| Paper-cut | 808 dives (about 0.38 s or more), a showcase moment | freeze-frame cutout, torn border 22 px + 14 px noise, drop shadow; fills the screen then sinks/shrinks/tilts with the bass; background panel swaps on the half-beat; flies off on the next kick or downbeat | `papercut_assets/over/dive_pose/flyoff`, `panel` |
| Audio-reactive grade | 808 envelope, attacks, snares, bass dropouts | saturation 1+0.22(bass-0.35); contrast +0.10 bass; exposure +9% on attacks; cool snap on snares; drain to about 0.12 saturation as the bass sinks | `audio_grade` |
| Chapter grades | Phrase starts | teal_orange, warm_faded, red_black, mono_pop (B&W + orange), cold | `grade` |
| Glow | Bass and kicks | intensity 0.07+0.38 x bass (+ punches) | `glow` |
| Light leaks | Builds | screen, 0.65 x build amount | `light_leak` |
| Lens flare | Landings (1.3), strong 808s (0.4), re-lands (0.6), melody turns (0.5); scaled by melody level | anamorphic streak + glow + 3 ghosts at the brightest point; can track a coloured object | `lens_flare`, `brightest_point` |
| Halftone | Impact bursts (0.42 decaying over 9 frames); calm sections pulse with bass (0.1-0.2) | dots sized by darkness | `halftone_overlay` |
| Speed lines | Landings, ends of rolls | screen 0.75 for 4 frames | `speed_lines` |
| Speed ramps | Builds 100 -> 200%; impacts 200% (4 frames) -> 25%; intro 75 -> 160% | knot tables | `speed_table` |
| Posterize 12 fps | Build bar | hold every 5th frame | (frame index) |
| Stutter | Kick rolls without a showcase | hold the frame at each kick, +10% flash | (frame index) |
| Letterbox | Emotional holds, ending | 2.39:1 bars over 12 frames | `letterbox` |
| Masked colour pop | Hero shot after an impact | character in colour, background red-black | masks + `grade` |
| Title behind character | Hero/title shot | dark bold text behind the masked character | `glyph`, masks |
| Barn doors + masked characters | Opening (pause -> lift bar -> drop) | doors creep during the pause, accelerate through the lift, fully open 1 frame before the drop; seam glow; characters masked on top with rim light | `barn_doors`, masks |
| Scramble title | Melody run before the drop | scramble from about 0.3 s before the run; lock one letter per note (16ths); finished at least 1 s before the transition; behind the characters; DIFFERENCE blend over them; orange outline with glow pulsing on bass; fly out over the last 6 frames | `scramble_text`, `composite_title`, `fit_height` |
| Grain / dust / vignette | Always | grain 5.5 + 3 x hats; vignette 0.30 + 0.12 x bass | `grain`, `dust`, `vignette` |
| Break ending | Final break | cold desaturated slow motion, long fading echo, letterbox closing, heat glow on a key colour, fade to black over the last 1 s | combine |

## Ideas not yet used (try when they fit a cue)
Motion tile / mirror edges for spins and slides; turbulent displace on the biggest hits; line-art impact frames (edge-extracted); masked deep glow on eyes and weapons; 2.5D perspective tilts; a synthesised SFX layer (whooshes, impacts); camcorder/REC overlays; kinetic lyrics when a track has vocals.

## v2/v3 effects (defaults; topic guide in techniques.md)
| Effect | Trigger | Defaults | fx.py |
|---|---|---|---|
| Neon outline, recolour per accent | Vocal accents, hero shots | width 6, glow 14, colours cycle cyan/green/red | `neon_outline`, edl `outline` |
| Neon edges | Accent shots | Canny 60/140, glow 4+12 px, plate darkened to 35%, temporal smoothing 0.5 | `neon_edges` |
| Rim light / eye glow | Hero holds, stares | rim 10 px from upper-left; eye radius 18 | `rim_light`, `eye_glow` |
| Gradient map / colour flip | Accents | palettes neon_pink, cyan_red, purple_blue, red_mono, cyan_mono, fire | `gradient_map`, `colour_flip` |
| Impact frame | Biggest hit per phrase | 2-3 frames, ink or red | `impact_frame` |
| Light burst | Word hits, accents | 6-10 frames, x / circle_x / rays, screen blend | `light_burst` |
| Split bands | Accent triplets | 3 bands, 8-12 frames | `split_bands` |
| Torn wipe | Section change | 10-14 frames, -30 deg, white paper edge 10 px | `torn_wipe` |
| Card flip | Reveal | 14-20 frames, tilt 25 deg, card 62% | `card_flip` |
| Spin | Spins | 0.5 turn over 10-14 frames + mirror edges | `spin_transition` |
| Dissolve / dip / zoom transition | Calm cuts ("slight" transitions) | 8-20 frames; zoom peak 0.35 | `dissolve`, `dip`, `zoom_transition` |
| Iris wipe | Playful reveals | 12-18 frames, feather 6 | `iris_wipe` |
| Jitter (trickster) / wiggle / flicker | Glitchy holds / calm holds / film | jitter 6 px 0.6 deg hold 2; wiggle 2 Hz 8 px; flicker 0.25 | `jitter_track`, `wiggle`, `flicker`, `apply_shake` |
| Turbulent displace | Biggest hits | amount 12-30 px, scale 60 | `turbulent_displace` |
| True motion blur | Fast action | amount 0.5, 6 samples (slow: about 2x render time) | `true_motion_blur` |
| Bokeh / splatter / scanlines / paper texture | Holds / horror / retro / collage | see function defaults | `bokeh_layer`, `splatter_bg`, `scanlines`, `paper_texture` |
| Scribbles, draw-on, stencils | Vocal hits, frame dressing | 6 strokes; draw over 6-10 frames | `scribble_strokes`, `draw_on`, `stencil_ornament` |
| Kinetic lyric | Each sung word | pop/slam/slide; per syllable; behind subject when a mask exists | `kinetic_word`, `composite_text`, edl `lyrics` |
| SFX layer | Landings, transitions, pre-drop, rolls | gain 0.35, duck 0.25 | `sfx_*`, `mix_sfx`, edl `sfx` |

## Mood scaling (from the creative read; multiplies the section gain)
| Section mood (playbook section 6) | Multiplier | Lean on | Ease off |
|---|---|---|---|
| Aggressive / menacing | 1.0 | negatives, impact frames, shakes, zoom-throughs | flares, bokeh |
| Euphoric / playful | 0.8 | flares, light bursts, colour flips, bouncy springs | drains, negatives |
| Tense / urgent | 0.7, rising | flicker, micro shakes, strobes at the peak | long echoes |
| Laid-back / groovy | 0.5 | smooth zooms, colour chapters, glow | glitch, strobes |
| Brooding / mysterious | 0.4 | glow fade, luma hide, single-hue accents | busy overlays |
| Warm / nostalgic / dreamy | 0.4 | light leaks, bloom, grain, dissolves | shakes, negatives |
| Melancholic / intimate | 0.3 | eye glow, slow echo, soft bloom | RGB split, flashes, shakes |
Density preferences (e.g. many change points on onsets) still apply; the mood decides how hard each change hits and which family it comes from.

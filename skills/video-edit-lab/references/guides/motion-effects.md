<!-- Topic guide of the Video Edit Lab skill (motion-effects). Scripts: ../../scripts/. Catalog: ../techniques.md. Where to use what: ../playbook.md. Lessons go in ../learnings.md only. -->

# Motion and impact effects

**Covers:** Adds motion and impact effects synced to music: spring shakes, micro shakes, trickster jitter, wiggle, zoom punches and heavy zooms, overshoot curves, echo trails, true motion blur (RSMB-like), RGB split, mirror edges, impact frames, negative frames, strobes, glitches, turbulent displace, speed lines, 2.5D parallax. Use for "shake", "zoom", "impact", "echo", "motion blur", "RSMB", "RGB split", "glitch", "turbs", "overshoot".


## Pick by cue (defaults in `references/effects.md`)
| Cue | Effect | fx |
|---|---|---|
| 808 attack | spring zoom punch (strength-scaled) | `spring_track` |
| Snare | directional spring shake + rotation | `shake_track` |
| Drop / landing | heavy shake, negative 2 frames, long echo, speed lines, impact frame | `shake_track`, `negative_frame`, `echo`, `speed_lines`, `impact_frame` |
| Snare-roll 16ths | micro shake | `shake_track` (short) |
| Kick roll | kick-roll look per kick (shutter, negative, flip, glitch) | `kick_roll_look` |
| Glitchy hold / roll ("tricksters", unconfirmed) | stepped random jitter + flicker | `jitter_track`, `flicker`, `apply_shake` |
| Calm hold | handheld wiggle | `wiggle`, `apply_shake` |
| Bass | RGB split, rumble | `transform_rgb_split` |
| Biggest hit per phrase | turbulent displace | `turbulent_displace` |
| Fast action / own camera moves | motion blur | `directional_blur`, `zoom_blur`, `true_motion_blur` (slow) |
| Spins/slides | mirror edges (no black borders) | `mirror_edges` |
| Fill cuts | glitch, strobe | `glitch`, `strobe_bw` |

## Rules
- Use spring/overshoot curves for every zoom and shake; plain decays look pasted.
- Assertive AND on cue; scale by section gain (intro 0, emotional 0.35, break 0.25).
- After a big impact, give a clean beat. Don't stack every effect on every hit.
- `true_motion_blur` roughly doubles render time; use it on selected slots only.

## v4 additions (see ../playbook.md)
- `rotational_blur`, `spin_whip`: spin transitions on section changes after a fill.
- `kaleidoscope` (edl `look.kaleido`): 0.2-0.5 s on a hat-roll fill.
- `radial_burst`, `light_cross` (edl `bursts`): hits on close-ups; build peaks with a flash.
- `neon_path` with `electric` (edl `neon_paths`): energy/lightning line along a straight edge (ground, blade, barrel); points by hand.

## v5 (fx_lab)
Motion-driven transitions and looks: `slide_push` (motion tile + overshoot), `crash_zoom` (S-curve), `pendulum_swing`, `bulge_cut`/`bulge`, `twirl`, `slit_stretch`, `shockwave`, `depth_parallax`, `time_displace`. See `../fx-library.md`.

## v1.4.0
Camera moves, bridges across cuts, recoil hits, velocity ramps and blur-from-speed now come from `scripts/motion.py` (guides/motion-graphs.md). Springs here stay for shakes and 808 punches.

<!-- Topic guide of the Video Edit Lab skill (motion-graphs, v1.4.0). Code: ../../scripts/motion.py. Curves: ../../presets/curves.json. Where: ../playbook.md section 13. Lessons go in ../learnings.md (topic 11). -->

# Motion graphs: camera, transitions and velocity (the After Effects graph-editor feel)

**Covers:** How things move: the speed graph of every cut, camera drift and moves, impact recoils, velocity (Twixtor-style) ramps, motion blur, and the motion report. Use for "transitions feel flat", "smooth but fast transition", "graph editor", "speed ramp", "velocity edit", "easing", "momentum", "snap", or whenever an edl is built (`"motion":"v2"`).

## Two graphs
- **Value graph** = where a property is (scale, position, rotation, yaw). Steep = fast, flat = floating.
- **Speed graph** = how fast it changes. A flat edit has a flat speed graph: no wind-up before the cut, a reset at the cut, the same symmetric curve every time.
- The target per cut: **one spike centred on the cut**: the outgoing shot is sucked into the cut (Expo-In / `suction`), speed peaks on the cut frame, the incoming shot snaps in and glides to a settle (`razor_snap` / `snap_glide`). Exit speed of A = entry speed of B (motion.py matches it frame-exactly), so the seam hides inside the blur.

## Curve vocabulary (`presets/curves.json`; cubic-bezier like CSS/AE)
| Curve | Handles | Speed shape | Use |
|---|---|---|---|
| `snap_glide` | 0.05, 0.90, 0.15, 1.00 | peak on frame 1, long flat tail | incoming arrivals, text impacts, whip landings |
| `razor_snap` | 0.02, 0.98, 0.08, 1.00 | steeper still | sharp transients (trap kick, rimshot, clang) |
| `suction` | 0.85, 0.00, 0.95, 0.10 | flat, then a rocket spike | outgoing wind-up into a snare/drop |
| `riser_in` | 0.80, 0.00, 1.00, 0.20 | mirrors a swelling riser | builds that peak where the riser hits or cuts to silence |
| `seam_bridge` | 0.90, 0.00, 0.10, 1.00 | one bell centred on the cut | graphic transitions centred on a cut (v2 default `ease`) |
| `recoil` | 0.22, 1.35, 0.36, 1.00 | overshoot, snap back | heavy 808s, clashes, punches inside a shot |
| `long_glide` | 0.10, 0.85, 0.20, 1.00 | 24-48 frame tail | reverb tails, held vocals, melodic sustain |
| `sine_drift` | 0.45, 0.00, 0.55, 1.00 | gentle | drift on holds, calm moves |
| `expo_out`, `expo_in`, `expo_in_out`, `overshoot_pop` | AE/CSS standards | | pop/J-pop bounce = overshoot_pop |
Never linear on a visible move. Shakes and punches keep the spring tracks.

## Audio sets the handles (automatic in `motion.py plan`)
- **Attack** (onset -> peak, from the 1 ms envelope): sharper = steeper arrival, interpolated from `snap_glide` (60 ms) to `razor_snap` (10 ms).
- **Decay** (peak -> -12 dB): settle length `fi` = 0.8 x decay, 6-48 frames. Dry phonk bass = 6-10 frames; reverb/sustain = 24-48 (`long_glide`).
- **Sub-bass:** scale breathes with the bass (render_edit already adds it; `Rig.bass()` for job renderers). Motion blur = |speed| (shakes > 7 px/frame, 0.8 x v, <= 32 px; bridges 0.35 x v up to 110 px).

## Bridge kinds (slot `"bridge"` = the cut INTO this slot)
| Kind | What moves | Use |
|---|---|---|
| `push` | pan in `dir` (+ slight yaw), auto zoom headroom (no mirrored doubles) | groove cuts; dir = subject vector (clip_profile) |
| `punch` | zoom in on A, B lands zoomed and glides out | drops, phrase landings: the hit is ON the cut |
| `zoom` | zoom-through: A pushes in, B arrives wider and settles | riser peaks, push-ins ending on a face |
| `whip` | 2.2x pan + stronger yaw, big smear | fills, whips in the footage, fast changes |
| `swing` | perspective yaw across the cut | melody turns, dreamy/ melancholic phrases |
| `spin` | roll + small zoom | rolls in the footage, section change after a fill |
| `none` | nothing (hard cut) | next to black slots, mute gaps |
Params: `dir`, `fo` (outgoing frames), `fi` (settle frames), `amp` (fraction of width; 0.10-0.15 push), `out`/`in` (curve names or handles), `yaw` (deg). Defaults come from the mood family (`presets/curves.json` families) via the style profile.

## Steps
1. `style_profile.py` picks the mood family (music) and persona tweaks (wobble, overshoot): music sets timing, character sets texture.
2. Write the edl with `"motion":"v2"`, `"motion_family"`, `"motion_defaults"` = profile.motion. Mark landings in `phrases`; give slots a `vector` when clip_profile shows a clear direction.
3. `python3 -I scripts/motion.py plan edl.json --map map/ --profile style_profile.json` fills every missing `bridge` (Graph Definition: kind, curves, fo/fi, why from attack/decay). Put the summary in the storyboard, not every row; override only where playbook 13 says so.
4. Hits inside shots: slot `"hits":[[t, amp, "recoil"]]`. Velocity ramps (>= 48 fps sources only): slot `"ramp":{"hit":t,"avail":seconds_of_source}`: 3.5x into the hit, 0.32x on the transient (2-3 frames), eased drift to 0.85x (`"chain":true` re-ramps to 3.5x in the last 6 frames into a whip). The solver fits it to `avail`; run window_check on the printed source length.
5. Render; then `python3 -I scripts/motion.py check render.mp4 --edl edl.json --out qa/`: **stillness ratio** (drops < 0.10, calm < 0.25), **speed around cuts** (should rise into the cut and decay after), **wind-up ratio** (pre-cut speed / median; YUTA v3 baseline had none), **peak offset** (0 to -1 frames), **frozen runs** (none unless planned), `speed_graph.png`.

## Rules
- Two-shot transitions stay centred on the cut; in v2 the incoming clip plays live before the cut (pre-roll: window_check must start (frames/2+1)/fps before its t0). Never start a two-shot transition ON a landing.
- Velocity ramps only on >= 48 fps footage; 24/30 fps clips get the camera graph instead.
- Drift zoom <= 4%, parallax <= 3% (learnings). Stoic personas: drift ~1 px, no wobble; chaotic: 4 px + recoil.
- Job renderers (custom scripts) import `motion.Rig` and call `Rig.apply()` after their transition step, so they get the same bridges.
- Mood still sets how much: melancholic edits use `zoom`/`swing` with long glides, not pushes.

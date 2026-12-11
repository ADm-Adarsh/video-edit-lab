<!-- Topic guide of the Video Edit Lab skill (papercut-collage). Scripts: ../../scripts/. Catalog: ../techniques.md. Where to use what: ../playbook.md. Lessons go in ../learnings.md only. -->

# Paper-cut and collage

**Covers:** Builds paper-cut, collage and hand-made graphic looks synced to music: paper-cut cutouts with torn borders and shadows, panels, paper texture, torn wipes, stop-motion cutouts, layered parallax collage, stencils/ornaments, scribbles and doodles, line art, halftone cutouts. Use for "paper cut", "collage", "cutout", "stencil", "scribble", "doodle", "scrapbook", "line art".


## Techniques
| Technique | Cue | Build |
|---|---|---|
| Paper-cut cutout | 808 dive (>= ~0.38 s), showcase | freeze frame + mask -> `papercut_assets` -> `papercut_over` with `papercut_dive_pose`, `papercut_flyoff`; edl `papercuts` |
| Panels behind | swap on half-beats | `panel` (orange_dots, speed_lines, ...) |
| Paper texture | collage background, print look | `paper_texture`; `blend(base, tex, "multiply", 0.5)` |
| Torn wipe | sections | `torn_wipe` |
| Stop-motion cutout | cutout moves on 12s | `posterize_time` on the pose index + `place` |
| Layered collage / parallax | intros, chorus | 2-4 `papercut_over` layers moving at different speeds |
| Stencil ornaments | accents, frame dressing | `stencil_ornament` |
| Scribbles / draw-on | vocal hits, rhythm | `scribble_strokes` + `draw_on` (6-10 frames) |
| Line art | impacts, accents | `line_art`, `impact_frame` |
| Halftone cutout | comic look | `halftone_dots` inside the cutout mask |

## Rules
- A showcase must be long and prominent enough to notice (it failed on a short kick roll before).
- Cutouts need clean masks (guides/masking-roto.md); torn border 22 px + 14 px noise, drop shadow.
- Don't cover a key story frame with a cutout.

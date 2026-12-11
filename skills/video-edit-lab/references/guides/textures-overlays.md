<!-- Topic guide of the Video Edit Lab skill (textures-overlays). Scripts: ../../scripts/. Catalog: ../techniques.md. Where to use what: ../playbook.md. Lessons go in ../learnings.md only. -->

# Textures and overlays

**Covers:** Adds textures and overlays to music edits: film grain, dust, vignette, halftone, lens flares, bokeh, light leaks, scanlines/VHS/CRT, splatter, paper texture, pixel sort, overlay packs, and blending modes (screen, add, multiply, overlay, difference, lighten, darken, softlight). Use for "grain", "halftone", "lens flare", "bokeh", "light leak", "overlay", "texture", "blend mode", "VHS".


## Pick by cue
| Cue | Texture | fx |
|---|---|---|
| Always | grain (hats drive amount), dust, vignette (breathes with bass) | `grain`, `dust`, `vignette` |
| Impacts / calm bass pulse | halftone | `halftone_overlay` |
| Landings, melody turns | lens flare at the brightest point | `lens_flare`, `brightest_point` |
| Emotional holds | bokeh | `bokeh_layer` |
| Builds | light leaks | `light_leak` |
| Retro section | scanlines + glitch + RGB | `scanlines`, `glitch`, `transform_rgb_split` |
| Horror/blood words | splatter | `splatter_bg` |
| Collage | paper texture | `paper_texture` |
| User overlay packs | screen/add for light, multiply for dirt, alpha for PNG/MOV | `blend`, alpha |

Pixel sort (recipe): per row, sort pixels whose luma is above a threshold by luma (numpy argsort on the run); use for 2-4 frames on a fill.

## Rules
- Overlays are generated, not plugin-grade; say so when a user expects a specific pack.
- Light overlays use screen/add; dark textures use multiply; difference for graphic accents only.

## v4: clean vs gritty
The edl `texture` block controls the always-on layer: `{"grain":0.5,"dust":false,"bloom":0.35,"vignette":1.0}` is the clean, luminous pro look (default for hype/romance anime edits); `grain` 1.0 + `dust` true for gritty/retro briefs. `whiteout` gives a fade to white through a coloured light leak for intro phrase ends.

## v5 (fx_lab)
Texture looks: `vhs`, `crt`, `film_frame` (only when asked), `ascii`, `smoke`, `caustics`, `heat_haze`, `cel_bands`, `paint_smear`, `prism_edges`, `tilt_shift`, `color_isolate`, `hud` (only when asked). Use as section chapters or single-accent flashes. See `../fx-library.md`.

<!-- Topic guide of the Video Edit Lab skill (masking-roto). Scripts: ../../scripts/. Catalog: ../techniques.md. Where to use what: ../playbook.md. Lessons go in ../learnings.md only. -->

# Masking and rotoscoping

**Covers:** Builds masks and everything that depends on them in music edits: hand rotoscoping (polygon -> grabCut -> optical-flow propagation), text behind subject, neon outlines recoloured per beat, rim light, eye glow, background replacement, colour pop, letterbox break-out, chroma key, alpha overlays. Use for "mask", "roto", "rotoscope", "outline", "neon outline", "cut out the character", "replace background", "chroma key", "alpha".


## Steps (no AI segmentation here)
1. Pick slow, clean shots (footage catalog). Freeze the exact frame you'll mask.
2. `grid_overlay` the frame, trace a polygon from the grid, `refine_mask` (grabCut; cut holes for sky/smoke between limbs).
3. Moving shots: `propagate_masks` (optical flow) from a key mask; re-key every ~15-20 frames on fast motion. Save as `.npy` sequences.
4. Zoom-check leaks/halos on gridded crops at the first, middle and last frame.
5. Use: slot `mask` + `mask_t0`, then `outline` (recolours on accents), `rim`, `bg` (splatter or colour), `pop`, or text `behind`.

## Functions
`refine_mask`, `propagate_masks`, `grid_overlay`, `neon_outline`, `neon_edges`, `rim_light`, `eye_glow`, `splatter_bg`, `chroma_key`, `blend`.
Alpha overlays: read RGBA (`cv2.imread(p, cv2.IMREAD_UNCHANGED)` or ffmpeg `-pix_fmt rgba`), composite with the alpha channel.
Letterbox break-out (9:16 band edits): composite the masked subject after `to_canvas` so it crosses the bars.

## Rules
- Image and mask must come from the same frame.
- Say honestly that masks are hand-traced, not AI roto; avoid masks on fast, smeary action.

## v4 additions
- Eyes without masks: `hue_blobs(img, iris_colour)` finds the iris blobs per frame (edl `eyes.auto` + `region`); falls back to the last found points. Hand `pts` when the iris isn't saturated.
- `silhouette`: white-on-black from a mask, or an Otsu brightness key for dark subjects on bright backgrounds (letterbox bars are excluded).
- Neon line along a character: hand-placed `neon_paths` points following the edge on slow shots (cheaper than a full mask).

## v1.5.0 additions
- Graded anime: per-shot colour keys (hue/sat/value + region limits) beat grabCut-from-box (it swallows sky/fire). QA on green, 4 frames per shot.
- Start a cutout when the hit flash clears (hit + 8 f), never through it.
- Manga panel cutout: white bg = large/edge-touching white components + traced outline; full-body frames scale cleanly.
- Skip close-ups, motion-blurred and tiny figures. Composite in-frame (behind the title, edge light + glow), never sticker style. Fast roulettes stay plain.

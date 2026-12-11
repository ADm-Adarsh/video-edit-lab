<!-- Topic guide of the Video Edit Lab skill (transitions). Scripts: ../../scripts/. Catalog: ../techniques.md. Where to use what: ../playbook.md. Lessons go in ../learnings.md only. -->

# Transitions

**Covers:** Chooses and builds transitions synced to music: hard cuts, whip pans, zoom-through, slight/smooth transitions (dissolve, dip, zoom), flash, glitch, light-streak bursts, split bands, torn-paper wipes, card flips, spins, iris/shape wipes, mask transitions. Use for "transition", "smooth transition", "whip", "wipe", "zoom transition", or when planning cuts.


## Pick by cue
| Cue | Transition | fx / edl |
|---|---|---|
| Pulse in a groove | hard cut (1 frame early) | default |
| Groove cut with motion | whip pan, direction = motion | `whip_frames`, `directional_blur` |
| Re-land after a roll | zoom-through from ~128% + echo + RGB | `spring`, automatic re-land cue |
| Drop / phrase landing | flash or negative 2 frames | `negative_frame`, `in: flash` |
| Fill / hat roll | glitch cut | `glitch`, `in: glitch` |
| Vocal word / accent | light-streak X or circle burst | `light_burst`, `in: light_burst` |
| Accent triplet / character intro | 3-band split | `split_bands`, `in: split_bands` |
| Section change, dive | torn-paper wipe | `torn_wipe`, `in: torn_wipe` |
| Reveal / title card | 3D card flip | `card_flip`, `in: card_flip` |
| Spin in footage | spin + mirror edges | `spin_transition`, `in: spin` |
| Calm / emotional cut ("slight") | dissolve, dip, smooth zoom | `dissolve`, `dip`, `zoom_transition`; `in: dissolve / dip / zoom` |
| Playful reveal | circle/star iris | `iris_wipe`; `in: iris` (shape, center) |
| Hero entrance | mask transition: next shot behind the masked subject | masks (guides/masking-roto.md) |
| Mute gap between chops | black slot on the exact frames | `"src":"black","exact":true` |
| Entry after silence, calm (high-key shot) | brightness reveal (brightest first) | `luma_reveal`; `in: luma_reveal` (+`from_prev`) |
| Phrase end before a pause | brightness hide (darkest first) into black | `luma_hide`; slot `out: luma_hide` |
| Section change after a fill | spin whip with rotational blur | `spin_whip`; `in: spin_whip` (`deg`) |
| Intro phrase end | white-out through a coloured leak | `whiteout`; `in: whiteout` (`color`) |
| Build peak / flash in footage | light-streak cross + ring | `light_cross`; `in: light_cross` or top-level `bursts` |
| Hit on a close-up | radial light burst | `radial_burst`; `in: radial_burst` or `bursts` kind radial |
| Accent run, montage | 3D panel wall (panels pop on accents) | `panel_wall`; slot `panel_wall` |

edl: `"in": {"type": ..., "frames": 8, "kind": "x"}` on the incoming slot. Two-shot transitions (split_bands, torn_wipe, spin, dissolve, dip, zoom, iris) read the previous slot past its end for `frames` frames: extend that slot's `window_check` by the same amount. New transition types: add a branch in render_edit's transition block calling the fx function with k = frame/frames.

## Rules
- Long enough to see: showcase transitions >= ~0.4 s on heavy moments; accents 6-10 frames; hard-hit transitions 2-3 frames.
- Don't repeat the same graphic transition twice in a row; one showcase type per section.
- Pair transitions with an SFX (guides/sfx-design.md) when the SFX layer is on.
- Brightness reveals need high-key shots; on dark shots use a neon line or light burst instead. Leave a panel wall with a hard cut, `luma_hide` or `whiteout` (other two-shot transitions read the wall slot's base clip).
- Which transition per section and footage: `../playbook.md`.

## Pick by motivation (creative read)
Before the cue table, ask what motivates the join: a **sound** (playbook section 7: crack -> hard cut, pad -> dissolve, riser -> ramp, tail -> L-cut or echo, stab -> glitch) or a **camera move** (section 8: pan -> whip in the same direction, roll -> spin whip, push-in -> zoom-through, matching shape/action/colour -> match cut). If neither, hard cut.
| Technique | When | How here |
|---|---|---|
| Vector cut | Flow: continue screen direction; impact: collide directions | `clip_profile.py` subject_vector / camera, then pick the next slot |
| Match cut (shape, action, colour) | Melody turn, section change, joining two places | Find pairs on the vectors sheet (same position/shape/colour); hard cut or 4-6 frame dissolve on the matched frame |
| J-cut / L-cut | A voice line or ambience leads into or trails out of a shot | Place the voice clip 0.2-0.6 s before (J) or after (L) the picture cut in the sfx/voice events |
| Speed-ramp transition | Into a hit (fast -> slow on impact) or out of a held word (slow -> fast into the next section) | `speed` knots on the two slots around the cut |
- One motivation per transition, written in the storyboard's Why column.
- Mood sets the family (playbook section 6): melancholic edits rarely need glitch; aggressive ones rarely need dissolves on hits.

## v5 (fx_lab)
23 new transition types (`slide_push`, `crash_zoom`, `pendulum_swing`, `pre_reveal`, `silhouette_fill`, `eye_dive`, `path_wipe`, `ghost_trail`, `page_curl`, `bulge_cut`, `liquid_morph`, `twirl`, `kaleido_cut`, `slit_stretch`, `datamosh`, `pixel_sort`, `vhs_roll`, `halation_burn`, `luma_fade`, `shatter`, `pixelate`, `matte_wipe`, `fly_through`): purpose, cue, feel and tuning in `../fx-library.md`; quick picks in `../playbook.md` section 12. Test: `python3 -I scripts/fx_lab.py a.png b.png out/`.

## v1.4.0 motion graphs
With `"motion":"v2"` every cut also gets a camera **bridge** (push / punch / zoom / whip / swing / spin / none) that winds up into the cut and settles after it; graphic transitions ride on top, centred on the cut with the incoming clip live (no frozen half) and the `seam_bridge` curve by default (`"ease"` to change). Choosing: playbook section 13; how: guides/motion-graphs.md. Landings: punch, never a travel move; next to black: none.

## v1.5.0
- Vertical whips/pushes and zoom-outs reveal render_edit's mirrored border [L:MO-05]: use zooms that land from > 1x or punch-ins.
- Fast frame roulette: swaps on the chop's measured onsets, gaps > 9 f split evenly, 1/32 mid-swap only after T1/T2, last clip plays into the fade, new bgs slide in alternating sides with blur.
- Motion blur on zoom/push bridges; no cuts after the final hit.

## v1.9.0 (reference-learned)
`flash_in`, `window_reveal` (box / bands / strips / diagonal / chevron mosaic), `defocus_whip`, `silhouette_flash`, `inset_box` in fx_lab; when and how: `fx-library.md` 6b, signature-device picks: `playbook.md` 15. Each is a signature device: repeat one as a motif instead of mixing them.

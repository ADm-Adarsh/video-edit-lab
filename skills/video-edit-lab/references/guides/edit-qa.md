<!-- Topic guide of the Video Edit Lab skill (edit-qa). Scripts: ../../scripts/. Catalog: ../techniques.md. Where to use what: ../playbook.md. Lessons go in ../learnings.md only. -->

# Render, QA and delivery

**Covers:** Renders, quality-checks and delivers a music edit, then closes the learning loop: preview and full renders, ffprobe checks, continuity and luma audits, contact sheets, delivery encode and transfer, version naming, appending learnings and case studies. Use for "render it", "check the render", "deliver", "export", or at the end of every edit version.


## Steps
0. Gate: `python3 -I scripts/edl_lint.py edl.json [--lyrics ...]` -> 0 errors; WARNs fixed or justified in the storyboard Why.
1. `--test` stills at every cue type -> `--preview` (half-res) -> full render in the background (nohup, poll the log).
2. QA checklist in `references/qa-delivery.md`: ffprobe spec, plan audit (window_check 0 violations), output cut audit, luma scan, contact sheets at every key moment, masks/text checks, every effect maps to a storyboard cue.
3. Delivery encode (~6 Mbps, under ~25 MB), SendUserFile -> `file_uuid` -> `device_commit_files` to the user's folder, `<project>_vN_60fps.mp4`, never overwrite.
3b. Motion report: `python3 -I scripts/motion.py check render.mp4 --edl edl.json --out qa/` (stillness ratio, speed around cuts, wind-up ratio, peak offset, frozen runs, speed_graph.png). Compare with the previous version's report.
4. Reply: what changed, a time -> cue -> edit table, the motion report in one line, honest limits, ask for timestamped feedback.
5. Learning close-out: append lessons to `references/learnings.md` (local folder via the device bridge), add/update the case study, and update the owning sub-skill when a rule changes.

## Rules
- You can't watch or hear the render: QA is visual and metric. Say so.
- Version every render; keep the crf-17 master.

## Creative QA (from the storyboard and a 2 fps contact sheet)
- [ ] Every slot has a Why (cue + footage + mood); every transition names its sound or camera motivation.
- [ ] No unintended same-size cuts (MS -> MS, CU -> CU) outside planned jump-cut runs.
- [ ] Vector breaks only where planned (collisions on hits); otherwise screen direction flows.
- [ ] Each section's effect budget matches its mood row; at least one breathing stretch after the densest section.
- [ ] Vocal sections and story beats are not buried under effects.
- [ ] Fresh-recipe check: reused signature techniques from the last edits are justified; at least one hero moment is new.
- [ ] Coverage gaps and workarounds are listed in the reply.

## Motion QA (motion v2)
- [ ] Stillness ratio: drops < 0.10, calm sections < 0.25 (presets/user_adarsh.json).
- [ ] Speed rises into planned cuts and decays after (wind-up ratio well above 1; peak offset 0 to -1 frames).
- [ ] No frozen runs except planned freezes/black slots.
- [ ] No mirrored doubles at push/whip peaks (stills at cut -1..+2).

## Delivery gate (v1.5.0, every version incl. v1)
0. Time units: cues, features and gaps must all be in the same time base as the file you check (edit time for renders; `cues_master.py --offset` = music start in the edit).
1. `sync_audit.py video mix.wav qa/sync` -> >= 65% visual events on an onset (+-2 f), lag 0/+1 f; missed strong hits only on voice syllables.
2. `anomaly_scan.py video --cues cues.json --edl edl.json --gaps "a-b,..."` -> review each off-cue jump, freeze, stray flash, black frame, mirrored edge; fix real ones, list planned ones (gaps, strobe/roll frames, impact frames, roulette swaps) in the reply. Always pass `--from/--to` (body) and `--gaps`, or the intro floods it. Known false positives: repeating halftone plates read as mirrored edges. Since v1.9.0 it also reports `strobe` (>= 10 big changes/s) and `flash-risk` (>= 3 luma flips/s) windows longer than 2 s: shorten them or justify them (photosensitivity), and it reads the video's real fps. Blind spot: heavily blurred vertical whips (lint MO-05 prevents them).
   Gates are flags to review, not hard blocks; never hold a delivery only to chase a scan number.
3. `pace_report.py video --cues cues.json` -> fix or justify SLOW windows from the build to the last hit; BUSY windows only where intended.
4. Frame count after every pass (a pass that drops or adds a frame shifts sync).
5. Audio levels (v1.6.0): `audio_measure.py render.mp4 --check deliver` on the whole file (not a range: the end check reads the last 100 ms) -> integrated LUFS near -14 (+-2), true peak <= -1 dBTP, 0 clipped samples, end faded (last 100 ms under -30 dB). A flag to review, like the others; if you fix it, fix the mix (gain / limiter) and re-mux, never re-render picture for it.
Report the numbers in the delivery reply. Check the 3 frames after every zoom/whip cut for mirrored borders.

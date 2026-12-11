# Environment, render, QA, delivery

## Environment (check each time; it can change)
- Typically available: ffmpeg 6.x, OpenCV, numpy, scipy, PIL, matplotlib. Usually missing: librosa, torch, rembg, GPU. Package installs are often blocked; don't retry, use fx.py and the numpy methods.
- Fonts: Inter (incl. Display Black), Poppins, DejaVu. Check with `fc-list`.
- CPU render: about 0.2-0.45 s per frame at 1080p60 with the full effect stack (27 s takes 6-12 min). Run with `nohup ... > log &`, print every 60 frames, poll with sleep plus tail.
- The user's PC: device_request_folder_access -> device_list_dir -> device_stage_files. If staging fails, retry one file at a time. Re-stage if a file changed.
- References on YouTube: WebFetch is blocked; measure in the browser with in-page JS (rVFC frame stats + WebAudio analyser), short runs, 720p, 3 or fewer screenshots per batch.

## Render pipeline
- Use `scripts/render_edit.py` (edl.json + music map). `--test 200,400` writes stills (warms echo/motion state), `--preview` renders 960x540 at crf 23 (about 0.12 s per frame, 27 s in about 4 min), `--range a,b` renders a section. Full 1080p60 runs at about 0.3-0.45 s per frame.
- Per-segment ffmpeg raw decode (`-ss t0 -frames:v N -vf scale=1920:1080 -f rawvideo bgr24`), cache only the current and previous segments.
- Per-frame effects (fx.py), piped into `ffmpeg -f rawvideo ... -i - -i music_trim.wav -c:v libx264 -preset veryfast -crf 17 -pix_fmt yuv420p -c:a aac -b:a 256k -af afade=t=out:st=<end-1>:d=1 -shortest -movflags +faststart`.
- Render the intro as its own file (crf 12) and splice its frames in. Warm stateful effects (echo, motion blur) with about 7 earlier frames when test-rendering single frames.
- Test-render stills at every cue type before a full render. Look at contact sheets.

## QA checklist
- [ ] ffprobe: 1920x1080, 60/1, exact duration, frames = duration x 60, audio stream present.
- [ ] Plan audit: every slot inside one clip with margin and continuous (window_check): 0 violations.
- [ ] Output cut audit: low-continuity frames appear only at planned cuts, swaps, flashes and shutters.
- [ ] Luma scan: no unintended black or blown frames (check runs around any outlier).
- [ ] Contact sheets at the intro, drop, dives, kick rolls, re-lands, fills, title and ending.
- [ ] Masks: no leaks or halos; text readable, inside the frame, and on screen for at least 1 s before a transition.
- [ ] Every effect in the render maps to a cue in the storyboard.
- [ ] Audio: `audio_measure.py render.mp4 --check deliver` -> ~-14 LUFS, true peak <= -1 dBTP, 0 clipped samples, faded end (flags to review).
- [ ] `edl_lint.py` 0 errors before the render; `motion.py check` report attached to the version (motion v2 edls).

## Delivery
- Delivery copy: libx264 medium, -b:v 6000k -maxrate 8000k -bufsize 12000k, AAC 192k, +faststart (about 20 MB for 27 s; the transfer cap is about 25 MB). Keep the crf-17 master.
- SendUserFile (display render) -> use its file_uuid in device_commit_files to the user's folder. Name `<project>_vN_60fps.mp4`; never overwrite.
- Reply: one line of what it is, a table of what changed with time -> music cue -> edit, honest limits (masks are hand-traced, not rotoscoped; optical flow isn't Twixtor; generated overlays aren't plugins; you can't watch or hear the result), and an invitation to give timestamped feedback.
- Then do Rule 0: append lessons to learnings.md.

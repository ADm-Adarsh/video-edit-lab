# Roles for parallel helpers

Since v1.3.0 the role briefs ship as plugin agents: `agents/*.md` (music-analyst, footage-scout, director, vfx-compositor, colorist, typographer, sound-designer, render-qa, reference-analyst). Spawn them by name and pass the job's file paths and the skill folder path; each reads only its learnings sections. Use them for big or truly parallel jobs only (each spawn starts cold); normal edits run in the main thread.
Order on big jobs: music-analyst + footage-scout in parallel after intake -> director -> vfx-compositor / typographer / colorist / sound-designer from the approved storyboard -> render-qa closes each version. The main thread owns every check-in and writes learnings.md.
(The full v1.3.0 text of the briefs is in `99-archive/2026-11-24_video-edit-lab-v1.3.0-source.zip`.)

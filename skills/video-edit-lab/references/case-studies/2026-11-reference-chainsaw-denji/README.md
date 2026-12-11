# Reference breakdown: "Chainsaw Man follows Denji" (third-party edit, analysed 2026-11-21)

Purpose: learn techniques, not copy. Full audit doc: https://claude.ai/artifact/V8ZGiHTNbA2bwZb4hVeyPb
Tool: `scripts/reference_analyze.py` (numbers in reference_audit.json, contact sheet sheet_0.jpg).

- Format: 1080x1920 canvas, 16:9 picture band (rows ~652-1263); 11 s; 60 fps file, ~44 unique frames/s.
- ~35 visual events (3.2/s), mostly 2-3 frame transitions; ~141 BPM (low confidence).
- Audio: video leads by ~0.10-0.13 s (file offset). After correction, events favour vocal/mid onsets (67th pct) over bass (54th).
- No continuous audio-reactive light (luma vs loudness corr -0.1): discrete state changes per accent.
- Techniques seen: neon edge lines; neon silhouette outline recoloured per beat; rim light; glowing eyes; kinetic lyrics in mixed fonts (I'M ON / CHAINSAW MAN / 15 / PERKY / BABY / BOOM / DEVIL) with text behind characters; background replaced by red splatter; scribble line art; cyan tribal stencils; torn diagonal wipe; 3-band split screen; light-streak X/circle bursts; colour flips; duotone/gradient maps; character breaking out of the band; 3D tarot card flip; RGB split; glitch; halftone and blood textures.
- Replicability: ~80% with fx.py v2 + render_edit v2. Gaps: clean AI-grade roto (hand masks only), exact fonts, hand-drawn frame-by-frame line art.

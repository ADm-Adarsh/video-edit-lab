<!-- Topic guide of the Video Edit Lab skill (sfx-design). Scripts: ../../scripts/. Catalog: ../techniques.md. Where to use what: ../playbook.md. Lessons go in ../learnings.md only. -->

# SFX design and audio layers

**Covers:** Designs a sound-effects layer for music edits: whooshes on transitions, impacts on landings, risers before drops, glitch blips on rolls, ducking and mix. Use for "add SFX", "sound effects", "whoosh", "impact sound", "riser".


## Steps
0. **Audio-source check** for every file (voice packs, clip packs): spectrogram with cut lines -> label each as dialogue, original SFX, uploader's music bed or silence. Pack audio is usually a music bed (learnings 2).
0b. **Placement map** (in the storyboard's audio column): voice lines in mute gaps, the pre-drop silence, stops and the outro tail; J-cut (sound 0.2-0.6 s before the picture) or L-cut (sound trails into the next shot); duck the music 6-10 dB under dialogue; story edits lip-sync dialogue to mouth flaps.
1. Ask if SFX are wanted (many music edits are music-only). With motion v2, offer a subtle whoosh per camera bridge and an impact per punch.
2. Auto mode: edl `"sfx": true` (impacts on landings, whooshes on whips/transitions, a riser before the first landing, glitch on kick rolls).
3. Manual: `"sfx": {"gain": 0.35, "events": [[t, "impact"|"whoosh"|"riser"|"glitch"], ...]}`; times are the visual event times (riser ends on the landing).
3b. **SFX bank (v1.7.0, opt-in, preferred):** add `"bank": true` to the sfx dict. Each event takes a pro sound from `scripts/sfx_bank/` (54 owned takes: impact, whoosh, riser, glitch, sub_drop, downlifter, swell, shutter, foley), its peak on the event time. Pick by mood: `[t, "impact", {"tags": "heavy,dark"}]`, or by name: `[t, "foley", {"name": "sword_draw"}]`, plus `"gain_db"`. Same kind twice in a row rotates takes. List: `sfx_bank/index.json`. Missing sound -> synth fallback.
4. User samples: load WAVs at 48 kHz and add them to the event list in `mix_sfx`.
5. Listen-proxy check: plot the mixed waveform; SFX peaks must sit on the planned frames and stay under the music (duck 0.25).
6. Measure (v1.6.0): each user/bank SFX with `audio_measure.py sfx.wav --check sfx --kind impact|whoosh|riser|glitch` (impact lands in <= 10 ms and decays inside the file, riser peaks in its last 20%, whoosh near its middle; cheap-synth signs flagged); `--synth-sfx` measures the 4 built-in ones. Then the mix with `--check deliver`.

## Functions
`sfx_whoosh`, `sfx_impact`, `sfx_riser`, `sfx_glitch`, `mix_sfx(..., bank=True)`, `sfx_bank_pick`. New bank sound: `build_sfx_bank.py --only <name>` (one earshot call per sound). Checks: `scripts/audio_measure.py` (read-only).

## Rules
- SFX support the music; never mask the drop or vocals. Fewer, well-placed SFX beat constant whooshes.

## v1.5.0 additions
- Voice-source check: 10 ms envelope of the last word; > 30 dB fall in < 50 ms while voiced = clipped vowel -> extend with grains + decay + room tail.
- Voice over a busy bed: duck ~11 dB (never mute), 2-4.5 kHz cut in the music, voice +2 dB.
- Impact comeback: 7-f vacuum dip (-16 dB) then +3 dB bump decaying 0.5 s; mirror it in picture (inhale -> shockwave).
- Every mix is a saved script (make_mix_vN.py).
